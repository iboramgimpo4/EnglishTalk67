/* ============================================================
   학습 기록 저장
   - 지금은 브라우저(localStorage)에 저장합니다.
   - config.js 의 supabase.enabled = true 이고 supabase-js 가
     페이지에 실려 있으면 같은 기록을 conv_ 테이블에도 보냅니다.
     (setup_conv_tables.sql 참고)
   ============================================================ */
(function () {
  'use strict';

  var LS_KEY = 'conv_app_v1';
  var DEFAULT = '게스트';

  function read() {
    try {
      var raw = localStorage.getItem(LS_KEY);
      if (!raw) return null;
      var d = JSON.parse(raw);
      if (!d || typeof d !== 'object') return null;
      if (!d.learners) d.learners = {};
      if (!d.progress) d.progress = {};
      if (!d.current) d.current = DEFAULT;
      return d;
    } catch (e) {
      return null;
    }
  }

  var db = read();
  if (!db) {
    db = { current: DEFAULT, learners: {}, progress: {}, sound: true };
    db.learners[DEFAULT] = { createdAt: Date.now() };
  }

  function persist() {
    try {
      localStorage.setItem(LS_KEY, JSON.stringify(db));
    } catch (e) {
      /* 저장 공간이 없어도 학습은 계속되게 한다 */
    }
  }

  var client = null;
  var cfg = (window.CONV_CONFIG || {}).supabase || {};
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

  var Store = {
    current: function () {
      return db.current || DEFAULT;
    },

    learners: function () {
      return Object.keys(db.learners);
    },

    setLearner: function (name) {
      name = String(name || '').trim().slice(0, 20);
      if (!name) return db.current;
      db.current = name;
      if (!db.learners[name]) db.learners[name] = { createdAt: Date.now() };
      persist();
      return name;
    },

    removeLearner: function (name) {
      if (!name || name === DEFAULT) return false;
      delete db.learners[name];
      delete db.progress[name];
      if (db.current === name) db.current = DEFAULT;
      persist();
      return true;
    },

    /* 그 사람의 토픽별 기록 */
    topic: function (topicId) {
      var byUser = db.progress[db.current] || {};
      return byUser[topicId] || null;
    },

    all: function () {
      return db.progress[db.current] || {};
    },

    /* kind: practice | match | find | read | order | quiz */
    mark: function (topicId, kind, value) {
      var user = db.current;
      if (!db.progress[user]) db.progress[user] = {};
      var t = db.progress[user][topicId];
      if (!t) t = db.progress[user][topicId] = {};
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
      if (kind === 'practice') Store.pushPractice(topicId, row);
      return row;
    },

    /* 서버 저장(설정이 켜져 있을 때만). 실패해도 학습은 막지 않는다. */
    push: function (topicId, kind, row) {
      var c = sb();
      if (!c) return;
      var name = db.current;
      var payload = {
        learner: name,
        topic_id: topicId,
        kind: kind,
        best: row.best == null ? null : row.best,
        detail: row,
        updated_at: new Date().toISOString(),
      };
      c.from('conv_progress')
        .upsert(payload, { onConflict: 'learner,topic_id,kind' })
        .then(function (res) {
          if (res && res.error) console.info('[conv] 서버 저장 실패:', res.error.message);
        });
    },

    /* 퀴즈 한 판 결과 → conv_quiz_results (한 판씩 쌓임) */
    pushQuiz: function (topicId, row) {
      var c = sb();
      if (!c) return;
      var total = Math.round(row.total || 10);
      var score = Math.round(typeof row.best === 'number' ? row.best : 0);
      var percent = typeof row.percent === 'number'
        ? Math.round(row.percent)
        : (total ? Math.round((score / total) * 100) : 0);
      c.from('conv_quiz_results')
        .insert({
          learner: db.current,
          topic_id: topicId,
          score: score,
          total: total,
          percent: percent,
          answers: Array.isArray(row.answers) ? row.answers : [],
        })
        .then(function (res) {
          if (res && res.error) console.info('[conv] 퀴즈 결과 저장 실패:', res.error.message);
        });
    },

    /* 구문 연습(따라 말하기) 마침 → conv_practice_log */
    pushPractice: function (topicId, row) {
      var c = sb();
      if (!c) return;
      c.from('conv_practice_log')
        .insert({
          learner: db.current,
          topic_id: topicId,
          rounds: Math.round(row.reps || 4),
          sentences: Math.round(row.sentences || 30),
          seconds: row.seconds == null ? null : Math.round(row.seconds),
        })
        .then(function (res) {
          if (res && res.error) console.info('[conv] 연습 기록 저장 실패:', res.error.message);
        });
    },

    /* 서버에서 그 사람 기록을 받아 로컬에 합친다(설정이 켜져 있을 때만).
       서버 기록이 더 최근이면 서버 값을 쓴다. 실패해도 학습은 막지 않는다. */
    pull: function (done) {
      var c = sb();
      if (!c) { if (done) done(null, 0); return; }
      var name = db.current;
      c.from('conv_progress')
        .select('topic_id,kind,best,detail,updated_at')
        .eq('learner', name)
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
            var row = t[r.kind] || {};
            if (row.at && row.at > at) return;   /* 로컬이 더 최근이면 그대로 둔다 */
            var detail = (r.detail && typeof r.detail === 'object') ? r.detail : {};
            for (var k in detail) if (Object.prototype.hasOwnProperty.call(detail, k)) row[k] = detail[k];
            if (r.best != null) row.best = Number(r.best);
            row.at = at;
            t[r.kind] = row;
            t.last = Math.max(t.last || 0, at);
            changed++;
          });
          if (changed) persist();
          if (done) done(null, changed);
        });
    },

    soundOn: function () {
      return db.sound !== false;
    },

    setSound: function (on) {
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
