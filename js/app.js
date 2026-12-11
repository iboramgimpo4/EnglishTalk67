/* ============================================================
   말하기 영어 90 · 핵심 화면
   메인(90토픽) → 토픽 메뉴(6가지) → 학습 화면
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
      for (var i = 0; i < hw.length; i++) {
        var h = hw[i];
        if (h === n) return true;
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
      var rate = opts.rate || this.rate || 1;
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

  /* ── 메인: 90개 토픽 ──────────────────────────────── */
  function hasDone(t) {
    var p = window.ConvStore ? window.ConvStore.topic(t.id) : null;
    if (!p) return false;
    return !!(p.practice || p.quiz || p.match || p.read || p.order || p.find);
  }

  function topicCardHtml(t) {
    var done = hasDone(t);
    var stateLine = t.active
      ? '<span class="topic-state ready">30문장</span>'
      : '<span class="topic-state soon">준비 중</span>';
    var iconAttr = t.active && t.icon ? ' data-icon="' + esc(t.icon) + '"' : '';
    return '' +
      '<button class="topic-card' + (t.active ? '' : ' locked') + '" data-topic="' + esc(t.id) + '"' +
        ' aria-label="' + t.num + '번 ' + esc(t.title_ko) + (t.active ? '' : ' 준비 중') + '">' +
        '<span class="topic-icon' + (hasImage(t.icon) ? ' has-img' : '') + '" style="--bg:' + esc(t.color || '#eef2ff') + '"' + iconAttr + '>' +
          (hasImage(t.icon) ? '<img src="' + esc(t.icon) + '" alt="" onerror="this.remove();this.parentNode.classList.remove(\'has-img\')">' : '') +
          '<span class="topic-emoji" aria-hidden="true">' + t.emoji + '</span>' +
          (done ? '<span class="topic-done-badge" aria-label="학습 완료">✓</span>' : '') +
        '</span>' +
        '<span class="topic-title"><b>' + t.num + '</b>' + esc(t.title_en) + '</span>' +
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
    $('#openCount').textContent = openN;
    $('#soonCount').textContent = DATA.topics.length - openN;
    var name = window.ConvStore ? window.ConvStore.current() : '게스트';
    $('#heroName').textContent = name;
    $('#userName').textContent = name;
    $('#userAvatar').textContent = name === '게스트' ? '🙂' : name.slice(0, 1);
  }

  function goHome() {
    stopAll();
    state.topicId = null;
    state.mode = null;
    renderHome();
    showScreen('home');
  }

  /* ── 토픽 메뉴 ─────────────────────────────────────── */
  var MODES = [
    { key: 'practice', emoji: '🗣️', num: '1', title: 'Sentence Practice', desc: '30문장을 듣고 네 번씩 따라 말해요. 약 12분.' },
    { key: 'match', emoji: '🃏', num: '2', title: 'Photo Match', desc: '사진 4장씩 3세트(12장)를 기억하고, 섞인 사진을 찾아요.' },
    { key: 'find', emoji: '🎤', num: '3', title: 'Speak & Find', desc: '4장씩 2세트 — 말하고 싶은 사진의 문장을 직접 말해요.' },
    { key: 'read', emoji: '📖', num: '4', title: 'Read Aloud', desc: '랜덤 8문장을 소리 내어 읽고 알아들은 단어를 확인해요.' },
    { key: 'order', emoji: '🧩', num: '5', title: 'Word Order', desc: '랜덤 8문장의 단어 카드를 탭해 순서를 맞춰요.' },
    { key: 'quiz', emoji: '🏁', num: '6', title: 'Listening Quiz', desc: '랜덤 10문항을 듣고 사진을 골라 점수를 내요.' },
  ];

  function modeState(t, key) {
    var p = window.ConvStore ? window.ConvStore.topic(t.id) : null;
    if (!p || !p[key]) return '';
    var r = p[key];
    if (key === 'practice') return r.done ? '따라 말하기 완료' : '';
    if (key === 'quiz') return r.best != null ? '최고 ' + r.best + '점' : '완료';
    if (r.best != null) return Math.round(r.best * 100) + '%';
    return '완료';
  }

  function openTopic(topicId) {
    var t = topic(topicId);
    if (!t) return;
    if (!t.active) { toast('아직 준비 중인 토픽이에요. 곧 열려요!', ''); return; }
    stopAll();
    state.topicId = t.id;
    state.mode = null;
    renderMenu();
    showScreen('menu');
    Sound.unlock();
    Sound.play('assets/audio/topics/' + String(t.num).padStart(2, '0') + '.mp3', { text: t.title_en });
  }

  function renderMenu() {
    var t = topic(state.topicId);
    if (!t) return;
    $('#menuTitle').textContent = t.num + '번 토픽';
    $('#topicHead').innerHTML = '' +
      '<div class="th-icon' + (hasImage(t.icon) ? ' has-img' : '') + '" style="--bg:' + esc(t.color) + '">' +
        (hasImage(t.icon) ? '<img src="' + esc(t.icon) + '" alt="" onerror="this.remove()">' : t.emoji) +
      '</div>' +
      '<div><h2>' + t.num + '. ' + esc(t.title_en) + '</h2>' +
      '<p>' + esc(t.title_ko) + ' · ' + esc(t.category) + ' · ' + t.sentence_count + '문장</p></div>' +
      '<div class="th-meta"><b>6</b>가지 학습</div>';
    $('#menuGrid').innerHTML = MODES.map(function (m) {
      var s = modeState(t, m.key);
      return '' +
        '<button class="menu-card" data-mode="' + m.key + '">' +
          '<span class="mc-emoji" aria-hidden="true">' + m.emoji + '</span>' +
          '<span class="mc-num">STEP ' + m.num + '</span>' +
          '<span class="mc-title">' + esc(m.title) + '</span>' +
          '<span class="mc-desc">' + esc(m.desc) + '</span>' +
          (s ? '<span class="mc-state">' + esc(s) + '</span>' : '') +
        '</button>';
    }).join('');
  }

  function openMode(mode) {
    var t = topic(state.topicId);
    if (!t) return;
    state.mode = mode;
    if (mode === 'practice') { openPractice(); return; }
    showScreen(mode);
    if (window.Games && window.Games.start) window.Games.start(mode, t);
  }

  /* ── 1. 구문 연습 ──────────────────────────────────── */
  var P = { topic: null, idx: 0 };
  var Auto = { token: 0, running: false, paused: false, pass: 1 };

  function talkTime(en) {
    if (FAST) return 0.4;
    var words = String(en).trim().split(/\s+/).length;
    var s = 1.1 + words * 0.26;
    var lim = CFG.talkSeconds || { min: 3, max: 4 };
    return clamp(s, lim.min, lim.max);
  }

  function openPractice() {
    var t = topic(state.topicId);
    P.topic = t;
    P.idx = 0;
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
        if (Auto.running) stopAuto(true);
        selectSentence(+li.getAttribute('data-i'), true);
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
    $('#autoStart').textContent = '▶ 자동 진행';
    $('#autoStart').classList.remove('on');
    selectSentence(0, false);
    showScreen('practice');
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
    return isFinite(v) ? v : 1;
  }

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

  function startAuto() {
    if (Auto.running) return;
    Auto.running = true;
    Auto.paused = false;
    Auto.token++;
    Auto.pass = 1;
    $('#autoBar').hidden = false;
    $('#autoStart').textContent = '■ 자동 진행 중';
    $('#autoStart').classList.add('on');
    $('#autoPause').textContent = '일시정지';
    Sound.unlock();
    runAuto(Auto.token);
  }

  async function runAuto(token) {
    var t = P.topic;
    var n = t.sentences.length;
    for (var pass = 1; pass <= 2; pass++) {
      Auto.pass = pass;
      for (var i = 0; i < n; i++) {
        if (!autoAlive(token)) return;
        selectSentence(i, false);
        for (var rep = 1; rep <= 2; rep++) {
          if (!autoAlive(token)) return;
          setAutoPhase('LISTEN', (pass === 1 ? '1회차' : '2회차') + ' · ' + (i + 1) + '/' + n + '문장 · ' + rep + '/2회 따라 말하기');
          setAutoCount('🔊', 1);
          markListItem(i, 'listening', true);
          await Sound.play(audioUrl(t, t.sentences[i]), { rate: rateValue(), text: t.sentences[i].en });
          markListItem(i, 'listening', false);
          if (!autoAlive(token)) return;
          await waitWhilePaused(token);
          if (!autoAlive(token)) return;
          setAutoPhase('SPEAK', '따라 말해 보세요 · ' + (pass === 1 ? '1회차' : '2회차') + ' · ' + rep + '/2');
          await countdown(talkTime(t.sentences[i].en), token);
          setAutoCount('✓', 1);
          await new Promise(function (r) { setTimeout(r, FAST ? 30 : 380); });
        }
        markListItem(i, 'done', true);
      }
    }
    if (!autoAlive(token)) return;
    finishAuto();
  }

  function stopAuto(silent) {
    Auto.running = false;
    Auto.paused = false;
    Auto.token++;
    if (document.querySelector('#pList .sitem.listening')) {
      $$('#pList .sitem').forEach(function (li) { li.classList.remove('listening'); });
    }
    if (!silent) {
      $('#autoBar').hidden = true;
      $('#autoStart').textContent = '▶ 자동 진행';
      $('#autoStart').classList.remove('on');
    }
    Sound.stop();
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
    var wasRunning = Auto.running;
    Auto.running = false;
    Auto.paused = false;
    Auto.token++;
    $('#autoBar').hidden = true;
    $('#autoStart').textContent = '▶ 자동 진행';
    $('#autoStart').classList.remove('on');
    if (window.ConvStore && t) {
      window.ConvStore.mark(t.id, 'practice', { done: true, reps: 4, sentences: t.sentences.length });
    }
    Sound.sfx('finish');
    modal({
      emoji: '🎉',
      title: '문장 따라 말하기 끝! 게임으로!',
      body: '30문장을 두 바퀴, 모두 네 번씩 따라 말했어요.<br>이제 사진 섞기 매칭 게임으로 넘어가 볼까요?',
      buttons: [
        { label: '사진 섞기 게임 시작', kind: 'primary', onClick: function () { openMode('match'); } },
        { label: '여기서 마치기', kind: 'ghost', onClick: function () { openTopic(t.id); } },
      ],
    });
    if (!wasRunning) { /* 수동으로 끝낸 경우도 같은 안내 */ }
  }

  /* ── 사용자 선택 ───────────────────────────────────── */
  function openUserModal() {
    var names = window.ConvStore ? window.ConvStore.learners() : ['게스트'];
    var cur = window.ConvStore ? window.ConvStore.current() : '게스트';
    var list = names.map(function (n) {
      return '<button class="learner" data-name="' + esc(n) + '">' +
        '<b>' + esc(n === '게스트' ? '🙂' : n.slice(0, 1)) + '</b><span>' + esc(n) + '</span>' +
        (n === cur ? '<small>학습 중</small>' : '') + '</button>';
    }).join('');
    var root = $('#modalRoot');
    root.innerHTML = '' +
      '<div class="modal" role="dialog" aria-modal="true">' +
        '<div class="m-emoji">👤</div>' +
        '<h3>누가 학습하나요?</h3>' +
        '<p>이름마다 학습 기록이 따로 쌓여요.</p>' +
        '<div class="learner-list">' + list + '</div>' +
        '<div class="name-row"><input id="newLearner" maxlength="20" placeholder="새 학습자 이름"><button class="btn-primary" id="addLearner">추가</button></div>' +
        '<p class="tiny-note">단어장(SNword2000) 계정과 잇는 기능은 Supabase에 conv_ 테이블을 만든 뒤 켜집니다.</p>' +
        '<div class="m-btns"><button class="btn-ghost" id="closeUser">닫기</button></div>' +
      '</div>';
    root.hidden = false;
    root.onclick = function (e) { if (e.target === root) closeModal(); };
    root.firstElementChild.addEventListener('click', function (e) { e.stopPropagation(); });

    function choose(name) {
      window.ConvStore.setLearner(name);
      closeModal();
      renderHome();
      toast(name + '님, 반가워요!', 'ok');
    }
    $$('.learner', root).forEach(function (b) {
      b.addEventListener('click', function () { choose(b.getAttribute('data-name')); });
    });
    $('#addLearner', root).addEventListener('click', function () {
      var v = $('#newLearner', root).value.trim();
      if (!v) { toast('이름을 입력해 주세요.'); return; }
      choose(v);
    });
    $('#newLearner', root).addEventListener('keydown', function (e) {
      if (e.key === 'Enter') $('#addLearner', root).click();
    });
    $('#closeUser', root).addEventListener('click', closeModal);
  }

  /* ── 전역 클릭 · 초기화 ────────────────────────────── */
  document.addEventListener('click', function (e) {
    var el = e.target.closest ? e.target.closest('[data-act]') : null;
    if (!el) return;
    var act = el.getAttribute('data-act');
    if (act === 'home') { closeModal(); goHome(); }
    else if (act === 'menu') {
      closeModal();
      stopAll();
      var t = topic(state.topicId);
      if (t) { renderMenu(); showScreen('menu'); } else { goHome(); }
    } else if (act === 'user') { openUserModal(); }
    else if (act === 'prev') { if (Auto.running) stopAuto(true); selectSentence(P.idx - 1, true); }
    else if (act === 'next') { if (Auto.running) stopAuto(true); selectSentence(P.idx + 1, true); }
  });

  document.addEventListener('DOMContentLoaded', function () {
    renderChips();
    renderHome();
    /* 켜져 있으면 서버에 쌓인 그 사람 기록을 받아 화면에 바로 반영한다. */
    if (window.ConvStore && window.ConvStore.pull) {
      window.ConvStore.pull(function (err, changed) { if (!err && changed) renderHome(); });
    }
    $('#pPlay').addEventListener('click', function () {
      var t = P.topic;
      if (!t) return;
      Sound.unlock();
      Sound.play(audioUrl(t, t.sentences[P.idx]), { rate: rateValue(), text: t.sentences[P.idx].en });
    });
    $('#autoStart').addEventListener('click', function () {
      if (Auto.running) { stopAuto(); return; }
      startAuto();
    });
    $('#autoPause').addEventListener('click', pauseToggle);
    $('#autoStop').addEventListener('click', function () { stopAuto(); });
    $('#autoSkip').addEventListener('click', function () { finishAuto(); });
    $('#rateSelect').addEventListener('change', function () { Sound.rate = rateValue(); });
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
    $('#menuGrid').addEventListener('click', function (e) {
      var card = e.target.closest('.menu-card');
      if (!card) return;
      openMode(card.getAttribute('data-mode'));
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
    MODES: MODES,
    FAST: FAST,
    esc: esc,
    clamp: clamp,
    shuffle: shuffle,
    pad2: pad2,
    renderEn: renderEn,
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
    store: window.ConvStore,
  };
  window.App = App;
})();
