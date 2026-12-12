/* ============================================================
   로그인 · 관리자
   - 기존 단어장(수능단어2000·중학단어2000)과 같은 Supabase Auth
     아이디/비밀번호 로그인. 아이디는 {아이디}@student.local 로 바뀌어
     signInWithPassword 에 들어간다.
   - 로그인하면 profiles 에서 내 정보를 읽어 관리자 여부를 가린다.
   - 관리자는 학생 계정을 만들고(admin_create_student) 학습 현황을 본다.
   ============================================================ */
(function () {
  'use strict';

  var $ = function (s, root) { return (root || document).querySelector(s); };
  var ME = null;

  function store() { return window.ConvStore; }
  function client() { return store() ? store().sb() : null; }
  function app() { return window.App || {}; }

  function esc(s) {
    return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c];
    });
  }

  function when(ts) {
    if (!ts) return '-';
    var d = new Date(ts);
    if (isNaN(d.getTime())) return '-';
    return d.toLocaleString('ko-KR', { month: 'numeric', day: 'numeric', hour: '2-digit', minute: '2-digit' });
  }

  /* ── 로그인 화면 ──────────────────────────────────── */
  function loginMsg(text, kind) {
    var el = $('#loginMsg');
    if (!el) return;
    el.textContent = text || '';
    el.className = 'login-msg' + (kind ? ' ' + kind : '');
  }

  function showLogin(text) {
    var screen = $('#loginScreen');
    var shell = $('#app');
    if (shell) shell.hidden = true;
    if (screen) screen.hidden = false;
    loginMsg(text || '');
    var id = $('#loginId');
    if (id) setTimeout(function () { try { id.focus(); } catch (e) { /* 무시 */ } }, 60);
  }

  function showApp() {
    var screen = $('#loginScreen');
    var shell = $('#app');
    if (screen) screen.hidden = true;
    if (shell) shell.hidden = false;
  }

  function setBusy(on) {
    var btn = $('#loginBtn');
    if (!btn) return;
    btn.disabled = !!on;
    btn.textContent = on ? '들어가는 중…' : '로그인';
  }

  async function signIn(event) {
    if (event) event.preventDefault();
    var c = client();
    var id = ($('#loginId').value || '').trim().toLowerCase();
    var pw = $('#loginPw').value || '';
    if (!id) { loginMsg('아이디를 입력해 주세요.'); $('#loginId').focus(); return; }
    if (!pw) { loginMsg('비밀번호를 입력해 주세요.'); $('#loginPw').focus(); return; }
    if (!c) { loginMsg('서버에 연결하지 못했어요. 인터넷 연결을 확인해 주세요.'); return; }

    setBusy(true);
    loginMsg('');
    var res = await c.auth.signInWithPassword({ email: id + '@student.local', password: pw });
    setBusy(false);
    if (res && res.error) {
      var m = res.error.message || '';
      if (/invalid login credentials/i.test(m)) loginMsg('아이디 또는 비밀번호가 맞지 않아요.');
      else if (/email not confirmed/i.test(m)) loginMsg('아직 사용할 수 없는 계정이에요. 선생님께 문의해 주세요.');
      else loginMsg('로그인하지 못했어요: ' + m);
      return;
    }
    $('#loginPw').value = '';
    await enter();
  }

  /* ── 로그인한 뒤 앱으로 ────────────────────────────── */
  async function enter() {
    var c = client();
    if (!c) { showLogin('서버에 연결하지 못했어요.'); return; }

    var uRes = await c.auth.getUser();
    var u = uRes && uRes.data ? uRes.data.user : null;
    if (!u) { showLogin(); return; }

    var prof = null;
    var pRes = await c.from('profiles').select('*').eq('id', u.id).single();
    if (pRes && pRes.data) prof = pRes.data;
    else if (pRes && pRes.error) console.info('[conv] 프로필을 읽지 못했습니다:', pRes.error.message);

    var fallback = String(u.email || '').split('@')[0];
    ME = {
      id: u.id,
      username: (prof && prof.username) || fallback,
      display_name: (prof && (prof.display_name || prof.name)) || (prof && prof.username) || fallback,
      is_admin: !!(prof && prof.is_admin),
    };
    if (store()) store().bindUser(ME);

    showApp();
    paintHeader();

    if (ME.is_admin) {
      await openAdmin();
    } else {
      app().goHome();
      refreshFromServer();
    }
  }

  function paintHeader() {
    var name = ME ? (ME.display_name || ME.username) : '';
    var admin = !!(ME && ME.is_admin);
    if ($('#userName')) $('#userName').textContent = name;
    if ($('#userAvatar')) $('#userAvatar').textContent = name ? name.slice(0, 1) : '🙂';
    if ($('#adminBtn')) {
      $('#adminBtn').hidden = !admin;
      $('#adminBtn').textContent = (store() && store().isPreview()) ? '관리자로 돌아가기' : '관리자';
    }
    if ($('#previewBadge')) $('#previewBadge').hidden = !(store() && store().isPreview());
  }

  function refreshFromServer() {
    if (!store() || !store().pull) return;
    store().pull(function (err, changed) {
      if (!err && changed && app().renderHome) app().renderHome();
    });
  }

  async function logout() {
    var c = client();
    if (c) { try { await c.auth.signOut(); } catch (e) { /* 무시 */ } }
    if (store()) store().unbindUser();
    ME = null;
    try { window.location.reload(); } catch (e) { showLogin(); }
  }

  /* ── 관리자 ───────────────────────────────────────── */
  var DATA = { students: [], progress: [], quizzes: [], practices: [] };
  var sortMode = 'recent';

  function adminMsg(text, kind) {
    var el = $('#adminMsg');
    if (!el) return;
    el.textContent = text || '';
    el.className = 'admin-msg' + (kind ? ' ' + kind : '');
  }

  function studentMsg(text, kind) {
    var el = $('#newStudentMsg');
    if (!el) return;
    el.textContent = text || '';
    el.className = 'admin-msg' + (kind ? ' ' + kind : '');
  }

  async function openAdmin() {
    if (!ME || !ME.is_admin) return;
    if (store() && store().isPreview()) store().setPreview(false);
    if (app().stopAll) app().stopAll();
    paintHeader();
    if (app().showScreen) app().showScreen('admin');
    await loadAdmin();
  }

  async function loadAdmin() {
    var c = client();
    if (!c) { adminMsg('서버에 연결하지 못했어요.', 'bad'); return; }
    if ($('#adminRows')) $('#adminRows').innerHTML = '<tr><td colspan="4" class="admin-loading">불러오는 중…</td></tr>';
    adminMsg('');
    var res = await Promise.all([
      c.from('profiles').select('*').eq('is_admin', false),
      c.from('conv_progress').select('user_id,learner,topic_id,kind,best,detail,updated_at'),
      c.from('conv_quiz_results').select('user_id,learner,topic_id,score,total,percent,created_at').order('created_at', { ascending: false }),
      c.from('conv_practice_log').select('user_id,learner,topic_id,rounds,sentences,created_at').order('created_at', { ascending: false }),
    ]);
    var errs = res.map(function (r) { return r && r.error ? r.error.message : ''; }).filter(Boolean);
    DATA.students = (res[0] && res[0].data) || [];
    DATA.progress = (res[1] && res[1].data) || [];
    DATA.quizzes = (res[2] && res[2].data) || [];
    DATA.practices = (res[3] && res[3].data) || [];
    if (errs.length) adminMsg('일부 기록을 읽지 못했어요: ' + errs[0], 'bad');
    renderStudents();
  }

  function byUser(list, id) {
    return list.filter(function (r) { return r.user_id === id; });
  }

  function rows() {
    var list = DATA.students.map(function (p) {
      var name = p.display_name || p.name || p.username || '';
      var prog = byUser(DATA.progress, p.id);
      var qs = byUser(DATA.quizzes, p.id);
      var pr = byUser(DATA.practices, p.id);
      var topics = {};
      prog.forEach(function (r) { topics[r.topic_id] = true; });
      var last = [].concat(
        prog.map(function (r) { return r.updated_at; }),
        qs.map(function (r) { return r.created_at; }),
        pr.map(function (r) { return r.created_at; })
      ).filter(Boolean).sort().pop();
      return {
        id: p.id, name: name, username: p.username || '',
        topics: Object.keys(topics), prog: prog, quizzes: qs, practices: pr, last: last || null,
      };
    });
    if (sortMode === 'name') list.sort(function (a, b) { return a.name.localeCompare(b.name, 'ko'); });
    else list.sort(function (a, b) { return String(b.last || '').localeCompare(String(a.last || '')); });
    return list;
  }

  function topicTitle(id) {
    var topics = (app().topics) || [];
    for (var i = 0; i < topics.length; i++) {
      if (topics[i].id === id) return topics[i].num + '. ' + (topics[i].title_en || topics[i].title_ko || id);
    }
    return id;
  }

  function detailHtml(s) {
    var qBest = {};
    s.prog.forEach(function (r) {
      if (r.kind === 'quiz' && r.best != null) {
        var b = Number(r.best);
        if (!(r.topic_id in qBest) || b > qBest[r.topic_id]) qBest[r.topic_id] = b;
      }
    });
    var kinds = ['practice', 'quiz', 'reply', 'roleplay', 'read', 'order'];
    var kindLabel = { practice: '연습', quiz: '사진퀴즈', reply: '앞뒤대화', roleplay: '롤플레이', read: '읽기', order: '어순' };
    var topicIds = {};
    s.prog.forEach(function (r) { topicIds[r.topic_id] = true; });
    var list = Object.keys(topicIds).map(function (id) {
      var row = { id: id, kinds: {}, at: 0 };
      s.prog.forEach(function (r) {
        if (r.topic_id !== id) return;
        var kind = r.kind;
        if (r.kind === 'match' && r.detail && r.detail.game === 'reply') kind = 'reply';
        else if (r.kind === 'find' && r.detail && r.detail.game === 'roleplay') kind = 'roleplay';
        row.kinds[kind] = r.best;
        var at = Date.parse(r.updated_at) || 0;
        if (at > row.at) row.at = at;
      });
      return row;
    }).sort(function (a, b) { return b.at - a.at; });

    var html = '<div class="admin-detail">';
    html += '<p class="admin-detail-line"><b>아이디</b> ' + esc(s.username) +
      ' · <b>따라 말하기</b> ' + s.practices.length + '회' +
      ' · <b>퀴즈</b> ' + s.quizzes.length + '판</p>';
    if (!list.length) {
      html += '<p class="admin-detail-empty">아직 회화 학습 기록이 없어요.</p>';
    } else {
      html += '<div class="admin-topic-list">';
      list.forEach(function (row) {
        var marks = kinds.map(function (k) {
          var on = row.kinds[k] !== undefined && row.kinds[k] !== null;
          if (!on) return '<span class="tk">' + kindLabel[k] + '</span>';
          var val = '';
          if (k === 'quiz' || k === 'reply') val = ' ' + Math.round(Number(row.kinds[k])) + '/' + 10;
          else if (k !== 'practice' && typeof row.kinds[k] === 'number') val = ' ' + Math.round(row.kinds[k] * 100) + '%';
          return '<span class="tk on">' + kindLabel[k] + val + '</span>';
        }).join('');
        html += '<div class="admin-topic"><b>' + esc(topicTitle(row.id)) + '</b>' +
          '<span class="admin-topic-marks">' + marks + '</span>' +
          '<small>' + when(row.at) + '</small></div>';
      });
      html += '</div>';
    }
    if (s.quizzes.length) {
      html += '<p class="admin-detail-line"><b>최근 퀴즈</b> ' + s.quizzes.slice(0, 5).map(function (q) {
        return when(q.created_at) + ' · ' + esc(topicTitle(q.topic_id)) + ' ' + q.score + '/' + (q.total || 10);
      }).join(' &nbsp;|&nbsp; ') + '</p>';
    }
    html += '</div>';
    return html;
  }

  function renderStudents() {
    var tbody = $('#adminRows');
    if (!tbody) return;
    var list = rows();
    if ($('#adminCount')) $('#adminCount').textContent = list.length ? '(' + list.length + '명)' : '';
    if ($('#adminEmpty')) $('#adminEmpty').hidden = list.length > 0;
    if (!list.length) { tbody.innerHTML = ''; return; }

    tbody.innerHTML = list.map(function (s, i) {
      var q = s.quizzes[0];
      return '' +
        '<tr class="admin-row" data-i="' + i + '">' +
          '<td><b>' + esc(s.name) + '</b><br><small>' + esc(s.username) + '</small></td>' +
          '<td>' + s.topics.length + '개' + (s.practices.length ? '<br><small>연습 ' + s.practices.length + '회</small>' : '') + '</td>' +
          '<td>' + (q ? esc(topicTitle(q.topic_id)) + '<br><small>' + q.score + '/' + (q.total || 10) + '</small>' : '-') + '</td>' +
          '<td>' + when(s.last) + '</td>' +
        '</tr>' +
        '<tr class="admin-detail-row" id="adminDetail' + i + '" hidden><td colspan="4">' + detailHtml(s) + '</td></tr>';
    }).join('');
  }

  function sortBy(mode) {
    sortMode = mode === 'name' ? 'name' : 'recent';
    $('#sortRecent').classList.toggle('on', sortMode === 'recent');
    $('#sortName').classList.toggle('on', sortMode === 'name');
    renderStudents();
  }

  async function createStudent() {
    var c = client();
    var u = ($('#newUsername').value || '').trim().toLowerCase();
    var n = ($('#newName').value || '').trim();
    var pw = $('#newPassword').value || '';
    if (!/^[a-z0-9_]{3,20}$/.test(u)) {
      studentMsg('아이디는 영문 소문자·숫자·밑줄 3~20자로 만들어 주세요. (예: minji1)');
      $('#newUsername').focus();
      return;
    }
    if (!n) { studentMsg('이름을 입력해 주세요.'); $('#newName').focus(); return; }
    if (pw.length < 6) { studentMsg('비밀번호는 6자 이상으로 만들어 주세요.'); $('#newPassword').focus(); return; }
    if (!c) { studentMsg('서버에 연결하지 못했어요.'); return; }

    var btn = $('#newStudentBtn');
    btn.disabled = true;
    btn.textContent = '만드는 중…';
    var res = await c.rpc('admin_create_student', { p_username: u, p_password: pw, p_name: n });
    btn.disabled = false;
    btn.textContent = '만들기';

    if (res && res.error) {
      var msg = res.error.message || '';
      if (/duplicate|already|exists|unique/i.test(msg)) studentMsg('이미 쓰고 있는 아이디예요. 다른 아이디로 해 주세요.', 'bad');
      else if (/function .* does not exist|schema cache/i.test(msg)) {
        studentMsg('계정 만들기 기능(admin_create_student)이 이 프로젝트에 없어요. 단어장 관리자 화면과 같은 함수가 필요해요.', 'bad');
      } else studentMsg('만들지 못했어요: ' + msg, 'bad');
      return;
    }
    studentMsg(u + ' (' + n + ') 계정을 만들었어요. 이 아이디로 로그인하면 돼요.', 'ok');
    $('#newUsername').value = '';
    $('#newName').value = '';
    $('#newPassword').value = '';
    await loadAdmin();
  }

  /* 관리자 '학생 화면 보기' — 기록을 저장하지 않는 미리보기 */
  function startPreview() {
    if (!ME || !ME.is_admin) return;
    if (store()) store().setPreview(true);
    paintHeader();
    if (app().goHome) app().goHome();
    if (app().toast) app().toast('미리보기예요. 학습 기록은 저장되지 않아요.', 'ok');
  }

  /* ── 붙이기 ───────────────────────────────────────── */
  function wire() {
    var form = $('#loginForm');
    if (form) form.addEventListener('submit', signIn);
    var logoutBtn = $('#logoutBtn');
    if (logoutBtn) logoutBtn.addEventListener('click', logout);
    var adminBtn = $('#adminBtn');
    if (adminBtn) adminBtn.addEventListener('click', openAdmin);
    var refresh = $('#adminRefresh');
    if (refresh) refresh.addEventListener('click', loadAdmin);
    var preview = $('#adminPreview');
    if (preview) preview.addEventListener('click', startPreview);
    var make = $('#newStudentBtn');
    if (make) make.addEventListener('click', createStudent);
    ['#newUsername', '#newName', '#newPassword'].forEach(function (sel) {
      var el = $(sel);
      if (!el) return;
      el.addEventListener('keydown', function (e) { if (e.key === 'Enter') { e.preventDefault(); createStudent(); } });
    });
    var sortRecent = $('#sortRecent');
    if (sortRecent) sortRecent.addEventListener('click', function () { sortBy('recent'); });
    var sortName = $('#sortName');
    if (sortName) sortName.addEventListener('click', function () { sortBy('name'); });
    var tbody = $('#adminRows');
    if (tbody) {
      tbody.addEventListener('click', function (e) {
        var tr = e.target.closest('.admin-row');
        if (!tr) return;
        var d = $('#adminDetail' + tr.getAttribute('data-i'));
        if (d) d.hidden = !d.hidden;
      });
    }

    /* 이미 로그인한 상태면 로그인 화면을 건너뛴다 */
    var c = client();
    if (!c) { showLogin('서버에 연결하지 못했어요. 잠시 뒤 새로고침해 주세요.'); return; }
    c.auth.getSession().then(function (res) {
      var session = res && res.data ? res.data.session : null;
      if (session) enter();
      else showLogin();
    }).catch(function () { showLogin(); });
  }

  window.Auth = {
    me: function () { return ME; },
    signIn: signIn,
    logout: logout,
    openAdmin: openAdmin,
    loadAdmin: loadAdmin,
    startPreview: startPreview,
    showLogin: showLogin,
  };

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', wire);
  else wire();
})();
