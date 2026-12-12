/* ============================================================
   학습 기록 저장 (로그인한 계정 기준)
   - 로그인: 기존 단어장과 같은 Supabase Auth 아이디/비밀번호.
     auth.js 가 로그인한 뒤 bindUser() 로 계정을 묶어 준다.
   - 기록은 localStorage(계정마다 따로)에 저장하고, 설정이 켜져 있으면
     conv_ 테이블에도 user_id 와 함께 보낸다. (setup_conv_tables.sql 참고)
   - 관리자의 '학생 화면 보기'는 preview 상태: 읽지도 쓰지도 않는다.
   ============================================================ */
(function () {
  'use strict';

  var LS_BASE = 'conv_app_v1';
  var cfg = (window.CONV_CONFIG || {}).supabase || {};

  var client = null;
  var warned = false;   /* 서버 저장 실패를 화면에 한 번은 알린다 */
  function saveFailed(what, msg) {
    console.info('[conv] ' + what + ' 실패:', msg);
    if (warned) return;
    warned = true;
    var App = window.App;
    if (App && App.toast) App.toast('서버에 기록을 저장하지 못했어요. 학습은 그대로 이어져요.', '');
  }

  function sb() {
    if (!cfg.enabled) return null;
    if (client) return client;
    if (!window.supabase || !window.supabase.createClient) return null;
    try {
      client = window.supabase.createClient(cfg.url, cfg.key);
    } catch (e) {
      client = null;
    }
    return client;
  }

  var user = null;      /* { id, username, display_name } */
  var db = null;        /* { learners, progress, sound } */
  var preview = false;  /* 관리자 미리보기: 저장·조회 안 함 */

  function blank() { return { learners: {}, progress: {}, sound: true }; }

  function lsKey() { return LS_BASE + '_' + (user && user.id ? user.id : 'anon'); }

  function read() {
    try {
      var raw = localStorage.getItem(lsKey());
      if (!raw) return null;
      var d = JSON.parse(raw);
      if (!d || typeof d !== 'object') return null;
      if (!d.learners) d.learners = {};
      if (!d.progress) d.progress = {};
      return d;
    } catch (e) {
      return null;
    }
  }

  function persist() {
    if (!user || preview) return;
    try {
      localStorage.setItem(lsKey(), JSON.stringify(db));
    } catch (e) {
      /* 저장 공간이 없어도 학습은 계속되게 한다 */
    }
  }

  function learnerName() {
    return user ? (user.display_name || user.username || '') : '';
  }

  var Store = {
    /* 로그인·관리자 화면에서 쓰는 Supabase 클라이언트 */
    sb: sb,

    /* 로그인 성공 뒤 계정을 묶는다. 이 사람의 기록만 따로 쌓인다. */
    bindUser: function (me) {
      if (!me || !me.id) return null;
      user = {
        id: String(me.id),
        username: me.username || '',
        display_name: me.display_name || me.username || '',
      };
      db = read() || blank();
      preview = false;
      return user;
    },

    unbindUser: function () {
      user = null;
      db = null;
      preview = false;
    },

    user: function () { return user; },

    /* 지금 로그인한 사람의 표시 이름 (learner 로 저장되는 값) */
    current: function () { return learnerName(); },

    /* 관리자 '학생 화면 보기': 기록을 읽지도 쓰지도 않는다 */
    isPreview: function () { return preview; },
    setPreview: function (on) { preview = !!on; },

    /* 그 사람의 토픽별 기록 */
    topic: function (topicId) {
      if (preview || !user) return null;
      var byUser = db.progress[learnerName()] || {};
      return byUser[topicId] || null;
    },

    all: function () {
      if (preview || !user) return {};
      return db.progress[learnerName()] || {};
    },

    /* kind: practice | quiz | reply | read | order | roleplay
       opts.log === false 면 conv_practice_log 한 줄은 남기지 않는다
       (1바퀴 마침 기록은 conv_progress 에만 남기고, 완주할 때 로그를 한 번 적는다) */
    mark: function (topicId, kind, value, opts) {
      if (preview || !user) return {};
      var name = learnerName();
      if (!db.progress[name]) db.progress[name] = {};
      var t = db.progress[name][topicId];
      if (!t) t = db.progress[name][topicId] = {};
      var row = t[kind] || {};
      if (typeof value === 'number' || typeof value === 'string') {
        row.best = value;
      } else if (value && typeof value === 'object') {
        for (var k in value) if (Object.prototype.hasOwnProperty.call(value, k)) row[k] = value[k];
      }
      row.at = Date.now();
      t[kind] = row;
      t.last = Date.now();
      persist();
      Store.push(topicId, kind, row);
      if (kind === 'quiz') Store.pushQuiz(topicId, row);
      if (kind === 'practice' && !(opts && opts.log === false)) Store.pushPractice(topicId, row);
      return row;
    },

    /* 서버에는 기존 스키마(conv_progress.kind) 그대로 저장한다.
       '앞·뒤 대화(reply)'는 예전 'match' 자리를, '롤플레이(roleplay)'는
       예전 'find'(목소리 게임) 자리를 빌려 쓰고 detail.game 으로 구분한다.
       → Supabase 스키마를 바꾸지 않아도 된다. */
    push: function (topicId, kind, row) {
      if (preview || !user) return;
      var c = sb();
      if (!c) return;
      var serverKind = kind === 'reply' ? 'match' : kind === 'roleplay' ? 'find' : kind;
      var detail = row;
      if (serverKind !== kind) {
        detail = {};
        for (var dk in row) if (Object.prototype.hasOwnProperty.call(row, dk)) detail[dk] = row[dk];
        detail.game = kind;
      }
      var payload = {
        user_id: user.id,
        learner: learnerName(),
        topic_id: topicId,
        kind: serverKind,
        best: row.best == null ? null : row.best,
        detail: detail,
        updated_at: new Date().toISOString(),
      };
      c.from('conv_progress')
        .upsert(payload, { onConflict: 'learner,topic_id,kind' })
        .then(function (res) {
          if (res && res.error) saveFailed('서버 저장', res.error.message);
        });
    },

    /* 퀴즈 한 판 결과 → conv_quiz_results (한 판씩 쌓임) */
    pushQuiz: function (topicId, row) {
      if (preview || !user) return;
      var c = sb();
      if (!c) return;
      var total = Math.round(row.total || 10);
      var score = Math.round(typeof row.best === 'number' ? row.best : 0);
      var percent = typeof row.percent === 'number'
        ? Math.round(row.percent)
        : (total ? Math.round((score / total) * 100) : 0);
      c.from('conv_quiz_results')
        .insert({
          user_id: user.id,
          learner: learnerName(),
          topic_id: topicId,
          score: score,
          total: total,
          percent: percent,
          answers: Array.isArray(row.answers) ? row.answers : [],
        })
        .then(function (res) {
          if (res && res.error) saveFailed('퀴즈 결과 저장', res.error.message);
        });
    },

    /* 구문 연습(따라 말하기) 마침 → conv_practice_log */
    pushPractice: function (topicId, row) {
      if (preview || !user) return;
      var c = sb();
      if (!c) return;
      c.from('conv_practice_log')
        .insert({
          user_id: user.id,
          learner: learnerName(),
          topic_id: topicId,
          rounds: Math.round(row.reps || 4),
          sentences: Math.round(row.sentences || 30),
          seconds: row.seconds == null ? null : Math.round(row.seconds),
        })
        .then(function (res) {
          if (res && res.error) saveFailed('연습 기록 저장', res.error.message);
        });
    },

    /* 서버에서 내 기록(user_id = 내 계정)을 받아 로컬에 합친다.
       서버 기록이 더 최근이면 서버 값을 쓴다. 실패해도 학습은 막지 않는다. */
    pull: function (done) {
      if (preview || !user) { if (done) done(null, 0); return; }
      var c = sb();
      if (!c) { if (done) done(null, 0); return; }
      var name = learnerName();
      c.from('conv_progress')
        .select('topic_id,kind,best,detail,updated_at')
        .eq('user_id', user.id)
        .then(function (res) {
          if (!res || res.error || !Array.isArray(res.data)) {
            if (res && res.error) console.info('[conv] 서버 불러오기 실패:', res.error.message);
            if (done) done((res && res.error) || null, 0);
            return;
          }
          var changed = 0;
          res.data.forEach(function (r) {
            var at = Date.parse(r.updated_at) || Date.now();
            if (!db.progress[name]) db.progress[name] = {};
            var t = db.progress[name][r.topic_id] || (db.progress[name][r.topic_id] = {});
            var detail = (r.detail && typeof r.detail === 'object') ? r.detail : {};
            /* 서버의 match 자리에 담긴 reply, find 자리에 담긴 roleplay 기록을 되돌린다 */
            var kind = r.kind;
            if (r.kind === 'match' && detail.game === 'reply') kind = 'reply';
            else if (r.kind === 'find' && detail.game === 'roleplay') kind = 'roleplay';
            var row = t[kind] || {};
            if (row.at && row.at > at) return;   /* 로컬이 더 최근이면 그대로 둔다 */
            delete detail.game;
            for (var k in detail) if (Object.prototype.hasOwnProperty.call(detail, k)) row[k] = detail[k];
            if (r.best != null) row.best = Number(r.best);
            row.at = at;
            t[kind] = row;
            t.last = Math.max(t.last || 0, at);
            changed++;
          });
          if (changed) persist();
          if (done) done(null, changed);
        });
    },

    soundOn: function () {
      return !db || db.sound !== false;
    },

    setSound: function (on) {
      if (!db) db = blank();
      db.sound = !!on;
      persist();
    },

    /* 시험·점검용: 저장된 원본 */
    raw: function () {
      return db;
    },
  };

  window.ConvStore = Store;
})();
