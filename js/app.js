/* ============================================================
   말하기 영어 · 핵심 화면
   메인(토픽 목록) → 토픽 메뉴(6가지) → 학습 화면
   ============================================================ */
(function () {
  'use strict';

  var DATA = window.CONV_DATA || { topics: [], categories: [] };
  var CFG = window.CONV_CONFIG || {};
  var FAST = /[?&]fast=1/.test(location.search);

  var state = { screen: 'home', topicId: null, mode: null };
  var currentCat = '전체';

  /* ── 작은 도구들 ───────────────────────────────────── */
  function $(sel, root) { return (root || document).querySelector(sel); }
  function $$(sel, root) { return Array.prototype.slice.call((root || document).querySelectorAll(sel)); }
  function esc(s) {
    return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c];
    });
  }
  function clamp(v, a, b) { return Math.max(a, Math.min(b, v)); }
  function shuffle(arr) {
    var a = arr.slice();
    for (var i = a.length - 1; i > 0; i--) {
      var j = Math.floor(Math.random() * (i + 1));
      var t = a[i]; a[i] = a[j]; a[j] = t;
    }
    return a;
  }
  function pad2(n) { return (n < 10 ? '0' : '') + n; }

  /* ── 문장 유사도(음성 인식 채점) ───────────────────── */
  function normText(s) {
    return String(s || '').toLowerCase().replace(/[^a-z0-9' ]+/g, ' ').replace(/\s+/g, ' ').trim();
  }
  function wordTokens(s) { return normText(s).split(' ').filter(Boolean); }
  function lev(a, b) {
    if (a === b) return 0;
    var n = a.length, m = b.length;
    if (!n) return m;
    if (!m) return n;
    var prev = new Array(m + 1), cur = new Array(m + 1), i, j;
    for (j = 0; j <= m; j++) prev[j] = j;
    for (i = 1; i <= n; i++) {
      cur[0] = i;
      for (j = 1; j <= m; j++) {
        cur[j] = Math.min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (a.charAt(i - 1) === b.charAt(j - 1) ? 0 : 1));
      }
      var tmp = prev; prev = cur; cur = tmp;
    }
    return prev[m];
  }
  function lcsLen(a, b) {
    var n = a.length, m = b.length;
    if (!n || !m) return 0;
    var prev = new Array(m + 1).fill(0), cur = new Array(m + 1).fill(0), i, j;
    for (i = 1; i <= n; i++) {
      for (j = 1; j <= m; j++) {
        cur[j] = a[i - 1] === b[j - 1] ? prev[j - 1] + 1 : Math.max(prev[j], cur[j - 1]);
      }
      var tmp = prev; prev = cur; cur = tmp;
      cur.fill(0);
    }
    return prev[m];
  }
  /* 0~1 : 단어 순서 겹침과 글자 유사도를 함께 본다 */
  function similarity(a, b) {
    var wa = wordTokens(a), wb = wordTokens(b);
    if (!wa.length || !wb.length) return 0;
    var token = (2 * lcsLen(wa, wb)) / (wa.length + wb.length);
    var A = normText(a), B = normText(b);
    var ch = A && B ? 1 - lev(A, B) / Math.max(A.length, B.length) : 0;
    return Math.max(token, 0.55 * token + 0.45 * ch);
  }
  /* 원문 단어별로 알아들었는지 표시 */
  function wordMatch(sentence, heard) {
    var hw = wordTokens(heard);
    var ws = String(sentence || '').split(/\s+/);
    var ok = ws.map(function (w) {
      var n = normText(w);
      if (!n) return true;
      if (hw.indexOf(n) >= 0) return true;
      /* 하이픈 단어(Wi-Fi·check-out)는 두 낱말로 갈라져도 연속으로 들리면 맞은 것 */
      var parts = n.split(' ');
      if (parts.length > 1) {
        for (var k = 0; k + parts.length <= hw.length; k++) {
          var all = true;
          for (var q = 0; q < parts.length; q++) {
            if (hw[k + q] !== parts[q]) { all = false; break; }
          }
          if (all) return true;
        }
        return false;
      }
      for (var i = 0; i < hw.length; i++) {
        var h = hw[i];
        if (lev(h, n) <= Math.max(1, Math.floor(n.length * 0.2))) return true;
      }
      return false;
    });
    var total = ok.filter(Boolean).length;
    return { ok: ok, words: ws, score: ws.length ? total / ws.length : 0 };
  }
  function topic(id) { for (var i = 0; i < DATA.topics.length; i++) if (DATA.topics[i].id === id) return DATA.topics[i]; return null; }

  /* 문장에서 강조할 나라 이름만 파란색으로 */
  function renderEn(s) {
    var text = s.en || '';
    if (!s.highlight) return esc(text);
    var i = text.indexOf(s.highlight);
    var len = s.highlight.length;
    if (i < 0) {
      i = text.toLowerCase().indexOf(s.highlight.toLowerCase());
      if (i < 0) return esc(text);
      len = s.highlight.length;
    }
    return esc(text.slice(0, i)) + '<span class="hl">' + esc(text.slice(i, i + len)) + '</span>' + esc(text.slice(i + len));
  }

  function audioUrl(t, s) {
    return (t.audio_dir || 'assets/audio/' + t.id) + '/' + pad2(s.idx) + '.mp3';
  }

  function placeholderLabel(t, s) {
    if (t.id === 'countries' && s && s.highlight) return s.highlight.replace(/^the /i, '');
    return '사진 준비 중';
  }

  /* ── 지금 있는 사진인지 (data/images.js 목록) ──────── */
  var IMG_SET = null;
  (function () {
    var m = window.CONV_IMAGES;
    if (m && m.files && m.files.length !== undefined) {
      IMG_SET = {};
      for (var i = 0; i < m.files.length; i++) IMG_SET[m.files[i]] = 1;
    }
  })();
  function hasImage(url) { return !!(url && IMG_SET && IMG_SET[url]); }

  /* 사진 자리. 아직 없는 사진은 404 요청 없이 자리 표시로 둔다. */
  function photoHtml(t, s, opts) {
    opts = opts || {};
    var url = s && s.img ? t.img_dir + '/' + s.img : null;
    var emoji = opts.emoji || t.emoji;
    var label = opts.label || placeholderLabel(t, s);
    var img = hasImage(url)
      ? '<img src="' + esc(url) + '" alt="' + esc(label) + ' 사진" data-photo onerror="this.remove();this.parentNode.classList.remove(\'has-img\')">'
      : '';
    return '' +
      '<div class="photo-ph' + (img ? ' has-img' : '') + '">' +
        img +
        '<span class="pp-emoji">' + emoji + '</span>' +
        '<span class="pp-label">' + esc(label) + '</span>' +
      '</div>';
  }

  /* ── 소리 ─────────────────────────────────────────── */
  var Sound = {
    current: null,
    rate: 1,
    muted: false,
    ctx: null,

    unlock: function () {
      try {
        var C = window.AudioContext || window.webkitAudioContext;
        if (!C) return;
        if (!this.ctx) this.ctx = new C();
        if (this.ctx.state === 'suspended') this.ctx.resume();
      } catch (e) { /* 무시 */ }
    },

    stop: function () {
      if (this.current) {
        try { this.current.pause(); } catch (e) { /* 무시 */ }
        this.current = null;
      }
    },

    /* 문장 하나를 끝까지(또는 추정 시간까지) 재생하고 resolve */
    play: function (url, opts) {
      var self = this;
      opts = opts || {};
      var rate = opts.rate || 1;   /* 게임 음성은 항상 1.0× (Sound.rate 를 타지 않음) */
      return new Promise(function (resolve) {
        var done = false;
        var timer = null;
        var audio = null;
        function finish() {
          if (done) return;
          done = true;
          if (timer) { clearTimeout(timer); timer = null; }
          resolve();
        }
        try { audio = new Audio(url); } catch (e) { finish(); return; }
        self.current = audio;
        audio.playbackRate = rate;
        audio.addEventListener('ended', finish);
        audio.addEventListener('error', function () { finish(); self.speakText(opts.text); });
        audio.addEventListener('loadedmetadata', function () {
          var d = isFinite(audio.duration) && audio.duration > 0 ? audio.duration : 4;
          if (timer) clearTimeout(timer);
          timer = setTimeout(finish, (d / rate) * 1000 + 1200);
        });
        var p = audio.play();
        if (p && p.catch) p.catch(function () { /* 자동재생 차단: 타이머로 진행 */ });
        timer = setTimeout(finish, FAST ? 200 : 9000);
      });
    },

    speakText: function (text) {
      try {
        if (!window.speechSynthesis || !text) return;
        var u = new SpeechSynthesisUtterance(text);
        u.lang = 'en-US';
        u.rate = 0.92;
        window.speechSynthesis.speak(u);
      } catch (e) { /* 무시 */ }
    },

    /* 정답/오답 음성 + 부드러운 효과음 */
    sfx: function (kind) {
      if (this.muted) return;
      var file = kind === 'yes' ? 'sfx_yes' : kind === 'no' ? 'sfx_no' : kind === 'great' ? 'sfx_great' : 'sfx_finish';
      try {
        var a = new Audio('assets/audio/' + file + '.mp3');
        a.volume = 0.92;
        a.play().catch(function () { /* 무시 */ });
      } catch (e) { /* 무시 */ }
      this.chime(kind === 'no' ? 'no' : 'ok');
    },

    chime: function (kind) {
      if (this.muted) return;
      try {
        var C = window.AudioContext || window.webkitAudioContext;
        if (!C) return;
        if (!this.ctx) this.ctx = new C();
        var ctx = this.ctx;
        if (ctx.state === 'suspended') ctx.resume();
        var now = ctx.currentTime;
        var notes = kind === 'ok' ? [784, 1046.5, 1318.5] : [392, 329.6];
        var self = this;
        notes.forEach(function (f, i) {
          var o = ctx.createOscillator();
          var g = ctx.createGain();
          o.type = 'sine';
          o.frequency.value = f;
          var t0 = now + i * 0.085;
          g.gain.setValueAtTime(0, t0);
          g.gain.linearRampToValueAtTime(kind === 'ok' ? 0.16 : 0.12, t0 + 0.02);
          g.gain.exponentialRampToValueAtTime(0.0001, t0 + 0.32);
          o.connect(g); g.connect(ctx.destination);
          o.start(t0); o.stop(t0 + 0.34);
        });
      } catch (e) { /* 무시 */ }
    },
  };

  /* ── 토스트 · 모달 ─────────────────────────────────── */
  var toastTimer = null;
  function toast(msg, kind) {
    var el = $('#toast');
    el.textContent = msg;
    el.className = 'toast show' + (kind ? ' ' + kind : '');
    if (toastTimer) clearTimeout(toastTimer);
    toastTimer = setTimeout(function () { el.className = 'toast'; }, 2200);
  }

  function closeModal() {
    var root = $('#modalRoot');
    root.hidden = true;
    root.innerHTML = '';
    root.onclick = null;
  }

  function modal(opts) {
    var root = $('#modalRoot');
    var buttons = opts.buttons || [];
    var html = '<div class="modal" role="dialog" aria-modal="true">';
    if (opts.emoji) html += '<div class="m-emoji">' + opts.emoji + '</div>';
    if (opts.title) html += '<h3>' + esc(opts.title) + '</h3>';
    if (opts.score) html += '<div class="m-score">' + esc(opts.score) + '</div>';
    if (opts.stars) html += '<div class="stars">' + esc(opts.stars) + '</div>';
    if (opts.body) html += '<p>' + opts.body + '</p>';
    if (opts.list) html += '<div class="m-list">' + opts.list + '</div>';
    html += '<div class="m-btns ' + (opts.row ? 'row' : '') + '">';
    buttons.forEach(function (b, i) {
      html += '<button class="' + (b.kind === 'primary' ? 'btn-primary' : 'btn-ghost') + '" data-mi="' + i + '">' + esc(b.label) + '</button>';
    });
    html += '</div></div>';
    root.innerHTML = html;
    root.hidden = false;
    root.onclick = function () { if (opts.dismissible !== false) closeModal(); };
    root.firstElementChild.addEventListener('click', function (e) { e.stopPropagation(); });
    $$('[data-mi]', root).forEach(function (btn) {
      btn.addEventListener('click', function () {
        var b = buttons[+btn.getAttribute('data-mi')];
        if (!b) return;
        if (b.keepOpen !== true) closeModal();
        if (b.onClick) b.onClick();
      });
    });
    setTimeout(function () {
      var first = $('.m-btns button', root);
      if (first) first.focus();
    }, 30);
  }

  document.addEventListener('keydown', function (e) {
    if (e.key === 'Escape' && !$('#modalRoot').hidden) closeModal();
  });

  /* ── 화면 전환 ─────────────────────────────────────── */
  function showScreen(name) {
    state.screen = name;
    $$('.screen').forEach(function (s) {
      var on = s.id === 'screen-' + name;
      s.hidden = !on;
    });
    try { window.scrollTo(0, 0); } catch (e) { /* 무시 */ }
  }

  function stopAll(silent) {
    stopAuto(true);
    if (window.Games && window.Games.stopAll) window.Games.stopAll();
    Sound.stop();
    if (!silent) { /* noop */ }
  }

  /* ── 메인: 토픽 목록 ──────────────────────────────── */
  /* 이 토픽에서 실제로 할 수 있는 게임 키.
     앞·뒤 대화(reply)·실전 롤플레이(roleplay)는 qa_pairs 로 진행하므로
     대화 짝이 없는 토픽(주요 30개국)은 quiz·read·order 3개만 센다. */
  function topicGameKeys(t) {
    t = t || {};
    var have = {}, pairs = 0;
    (t.sentences || []).forEach(function (s) { have[s.idx] = 1; });
    (t.qa_pairs || []).forEach(function (p) {
      if (p && p.anchor !== p.answer && have[p.anchor] && have[p.answer]) pairs++;
    });
    var keys = ['quiz', 'read'];
    if (pairs) keys.push('reply');
    keys.push('order');
    if (pairs) keys.push('roleplay');
    return keys;
  }

  /* 완료 배지: 구문 연습(1바퀴면 인정) + 할 수 있는 게임을 하나도 빠짐없이 마쳐야 ✓ */
  function hasDone(t) {
    var p = window.ConvStore ? window.ConvStore.topic(t.id) : null;
    if (!p || !p.practice || !p.practice.done) return false;
    var keys = topicGameKeys(t);
    for (var i = 0; i < keys.length; i++) if (!p[keys[i]]) return false;
    return true;
  }

  function topicCardHtml(t) {
    var done = hasDone(t);
    var gd = gamesDone(t);
    /* 모든 토픽이 30문장이라 '30문장'은 쓰지 않는다 — 마친 게임 수만 보여 준다
       (대화가 없는 토픽은 할 수 있는 게임이 3개라 분모도 3) */
    var stateLine = t.active
      ? (gd ? '<span class="topic-state ready">게임 ' + gd + '/' + gamesTotal(t) + '</span>' : '')
      : '<span class="topic-state soon">준비 중</span>';
    var iconAttr = t.active && t.icon ? ' data-icon="' + esc(t.icon) + '"' : '';
    return '' +
      '<button class="topic-card' + (t.active ? '' : ' locked') + '" data-topic="' + esc(t.id) + '"' +
        ' aria-label="' + t.num + '번 ' + esc(t.title_ko) + (t.active ? '' : ' 준비 중') + '">' +
        '<span class="topic-icon-wrap">' +
          '<span class="topic-icon' + (hasImage(t.icon) ? ' has-img' : '') + '" style="--bg:' + esc(t.color || '#eef2ff') + '"' + iconAttr + '>' +
            (hasImage(t.icon) ? '<img src="' + esc(t.icon) + '" alt="" onerror="this.remove();this.parentNode.classList.remove(\'has-img\')">' : '') +
            '<span class="topic-emoji" aria-hidden="true">' + t.emoji + '</span>' +
          '</span>' +
          '<span class="topic-num-badge" aria-hidden="true">' + t.num + '</span>' +
          (done ? '<span class="topic-done-badge" aria-label="학습 완료">✓</span>' : '') +
        '</span>' +
        '<span class="topic-title">' + esc(t.title_en) + '</span>' +
        stateLine +
      '</button>';
  }

  function renderChips() {
    var cats = ['전체'].concat(DATA.categories || []);
    $('#catChips').innerHTML = cats.map(function (c) {
      return '<button class="chip" role="tab" data-cat="' + esc(c) + '" aria-selected="' + (c === currentCat) + '">' + esc(c) + '</button>';
    }).join('');
  }

  function renderHome() {
    var q = ($('#topicSearch').value || '').trim().toLowerCase();
    var html = [];
    DATA.topics.forEach(function (t) {
      if (currentCat !== '전체' && t.category !== currentCat) return;
      if (q) {
        var hay = (t.num + ' ' + t.title_ko + ' ' + t.title_en + ' ' + t.id + ' ' + t.category).toLowerCase();
        if (hay.indexOf(q) < 0) return;
      }
      html.push(topicCardHtml(t));
    });
    $('#topicGrid').innerHTML = html.join('');
    $('#topicEmpty').hidden = html.length > 0;
    var openN = DATA.topics.filter(function (x) { return x.active; }).length;
    var totalN = DATA.topics.length;
    $('#openCount').textContent = openN;
    $('#soonCount').textContent = totalN - openN;
    $('#soonWrap').hidden = (totalN - openN) === 0;
    /* 화면에 보이는 토픽 개수는 데이터에서 세어 채운다(90 고정 아님) */
    Array.prototype.forEach.call(document.querySelectorAll('[data-count="topics"]'), function (el) {
      el.textContent = totalN;
    });
    $('#topicGrid').setAttribute('aria-label', totalN + '개 토픽');
    document.title = '말하기 영어 ' + totalN + ' · 영어회화 웹앱';
    var name = window.ConvStore ? window.ConvStore.current() : '';
    var hero = (window.ConvStore && window.ConvStore.isPreview && window.ConvStore.isPreview()) ? '학생' : name;
    $('#heroName').textContent = hero;
    $('#userName').textContent = name;
    $('#userAvatar').textContent = name ? name.slice(0, 1) : '🙂';
  }

  function goHome() {
    stopAll();
    state.topicId = null;
    state.mode = null;
    renderHome();
    showScreen('home');
  }

  /* ── 게임 5종 (이 순서로 이어서 진행) ─────────────── */
  var GAMES = [
    { key: 'quiz', emoji: '🖼️', num: 1, title: '사진 퀴즈', screen: 'quiz',
      desc: '새 사진 4장을 먼저 보고, 섞인 카드에서 듣고 한 번만 찍어요.' },
    { key: 'read', emoji: '📖', num: 2, title: '스스로 읽어보기', screen: 'read',
      desc: '문장을 소리 내어 읽고 알아들은 단어를 확인해요.' },
    { key: 'reply', emoji: '💬', num: 3, title: '앞·뒤 대화 맞히기', screen: 'reply',
      desc: '이 다음에 나올 문장(또는 앞의 문장)을 골라요.' },
    { key: 'order', emoji: '🧩', num: 4, title: '문장 어순 맞추기', screen: 'order',
      desc: '단어 카드를 탭해 문장 순서를 맞춰요.' },
    { key: 'roleplay', emoji: '🎭', num: 5, title: '실전 롤플레이 대화', screen: 'roleplay',
      desc: '상대와 주고받는 실전 대화를 내 목소리로 완성해요. 마지막 게임이에요.' },
  ];

  function gameInfo(key) {
    for (var i = 0; i < GAMES.length; i++) if (GAMES[i].key === key) return GAMES[i];
    return null;
  }
  function nextGameKey(key) {
    var g = gameInfo(key);
    if (!g) return null;
    var n = GAMES[g.num];   // num 은 1부터
    return n ? n.key : null;
  }
  /* 그 토픽에서 마친 게임 수 · 할 수 있는 게임 수 */
  function gamesDone(t) {
    var p = window.ConvStore ? window.ConvStore.topic(t.id) : null;
    if (!p) return 0;
    var n = 0;
    topicGameKeys(t).forEach(function (k) { if (p[k]) n++; });
    return n;
  }
  function gamesTotal(t) { return topicGameKeys(t).length; }

  /* 토픽을 누르면 제목 음원을 들려주며 바로 구문 연습 */
  function openTopic(topicId) {
    var t = topic(topicId);
    if (!t) return;
    if (!t.active) { toast('아직 준비 중인 토픽이에요. 곧 열려요!', ''); return; }
    stopAll();
    state.topicId = t.id;
    state.mode = 'practice';
    openPractice();
    Sound.unlock();
    Sound.play('assets/audio/topics/' + pad2(t.num) + '.mp3', { text: t.title_en });
  }

  function openMode(mode) {
    var t = topic(state.topicId);
    if (!t) return;
    var g = gameInfo(mode);
    if (!g) return;
    stopAll();
    state.mode = mode;
    showScreen(g.screen);
    if (window.Games && window.Games.start) window.Games.start(mode, t);
  }

  /* ── 1. 구문 연습 ──────────────────────────────────── */
  var P = { topic: null, idx: 0, completed: false };
  var Auto = { token: 0, running: false, paused: false, pass: 1, cur: null, from: null, laps: 0 };

  /* 따라 말하기 대기 시간 — 문장 재생 뒤 기다리는 텀을 조금 줄였다(약 1/4) */
  function talkTime(en) {
    if (FAST) return 0.4;
    var words = String(en).trim().split(/\s+/).length;
    var s = 0.85 + words * 0.2;
    var lim = CFG.talkSeconds || { min: 2.3, max: 3.1 };
    return clamp(s, lim.min, lim.max);
  }

  function practiceRecorded(t) {
    var p = window.ConvStore ? window.ConvStore.topic(t.id) : null;
    return !!(p && p.practice && p.practice.done);
  }

  /* 1바퀴(30문장 × 2회)를 마치면 연습 완료로 바로 인정한다.
     2바퀴는 그대로 이어서 재생하고, 여기서 멈추거나 게임으로 넘어가도 완료는 남는다.
     연습 로그(conv_practice_log)는 2바퀴 완주 때 한 번만 남겨 '연습 횟수'가 두 번 세지지 않게 한다. */
  function markPracticeOneLap(t) {
    if (!t || P.pracSaved) return;
    P.pracSaved = true;
    P.completed = true;
    if (window.ConvStore) {
      window.ConvStore.mark(t.id, 'practice',
        { done: true, reps: 2, sentences: t.sentences.length }, { log: false });
    }
    updateStartButtons();
  }

  function openPractice() {
    var t = topic(state.topicId);
    P.topic = t;
    P.idx = 0;
    P.completed = practiceRecorded(t);
    P.pracSaved = P.completed;
    Auto.cur = null;
    Auto.from = null;
    Auto.laps = 0;
    $('#practiceTopic').textContent = t.title_en;
    $('#pList').innerHTML = t.sentences.map(function (s, i) {
      return '' +
        '<li class="sitem" data-i="' + i + '"' + (i === 0 ? ' data-on="1"' : '') + '>' +
          '<span class="num">' + s.idx + '</span>' +
          '<span class="txt"><span class="en">' + renderEn(s) + '</span><span class="ko">' + esc(s.ko) + '</span></span>' +
          '<button type="button" class="sitem-ko-btn" aria-label="해석 보기">해석</button>' +
          '<span class="tick">✓</span>' +
        '</li>';
    }).join('');
    $$('#pList .sitem').forEach(function (li) {
      li.addEventListener('click', function () {
        var i = +li.getAttribute('data-i');
        if (Auto.running) stopAuto(true);   /* 자동재생 중 문장을 누르면 즉시 멈춤 */
        Auto.from = { pass: (Auto.cur ? Auto.cur.pass : 1), i: i };
        updateStartButtons();
        selectSentence(i, true);
      });
      var kbtn = li.querySelector('.sitem-ko-btn');
      if (kbtn) {
        kbtn.addEventListener('click', function (e) {
          e.stopPropagation();
          var open = li.classList.toggle('show-ko');
          kbtn.textContent = open ? '닫기' : '해석';
        });
      }
    });
    if (!$('#pKo').dataset.bound) {
      $('#pKo').dataset.bound = '1';
      $('#pKo').addEventListener('click', function () {
        var el = $('#pKo');
        var open = el.getAttribute('data-open') === '1';
        el.setAttribute('data-open', open ? '0' : '1');
        el.textContent = open ? '해석 보기' : (el.dataset.ko || '');
      });
    }
    $('#autoBar').hidden = true;
    updateStartButtons();
    selectSentence(0, false);
    showScreen('practice');
  }

  /* 시작 버튼 · 이어서 자동재생 · 게임 시작 버튼의 모양 */
  function updateStartButtons() {
    var start = $('#startBtn');
    var resume = $('#resumeBtn');
    var fast = $('#fastBtn');
    var game = $('#gameStart');
    if (!start) return;
    var doneN = P.topic ? gamesDone(P.topic) : 0;
    if (Auto.running) {
      start.classList.add('on');
      start.querySelector('b').textContent = '자동재생 멈추기';
      start.querySelector('i').textContent = '다른 문장을 누르면 바로 멈춰요';
      resume.hidden = true;
      if (fast) fast.hidden = true;
    } else {
      start.classList.remove('on');
      start.querySelector('b').textContent = '시작하기';
      start.querySelector('i').textContent = P.completed
        ? '천천히 0.85× · 빠르게 1× (한 번 더 들을 수 있어요)'
        : '천천히 0.85× 2회 → 빠르게 1× 2회 (자동진행)';
      if (fast) {
        fast.hidden = false;
        fast.textContent = P.completed
          ? '⚡ 빠르게(1×)로 한 바퀴 더'
          : '⚡ 빠르게(1×)만 시작 · 문장마다 2회';
      }
      if (Auto.from) {
        resume.hidden = false;
        $('#resumeNote').textContent = (Auto.from.i + 1) + '번 문장 · ' +
          (Auto.from.pass === 2 ? '2회차(1×)' : '1회차(0.85×)') + '부터 이어서';
      } else {
        resume.hidden = true;
      }
    }
    game.classList.toggle('main', !!P.completed);
    game.textContent = P.completed ? '🎮 게임 시작하기!' : '🎮 게임 시작';
    $('#gameCtaNote').textContent = P.completed
      ? '따라 말하기를 마쳤어요 · 게임 ' + doneN + '/' + gamesTotal(P.topic) + ' 완료'
      : '게임은 언제든 시작할 수 있어요 (4회를 마치면 메인 버튼으로 바뀝니다)';
  }

  function selectSentence(i, play) {
    var t = P.topic;
    if (!t) return;
    var n = t.sentences.length;
    if (i < 0) i = n - 1;
    if (i >= n) i = 0;
    P.idx = i;
    var s = t.sentences[i];
    $('#pIdx').textContent = i + 1;
    $('#pCap').textContent = s.en;
    $('#pEn').innerHTML = renderEn(s);
    $('#pKo').dataset.ko = s.ko;
    $('#pKo').setAttribute('data-open', '0');
    $('#pKo').textContent = '해석 보기';
    $('#pPhotoMedia').innerHTML = photoHtml(t, s);
    $$('#pList .sitem').forEach(function (li, k) {
      li.classList.toggle('active', k === i);
      if (k === i && li.scrollIntoView) {
        try { li.scrollIntoView({ block: 'nearest' }); } catch (e) { /* 무시 */ }
      }
    });
    if (play) {
      Sound.unlock();
      Sound.play(audioUrl(t, s), { rate: rateValue(), text: s.en });
    }
  }

  function rateValue() {
    var v = parseFloat($('#rateSelect').value);
    return isFinite(v) ? v : 0.85;
  }

  /* 자동진행 배속 — 1회차는 천천히 0.85×, 2회차는 빠르게 1× */
  var PASS_RATE = { 1: 0.85, 2: 1 };
  function passRate(pass) { return PASS_RATE[pass] || PASS_RATE[1]; }
  function passTag(pass) { return pass === 2 ? '2회차(1×)' : '1회차(0.85×)'; }

  function setAutoCount(text, ratio) {
    var c = $('#autoCount');
    c.textContent = text;
    var numeric = isFinite(parseFloat(text)) && String(text).trim() !== '';
    c.classList.toggle('speaking', !numeric);
    c.style.setProperty('--deg', Math.round((ratio || 0) * 360) + 'deg');
  }

  function setAutoPhase(phase, detail) {
    $('#autoPhase').textContent = phase;
    $('#autoDetail').textContent = detail;
  }

  function autoAlive(token) { return Auto.running && token === Auto.token; }

  function waitWhilePaused(token) {
    return new Promise(function (resolve) {
      (function tick() {
        if (!autoAlive(token)) return resolve();
        if (!Auto.paused) return resolve();
        setTimeout(tick, 120);
      })();
    });
  }

  function countdown(seconds, token) {
    return new Promise(function (resolve) {
      var left = seconds;
      var last = performance.now();
      (function frame(now) {
        if (!autoAlive(token)) return resolve();
        var dt = (now - last) / 1000;
        last = now;
        if (!Auto.paused) left -= dt;
        if (left <= 0) { setAutoCount('0'); return resolve(); }
        setAutoCount(String(Math.ceil(left)), 1 - left / seconds);
        requestAnimationFrame(frame);
      })(performance.now());
    });
  }

  function markListItem(i, cls, on) {
    var li = $('#pList').querySelector('.sitem[data-i="' + i + '"]');
    if (li) li.classList.toggle(cls, !!on);
  }

  function startFresh(from) {
    Auto.laps = 0;
    startAuto(from);
  }

  function startAuto(from) {
    if (Auto.running) return;
    var at = from || { pass: 1, i: 0 };
    Auto.running = true;
    Auto.paused = false;
    Auto.token++;
    Auto.pass = at.pass;
    Auto.cur = { pass: at.pass, i: at.i };
    Auto.from = null;
    $('#autoBar').hidden = false;
    $('#autoPause').textContent = '일시정지';
    updateStartButtons();
    Sound.unlock();
    runAuto(Auto.token, at);
  }

  async function runAuto(token, at) {
    var t = P.topic;
    var n = t.sentences.length;
    var startPass = at.pass, startIdx = at.i;
    for (var pass = startPass; pass <= 2; pass++) {
      Auto.pass = pass;
      var rate = passRate(pass);
      var tag = passTag(pass);
      var begin = (pass === startPass) ? startIdx : 0;
      for (var i = begin; i < n; i++) {
        if (!autoAlive(token)) return;
        Auto.cur = { pass: pass, i: i };
        selectSentence(i, false);
        for (var rep = 1; rep <= 2; rep++) {
          if (!autoAlive(token)) return;
          setAutoPhase('LISTEN', tag + ' · ' + (i + 1) + '/' + n + '문장 · ' + rep + '/2회 따라 말하기');
          setAutoCount('🔊', 1);
          markListItem(i, 'listening', true);
          await Sound.play(audioUrl(t, t.sentences[i]), { rate: rate, text: t.sentences[i].en });
          markListItem(i, 'listening', false);
          if (!autoAlive(token)) return;
          await waitWhilePaused(token);
          if (!autoAlive(token)) return;
          setAutoPhase('SPEAK', '따라 말해 보세요 · ' + tag + ' · ' + rep + '/2');
          await countdown(talkTime(t.sentences[i].en), token);
          setAutoCount('✓', 1);
          await new Promise(function (r) { setTimeout(r, FAST ? 30 : 300); });
        }
        markListItem(i, 'done', true);
      }
      if (!autoAlive(token)) return;
      Auto.laps = (Auto.laps || 0) + 1;
      /* 천천히(1회차)든 빠르게(2회차)든 시작한 바퀴를 끝내면 연습 완료로 인정 (남은 바퀴는 이어서) */
      if (pass === startPass) markPracticeOneLap(t);
    }
    if (!autoAlive(token)) return;
    finishAuto();
  }

  function stopAuto(silent) {
    var was = Auto.running;
    Auto.running = false;
    Auto.paused = false;
    Auto.token++;
    $$('#pList .sitem').forEach(function (li) { li.classList.remove('listening'); });
    Sound.stop();
    if (was && Auto.cur) Auto.from = { pass: Auto.cur.pass, i: Auto.cur.i };
    $('#autoBar').hidden = true;   /* 멈추면 진행 바는 항상 닫는다 */
    updateStartButtons();
  }

  function pauseToggle() {
    if (!Auto.running) return;
    Auto.paused = !Auto.paused;
    $('#autoPause').textContent = Auto.paused ? '계속하기' : '일시정지';
    setAutoPhase(Auto.paused ? 'PAUSE' : 'PLAY', Auto.paused ? '잠시 멈췄어요. 계속하기를 눌러 주세요.' : '이어서 진행해요');
    if (Auto.paused) Sound.stop();
  }

  function finishAuto() {
    var t = P.topic;
    /* 이번에 마친 바퀴 수 — 직접 호출 등 정보가 없으면 두 바퀴로 본다 */
    var laps = Auto.laps || 2;
    var reps = 2 * laps;
    var oneLap = laps <= 1;
    Auto.running = false;
    Auto.paused = false;
    Auto.token++;
    Auto.cur = null;
    Auto.from = null;
    Auto.laps = 0;
    $('#autoBar').hidden = true;
    P.completed = true;
    if (window.ConvStore && t) {
      P.pracSaved = true;
      window.ConvStore.mark(t.id, 'practice', { done: true, reps: reps, sentences: t.sentences.length });
    }
    Sound.sfx('finish');
    updateStartButtons();
    modal({
      emoji: '🎉',
      title: oneLap ? '한 바퀴 따라 말하기 끝! 이제 게임으로!' : '4회 따라 말하기 끝! 이제 게임으로!',
      body: oneLap
        ? '빠르게 1×로 한 바퀴, 문장마다 두 번씩 따라 말했어요.<br>게임 1 · ' + GAMES[0].title + '부터 5개 게임을 이어서 해 볼까요?'
        : '천천히 0.85×로 한 바퀴, 빠르게 1×로 한 바퀴 — 모두 네 번씩 따라 말했어요.<br>게임 1 · ' + GAMES[0].title + '부터 5개 게임을 이어서 해 볼까요?',
      buttons: [
        { label: '게임 1 · 사진 퀴즈 시작', kind: 'primary', onClick: function () { openMode('quiz'); } },
        { label: '한 번 더 듣기', kind: 'ghost', onClick: function () { startFresh({ pass: 1, i: 0 }); } },
        { label: '홈으로', kind: 'ghost', onClick: goHome },
      ],
    });
  }

  /* ── 전역 클릭 · 초기화 ────────────────────────────── */
  document.addEventListener('click', function (e) {
    var el = e.target.closest ? e.target.closest('[data-act]') : null;
    if (!el) return;
    var act = el.getAttribute('data-act');
    if (act === 'home' || act === 'menu') { closeModal(); goHome(); }
    else if (act === 'admin-if-admin') { if (window.Auth && window.Auth.openAdmin) window.Auth.openAdmin(); }
    else if (act === 'prev') {
      if (Auto.running) stopAuto(true);
      Auto.from = { pass: (Auto.cur ? Auto.cur.pass : 1), i: P.idx - 1 < 0 ? P.topic.sentences.length - 1 : P.idx - 1 };
      selectSentence(P.idx - 1, true);
    } else if (act === 'next') {
      if (Auto.running) stopAuto(true);
      Auto.from = { pass: (Auto.cur ? Auto.cur.pass : 1), i: P.idx + 1 >= P.topic.sentences.length ? 0 : P.idx + 1 };
      selectSentence(P.idx + 1, true);
    }
  });

  document.addEventListener('DOMContentLoaded', function () {
    renderChips();
    $('#pPlay').addEventListener('click', function () {
      var t = P.topic;
      if (!t) return;
      Sound.unlock();
      Sound.play(audioUrl(t, t.sentences[P.idx]), { rate: rateValue(), text: t.sentences[P.idx].en });
    });
    $('#startBtn').addEventListener('click', function () {
      if (Auto.running) { stopAuto(); return; }
      startFresh({ pass: 1, i: 0 });
    });
    /* 빠르게(1×)만 한 바퀴 — 이어서 천천히 회차는 돌지 않는다 */
    $('#fastBtn').addEventListener('click', function () {
      if (Auto.running) return;
      startFresh({ pass: 2, i: 0 });
    });
    $('#resumeBtn').addEventListener('click', function () {
      if (Auto.running) return;
      startAuto(Auto.from || { pass: 1, i: 0 });
    });
    $('#gameStart').addEventListener('click', function () { openMode('quiz'); });
    $('#autoPause').addEventListener('click', pauseToggle);
    $('#autoStop').addEventListener('click', function () { stopAuto(); });
    $('#autoSkip').addEventListener('click', function () { stopAuto(); openMode('quiz'); });
    $('#topicSearch').addEventListener('input', renderHome);
    $('#catChips').addEventListener('click', function (e) {
      var c = e.target.closest('.chip');
      if (!c) return;
      currentCat = c.getAttribute('data-cat');
      $$('#catChips .chip').forEach(function (x) { x.setAttribute('aria-selected', String(x === c)); });
      renderHome();
    });
    $('#topicGrid').addEventListener('click', function (e) {
      var card = e.target.closest('.topic-card');
      if (!card) return;
      var t = topic(card.getAttribute('data-topic'));
      if (!t) return;
      if (!t.active) { toast('아직 준비 중인 토픽이에요. 곧 열려요!'); return; }
      openTopic(t.id);
    });
    // 첫 터치에서 오디오 잠금 해제
    document.addEventListener('pointerdown', function once() {
      Sound.unlock();
      document.removeEventListener('pointerdown', once);
    }, { once: true });
  });

  /* ── 밖으로 내보내기 ──────────────────────────────── */
  var App = {
    state: state,
    topics: DATA.topics,
    topic: topic,
    GAMES: GAMES,
    auto: Auto,
    practice: P,
    finishAuto: finishAuto,
    gameInfo: gameInfo,
    nextGameKey: nextGameKey,
    gamesDone: gamesDone,
    practiceRecorded: practiceRecorded,
    FAST: FAST,
    esc: esc,
    clamp: clamp,
    shuffle: shuffle,
    pad2: pad2,
    renderEn: renderEn,
    hasImage: hasImage,
    photoHtml: photoHtml,
    audioUrl: audioUrl,
    similarity: similarity,
    wordMatch: wordMatch,
    normText: normText,
    Sound: Sound,
    toast: toast,
    modal: modal,
    closeModal: closeModal,
    goHome: goHome,
    openTopic: openTopic,
    openMode: openMode,
    renderHome: renderHome,
    showScreen: showScreen,
    stopAll: stopAll,
    rateValue: rateValue,
    passRate: passRate,
    startAuto: startAuto,
    startFresh: startFresh,
    store: window.ConvStore,
  };
  window.App = App;
})();
