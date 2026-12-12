/* ============================================================
   말하기 영어 · 게임 5종
   1 사진 퀴즈 · 2 앞·뒤 대화 맞히기 · 3 목소리로 사진 찾기
   4 스스로 읽기 · 5 문장 어순
   끝나면 '다음 게임' 버튼으로 20분 코스를 이어서 진행한다.
   ============================================================ */
(function () {
  'use strict';

  var App = window.App;
  var $ = function (s, r) { return (r || document).querySelector(s); };
  var $$ = function (s, r) { return Array.prototype.slice.call((r || document).querySelectorAll(s)); };
  var esc = App.esc;
  var shuffle = App.shuffle;
  var CFG = window.CONV_CONFIG || {};
  var TH = CFG.thresholds || { find: 0.72, read: 0.75 };
  var SR = window.SpeechRecognition || window.webkitSpeechRecognition;

  function chunk(arr, n) {
    var out = [];
    for (var i = 0; i < arr.length; i += n) out.push(arr.slice(i, i + n));
    return out;
  }
  /* 한 번에 다 돌리지 않고 랜덤으로 가볍게 (5개 게임 ≈ 20분) */
  function pickSentences(topic, n) {
    return shuffle(topic.sentences).slice(0, Math.min(n, topic.sentences.length));
  }
  function wait(ms) {
    return new Promise(function (r) { setTimeout(r, App.FAST ? Math.min(ms, 60) : ms); });
  }
  function audio(t, s) { return App.audioUrl(t, s); }
  function store() { return window.ConvStore; }
  function pct(v) { return Math.round(v * 100); }

  /* 다음 게임 안내 (게임 1→2→3→4→5) */
  function nextLabel(key) {
    var k = App.nextGameKey(key);
    var g = k ? App.gameInfo(k) : null;
    if (!g) return null;
    return '다음 게임 · ' + g.title;
  }
  function goNext(key) {
    var k = App.nextGameKey(key);
    if (k) App.openMode(k);
  }

  var current = null;

  /* ============================================================
     1. 사진 퀴즈  — 10문항, 문항마다 새로운 사진 4장, 한 번만 찍기
     ============================================================ */
  var Quiz = (function () {
    var t = null, qs = [], qi = 0, score = 0, wrong = 0, answered = false;
    var token = 0, timers = [], autoNext = null, results = [];

    function later(fn, ms) {
      var id = setTimeout(fn, App.FAST ? Math.min(ms, 600) : ms);
      timers.push(id);
      return id;
    }
    function clearTimers() { timers.forEach(clearTimeout); timers = []; autoNext = null; }

    function start(topic) {
      t = topic;
      token++;
      clearTimers();
      /* 문항마다 새 사진 4장(정답 1 + 다른 사진 3)을 새로 뽑는다 */
      qs = shuffle(t.sentences).slice(0, 10).map(function (s) {
        var others = shuffle(t.sentences.filter(function (x) { return x.idx !== s.idx; })).slice(0, 3);
        return { s: s, options: shuffle([s].concat(others)) };
      });
      qi = 0; score = 0; wrong = 0; results = [];
      $('#quizTopic').textContent = t.title_en;
      render();
    }

    function render() {
      var q = qs[qi], s = q.s;
      answered = false;
      $('#quizProgress').textContent = (qi + 1) + ' / ' + qs.length;
      $('#quizQ').textContent = 'Q' + (qi + 1);
      $('#quizScore').textContent = '맞은 개수 ' + score;
      $('#quizMsg').className = 'quiz-msg';
      $('#quizMsg').textContent = '문장을 듣고 맞는 사진을 골라 보세요 — 한 번만 찍을 수 있어요.';
      $('#quizNext').hidden = true;
      $('#quizNext').textContent = qi >= qs.length - 1 ? '결과 보기 →' : '다음 문제 →';
      $('#quizGrid').innerHTML = q.options.map(function (o) {
        return '<button class="qcard" data-idx="' + o.idx + '" aria-label="사진 선택">' +
          App.photoHtml(t, o) + '<span class="qmark"></span></button>';
      }).join('');
      later(function () {
        if (!t) return;
        App.Sound.play(audio(t, s), { text: s.en });
      }, 320);
    }

    function pick(e) {
      var card = e.target.closest('.qcard');
      if (!card || answered || !t) return;
      answered = true;
      var s = qs[qi].s;
      var ok = +card.getAttribute('data-idx') === s.idx;
      var correct = $('#quizGrid').querySelector('.qcard[data-idx="' + s.idx + '"]');
      if (ok) {
        score++;
        card.classList.add('correct');
        if (card.querySelector('.qmark')) card.querySelector('.qmark').textContent = '✓';
        App.Sound.sfx('yes');
        $('#quizMsg').className = 'quiz-msg ok';
        $('#quizMsg').textContent = 'Yes! “' + s.en + '”';
      } else {
        wrong++;
        card.classList.add('wrong');
        if (card.querySelector('.qmark')) card.querySelector('.qmark').textContent = '✕';
        if (correct) {
          correct.classList.add('correct');
          if (correct.querySelector('.qmark')) correct.querySelector('.qmark').textContent = '✓';
        }
        App.Sound.sfx('no');
        $('#quizMsg').className = 'quiz-msg bad';
        $('#quizMsg').textContent = '아쉬워요. 정답은 “' + s.en + '” — 이 사진이에요.';
      }
      $$('#quizGrid .qcard').forEach(function (c) {
        if (!c.classList.contains('correct') && !c.classList.contains('wrong')) c.classList.add('dim');
      });
      results.push({ idx: s.idx, ok: ok });
      $('#quizScore').textContent = '맞은 개수 ' + score;
      $('#quizNext').hidden = false;
      /* 피드백을 잠깐 보여 주고 바로 다음 문항으로 */
      autoNext = later(function () { if (t) next(true); }, ok ? 1400 : 2200);
    }

    function next(auto) {
      if (!t) return;
      if (autoNext) { clearTimeout(autoNext); autoNext = null; }
      if (!answered) return;
      if (qi >= qs.length - 1) { finish(); return; }
      qi++;
      render();
    }

    function finish() {
      var percent = Math.round((score / qs.length) * 100);
      if (store() && t) store().mark(t.id, 'quiz', { best: score, total: qs.length, percent: percent, answers: results });
      var stars = percent >= 90 ? '★★★' : percent >= 70 ? '★★☆' : percent >= 50 ? '★☆☆' : '☆☆☆';
      var dots = results.map(function (r) {
        return '<i class="' + (r.ok ? 'ok' : 'no') + '">' + (r.ok ? '✓' : '✕') + '</i>';
      }).join('');
      App.modal({
        emoji: percent >= 70 ? '🏆' : '💪',
        title: '사진 퀴즈 결과',
        score: score + ' / ' + qs.length,
        stars: stars,
        body: '정답률 ' + percent + '%' + (percent >= 90 ? ' — 아주 잘했어요!' : percent >= 70 ? ' — 좋아요!' : ' — 한 번 더 도전해 볼까요?'),
        list: dots,
        buttons: [
          { label: nextLabel('quiz') || '다음 게임', kind: 'primary', onClick: function () { goNext('quiz'); } },
          { label: '한 번 더 풀기', kind: 'ghost', onClick: function () { Quiz.start(t); } },
          { label: '홈으로', kind: 'ghost', onClick: function () { App.goHome(); } },
        ],
      });
    }

    function stop() {
      token++;
      clearTimers();
      t = null;
    }

    document.addEventListener('DOMContentLoaded', function () {
      $('#quizGrid').addEventListener('click', pick);
      $('#quizPlay').addEventListener('click', function () {
        if (t) App.Sound.play(audio(t, qs[qi].s), { text: qs[qi].s.en });
      });
      $('#quizNext').addEventListener('click', function () { next(false); });
    });

    return { start: start, stop: stop };
  })();

  /* ============================================================
     2. 앞·뒤 대화 맞히기  — 8문항
     기준 문장을 보여 주고 '이 다음에 나올 문장 / 이 앞의 문장'을 고른다.
     ============================================================ */
  var Reply = (function () {
    var t = null, qs = [], qi = 0, score = 0, answered = false;
    var token = 0, timers = [], autoNext = null, results = [];

    function later(fn, ms) {
      var id = setTimeout(fn, App.FAST ? Math.min(ms, 600) : ms);
      timers.push(id);
      return id;
    }
    function clearTimers() { timers.forEach(clearTimeout); timers = []; autoNext = null; }
    function alive(my) { return my === token && !!t; }

    /* qa_pairs → 8문항 (짝이 모자라면 이어지는 문장으로 채운다) */
    function buildQuestions(topic) {
      var byIdx = {};
      topic.sentences.forEach(function (s) { byIdx[s.idx] = s; });
      var pairs = (topic.qa_pairs || []).filter(function (p) {
        return byIdx[p.anchor] && byIdx[p.answer] && p.anchor !== p.answer;
      });
      if (pairs.length < 8) {
        var have = {};
        pairs.forEach(function (p) { have[p.anchor + '>' + p.answer] = 1; });
        for (var i = 1; i < topic.sentences.length && pairs.length < 8; i++) {
          var a = topic.sentences[i - 1].idx, b = topic.sentences[i].idx;
          if (!have[a + '>' + b]) { pairs.push({ ask: 'after', anchor: a, answer: b }); have[a + '>' + b] = 1; }
        }
      }
      var picked = shuffle(pairs).slice(0, 8);
      /* 한 판에 '앞' 4문항 · '뒤' 4문항이 고르게 섞이게 한다 */
      var dirs = shuffle(picked.map(function (_, i) { return i % 2 ? 'before' : 'after'; }));
      return picked.map(function (p, qi) {
        /* 짝은 (앞 문장 → 뒤 문장) 순서다. 물음은 앞/뒤를 무작위로 골라
           '이 다음에 나올 문장은?'과 '이 앞의 문장은?'이 번갈아 나온다. */
        var first = byIdx[p.ask === 'before' ? p.answer : p.anchor];
        var second = byIdx[p.ask === 'before' ? p.anchor : p.answer];
        var dir = dirs[qi];
        var shown = dir === 'before' ? second : first;
        var correctS = dir === 'before' ? first : second;
        var others = shuffle(topic.sentences.filter(function (x) {
          return x.idx !== correctS.idx && x.idx !== shown.idx;
        })).slice(0, 3);
        return { ask: dir, anchor: shown, answer: correctS, options: shuffle([correctS].concat(others)) };
      });
    }

    function start(topic) {
      t = topic;
      token++;
      clearTimers();
      qs = buildQuestions(topic);
      qi = 0; score = 0; results = [];
      $('#replyTopic').textContent = t.title_en;
      /* 해석 토글은 한 번만 묶는다 */
      if (!$('#replyKoBtn').dataset.bound) {
        $('#replyKoBtn').dataset.bound = '1';
        $('#replyKoBtn').addEventListener('click', function () {
          var el = $('#replyKoBtn');
          var open = el.getAttribute('data-open') === '1';
          el.setAttribute('data-open', open ? '0' : '1');
          el.textContent = open ? '해석 보기' : '해석 닫기';
          $('#replyKo').hidden = open;
        });
      }
      render();
    }

    function render() {
      var q = qs[qi];
      answered = false;
      $('#replyProgress').textContent = (qi + 1) + ' / ' + qs.length;
      $('#replyTag').textContent = q.ask === 'before' ? '이 앞의 문장은?' : '이 다음에 나올 문장은?';
      $('#replyEn').innerHTML = App.renderEn(q.anchor);
      $('#replyPhoto').innerHTML = App.photoHtml(t, q.anchor);
      $('#replyKo').textContent = q.anchor.ko;
      $('#replyKo').hidden = true;
      $('#replyKoBtn').setAttribute('data-open', '0');
      $('#replyKoBtn').textContent = '해석 보기';
      $('#replyMsg').className = 'game-msg';
      $('#replyMsg').textContent = q.ask === 'before'
        ? '이 문장 앞에 오는 말을 골라 보세요.'
        : '이 문장 뒤에 이어질 말을 골라 보세요.';
      $('#replyNext').hidden = true;
      $('#replyNext').textContent = qi >= qs.length - 1 ? '결과 보기 →' : '다음 문제 →';
      $('#replyOptions').innerHTML = q.options.map(function (o) {
        return '<button class="rcard" data-idx="' + o.idx + '">' +
          '<span class="rcard-photo">' + App.photoHtml(t, o) + '</span>' +
          '<span class="rcard-en">' + App.renderEn(o) + '</span>' +
          '<span class="qmark"></span>' +
        '</button>';
      }).join('');
      clearTimers();
      later(function () {
        if (!t) return;
        App.Sound.play(audio(t, q.anchor), { text: q.anchor.en });
      }, 280);
    }

    function pick(e) {
      var card = e.target.closest('.rcard');
      if (!card || answered || !t) return;
      answered = true;
      var q = qs[qi];
      var ok = +card.getAttribute('data-idx') === q.answer.idx;
      var correct = $('#replyOptions').querySelector('.rcard[data-idx="' + q.answer.idx + '"]');
      if (ok) {
        score++;
        card.classList.add('correct');
        if (card.querySelector('.qmark')) card.querySelector('.qmark').textContent = '✓';
        App.Sound.sfx('yes');
        $('#replyMsg').className = 'game-msg ok';
        $('#replyMsg').textContent = 'Yes! 이어지는 문장이에요.';
        App.Sound.play(audio(t, q.answer), { text: q.answer.en });
      } else {
        card.classList.add('wrong');
        if (card.querySelector('.qmark')) card.querySelector('.qmark').textContent = '✕';
        if (correct) {
          correct.classList.add('correct');
          if (correct.querySelector('.qmark')) correct.querySelector('.qmark').textContent = '✓';
        }
        App.Sound.sfx('no');
        $('#replyMsg').className = 'game-msg bad';
        $('#replyMsg').textContent = '아쉬워요. 정답은 “' + q.answer.en + '”';
      }
      $$('#replyOptions .rcard').forEach(function (c) {
        if (!c.classList.contains('correct') && !c.classList.contains('wrong')) c.classList.add('dim');
      });
      results.push({ anchor: q.anchor.idx, answer: q.answer.idx, ok: ok });
      $('#replyNext').hidden = false;
      autoNext = later(function () { if (t) next(true); }, ok ? 1600 : 2400);
    }

    function next(auto) {
      if (!t) return;
      if (autoNext) { clearTimeout(autoNext); autoNext = null; }
      if (!answered) return;
      if (qi >= qs.length - 1) { finish(); return; }
      qi++;
      render();
    }

    function finish() {
      var percent = Math.round((score / qs.length) * 100);
      if (store() && t) store().mark(t.id, 'reply', { best: score, total: qs.length, percent: percent, answers: results });
      var dots = results.map(function (r) {
        return '<i class="' + (r.ok ? 'ok' : 'no') + '">' + (r.ok ? '✓' : '✕') + '</i>';
      }).join('');
      App.modal({
        emoji: percent >= 70 ? '🎉' : '💪',
        title: '앞·뒤 대화 맞히기 결과',
        score: score + ' / ' + qs.length,
        stars: percent >= 90 ? '★★★' : percent >= 70 ? '★★☆' : '★☆☆',
        body: score > 0
          ? '이어지는 문장을 ' + score + '번 맞혔어요.<br>대화의 흐름이 점점 보이기 시작해요!'
          : '이번엔 조금 어려웠나 봐요.<br>한 번 더 하면 앞뒤 흐름이 훨씬 잘 보일 거예요!',
        list: dots,
        buttons: [
          { label: nextLabel('reply') || '다음 게임', kind: 'primary', onClick: function () { goNext('reply'); } },
          { label: '한 번 더 하기', kind: 'ghost', onClick: function () { Reply.start(t); } },
          { label: '홈으로', kind: 'ghost', onClick: function () { App.goHome(); } },
        ],
      });
    }

    function stop() {
      token++;
      clearTimers();
      t = null;
    }

    document.addEventListener('DOMContentLoaded', function () {
      $('#replyOptions').addEventListener('click', pick);
      $('#replyNext').addEventListener('click', function () { next(false); });
      $('#replyPlay').addEventListener('click', function () {
        var q = qs[qi];
        if (t && q) App.Sound.play(audio(t, q.anchor), { text: q.anchor.en });
      });
      $('#replyKoBtn').addEventListener('click', function () {
        var el = $('#replyKoBtn');
        var open = el.getAttribute('data-open') === '1';
        el.setAttribute('data-open', open ? '0' : '1');
        el.textContent = open ? '해석 보기' : '해석 닫기';
        $('#replyKo').hidden = open;
      });
    });

    return { start: start, stop: stop };
  })();

  /* ============================================================
     3. 내 목소리로 사진 찾기
     ============================================================ */
  var Find = (function () {
    var t = null, sets = [], si = 0, order = [], found = {};
    var token = 0, timers = [], recog = null, listening = false, done = 0;

    function later(fn, ms) {
      var id = setTimeout(fn, App.FAST ? Math.min(ms, 90) : ms);
      timers.push(id);
      return id;
    }
    function clearTimers() { timers.forEach(clearTimeout); timers = []; }
    function alive(my) { return my === token && !!t; }

    function start(topic) {
      t = topic;
      token++;
      clearTimers();
      sets = chunk(pickSentences(t, 8), 4);  // 4장 × 2세트
      si = 0; done = 0;
      $('#findTopic').textContent = t.title_en;
      $('#findWarn').hidden = true;
      $('#findReveal').hidden = !!SR;
      if (!SR) {
        showWarn('이 브라우저는 음성 인식을 지원하지 않아요. 마이크로 녹음해 들어 보거나, 패스하기로 넘어가세요.');
      }
      openSet();
    }

    function openSet() {
      order = sets[si];
      found = {};
      $('#findProgress').textContent = '세트 ' + (si + 1) + ' / ' + sets.length;
      $('#findGrid').innerHTML = order.map(function (s) {
        return '<button class="find-card" data-idx="' + s.idx + '" aria-label="사진">' +
          App.photoHtml(t, s) +
          '<span class="fc-label">' + App.renderEn(s) + '</span>' +
        '</button>';
      }).join('');
      $('#findHint').textContent = SR
        ? '말하고 싶은 사진의 영어 문장을 마이크에 대고 말해 보세요.'
        : '사진을 고른 뒤 마이크를 누르면 4초 동안 녹음돼요.';
      $('#findHeard').hidden = true;
      $('#findWarn').hidden = !!SR;
      listening = false;
      setMic(false);
    }

    function setMic(on) {
      $('#findMic').classList.toggle('listening', on);
      $('#findMic').setAttribute('aria-pressed', on ? 'true' : 'false');
    }

    function showWarn(msg) {
      $('#findWarn').hidden = false;
      $('#findWarn').textContent = msg;
    }

    function evaluate(text) {
      if (!t) return;
      var clean = String(text || '').trim();
      if (!clean) {
        $('#findHint').textContent = '잘 안 들렸어요. 한 번 더 또렷하게 말해 볼까요?';
        return;
      }
      $('#findHeard').hidden = false;
      $('#findHeard').textContent = '“' + clean + '”';
      var best = null, bestScore = 0;
      order.forEach(function (s) {
        var sc = App.similarity(clean, s.en);
        if (sc > bestScore) { bestScore = sc; best = s; }
      });
      if (best && bestScore >= TH.find) {
        markFound(best, bestScore);
      } else {
        $('#findHint').textContent = '가장 비슷한 문장이 ' + pct(bestScore) + '%였어요. 조금 더 또렷하게 다시 말해 볼까요?';
        App.Sound.chime('no');
      }
    }

    function markFound(s, score) {
      var card = $('#findGrid').querySelector('.find-card[data-idx="' + s.idx + '"]');
      if (card) { card.classList.add('found', 'reveal'); }
      found[s.idx] = true;
      done++;
      App.Sound.sfx('yes');
      $('#findHint').textContent = 'Yes! “' + s.en + '” — 사진을 찾았어요!';
      if (Object.keys(found).length >= order.length) {
        later(function () {
          if (!t) return;
          nextSetOrFinish();
        }, 1300);
      }
    }

    function nextSetOrFinish() {
      if (si >= sets.length - 1) { finish(); return; }
      si++;
      openSet();
    }

    function revealAll() {
      $$('#findGrid .find-card').forEach(function (c) { c.classList.add('reveal'); });
      $('#findHint').textContent = '이 사진들의 문장이에요. 잘 기억해 두고 넘어갈게요.';
      later(function () {
        if (!t) return;
        nextSetOrFinish();
      }, 1800);
    }

    function pass() {
      if (!t) return;
      stopRecog();
      revealAll();
    }

    function stopRecog() {
      listening = false;
      setMic(false);
      if (recog) { try { recog.stop(); } catch (e) { /* 무시 */ } recog = null; }
    }

    function startRecog() {
      if (!t) return;
      if (!SR) { recordOnce(); return; }
      if (listening) { stopRecog(); return; }
      var my = token;
      var finalText = '';
      try {
        recog = new SR();
      } catch (e) {
        showWarn('음성 인식을 시작할 수 없어요. 패스하기로 넘어가도 괜찮아요.');
        return;
      }
      recog.lang = 'en-US';
      recog.interimResults = true;
      recog.maxAlternatives = 3;
      recog.continuous = false;
      listening = true;
      setMic(true);
      $('#findHeard').hidden = true;
      $('#findHint').textContent = '듣고 있어요… 문장을 말해 보세요.';

      var finished = false;
      function finishNow(text) {
        if (finished) return;
        finished = true;
        listening = false;
        setMic(false);
        var r = recog;
        recog = null;
        if (r) { try { r.stop(); } catch (e) { /* 무시 */ } }
        if (!alive(my)) return;
        evaluate(text);
      }
      recog.onresult = function (e) {
        var interim = '';
        for (var i = e.resultIndex; i < e.results.length; i++) {
          var res = e.results[i];
          if (res.isFinal) finalText += ' ' + res[0].transcript;
          else interim += ' ' + res[0].transcript;
        }
        var now = (finalText + ' ' + interim).trim();
        if (now) {
          $('#findHeard').hidden = false;
          $('#findHeard').textContent = '“' + now + '”';
        }
      };
      recog.onerror = function (e) {
        if (e && (e.error === 'not-allowed' || e.error === 'service-not-allowed')) {
          showWarn('마이크 권한이 필요해요. 주소창의 마이크 아이콘에서 허용해 주세요.');
          finished = true;
          listening = false;
          setMic(false);
        } else if (e && e.error === 'no-speech') {
          finishNow(finalText);
        }
      };
      recog.onend = function () { finishNow((finalText || '').trim()); };
      try { recog.start(); } catch (e) { finishNow(''); }
      later(function () { finishNow((finalText || '').trim()); }, 9000);
    }

    /* 음성 인식이 없는 브라우저: 4초 녹음 → 되돌려 듣기 */
    function recordOnce() {
      if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia || !window.MediaRecorder) {
        showWarn('이 브라우저에서는 마이크 녹음도 쓸 수 없어요. 패스하기로 넘어가 주세요.');
        return;
      }
      if (listening) return;
      navigator.mediaDevices.getUserMedia({ audio: true }).then(function (stream) {
        var chunks = [];
        var mr;
        try { mr = new MediaRecorder(stream); } catch (e) { showWarn('녹음을 시작할 수 없어요.'); return; }
        listening = true;
        setMic(true);
        $('#findHint').textContent = '녹음 중… 4초 동안 문장을 말해 보세요.';
        mr.ondataavailable = function (e) { if (e.data && e.data.size) chunks.push(e.data); };
        mr.onstop = function () {
          listening = false;
          setMic(false);
          stream.getTracks().forEach(function (tr) { tr.stop(); });
          try {
            var blob = new Blob(chunks, { type: mr.mimeType || 'audio/webm' });
            var url = URL.createObjectURL(blob);
            var a = new Audio(url);
            a.play().catch(function () { /* 무시 */ });
          } catch (e) { /* 무시 */ }
          revealAll();
        };
        mr.start();
        later(function () { try { mr.stop(); } catch (e) { /* 무시 */ } }, 4000);
      }).catch(function () {
        showWarn('마이크를 사용할 수 없어요. 브라우저 설정에서 마이크를 허용해 주세요.');
      });
    }

    function finish() {
      var totalSets = sets.length;
      var ratio = totalSets ? 1 : 0;
      if (store() && t) store().mark(t.id, 'find', { best: ratio, sets: totalSets });
      App.modal({
        emoji: '🎤',
        title: '목소리로 사진 찾기 끝!',
        score: totalSets + '세트',
        body: '내 목소리로 ' + totalSets + '세트를 모두 지나왔어요.<br>말이 점점 또렷해지고 있어요!',
        buttons: [
          { label: nextLabel('find') || '다음 게임', kind: 'primary', onClick: function () { goNext('find'); } },
          { label: '한 번 더 하기', kind: 'ghost', onClick: function () { Find.start(t); } },
          { label: '홈으로', kind: 'ghost', onClick: function () { App.goHome(); } },
        ],
      });
    }

    function stop() {
      token++;
      clearTimers();
      stopRecog();
      t = null;
    }

    document.addEventListener('DOMContentLoaded', function () {
      $('#findMic').addEventListener('click', startRecog);
      $('#findPass').addEventListener('click', pass);
      $('#findReveal').addEventListener('click', revealAll);
    });

    return { start: start, stop: stop };
  })();

  /* ============================================================
     4. 스스로 읽어보기
     ============================================================ */
  var Read = (function () {
    var t = null, queue = [], i = 0, token = 0, timers = [], recog = null, listening = false, scores = [];

    function later(fn, ms) {
      var id = setTimeout(fn, App.FAST ? Math.min(ms, 90) : ms);
      timers.push(id);
      return id;
    }
    function clearTimers() { timers.forEach(clearTimeout); timers = []; }
    function alive(my) { return my === token && !!t; }

    function start(topic) {
      t = topic;
      token++;
      clearTimers();
      stopRecog();
      queue = pickSentences(t, 8);   // 랜덤 8문장
      i = 0;
      scores = [];
      $('#readTopic').textContent = t.title_en;
      render();
    }

    function render() {
      var s = queue[i];
      $('#readProgress').textContent = (i + 1) + ' / ' + queue.length;
      $('#readPhoto').innerHTML = App.photoHtml(t, s);
      $('#readEn').innerHTML = String(s.en).split(/\s+/).map(function (w) {
        return '<span class="w">' + esc(w) + '</span>';
      }).join(' ');
      $('#readEn').classList.remove('hidden-text');
      $('#readKo').dataset.ko = s.ko;
      $('#readKo').setAttribute('data-open', '0');
      $('#readKo').textContent = '해석 보기';
      if (!$('#readKo').dataset.bound) {
        $('#readKo').dataset.bound = '1';
        $('#readKo').addEventListener('click', function () {
          var el = $('#readKo');
          var open = el.getAttribute('data-open') === '1';
          el.setAttribute('data-open', open ? '0' : '1');
          el.textContent = open ? '해석 보기' : (el.dataset.ko || '');
        });
      }
      $('#readHeard').hidden = true;
      $('#readWarn').hidden = true;
      $('#readHint').textContent = '마이크를 누르고 문장을 소리 내어 읽어 보세요.';
      $('#readHide').textContent = '🙈 문장 가리기';
      setMic(false);
    }

    function setMic(on) {
      $('#readMic').classList.toggle('listening', on);
      $('#readMic').setAttribute('aria-pressed', on ? 'true' : 'false');
    }

    function listen() {
      if (!t) return;
      if (!SR) {
        $('#readWarn').hidden = false;
        $('#readWarn').textContent = '이 브라우저는 음성 인식을 지원하지 않아요. 듣기로 문장을 확인하고 패스하기로 넘어가세요.';
        return;
      }
      if (listening) {
        if (recog) { try { recog.stop(); } catch (e) { /* 무시 */ } }
        return;
      }
      var my = token;
      var finalText = '';
      try { recog = new SR(); } catch (e) { return; }
      recog.lang = 'en-US';
      recog.interimResults = true;
      recog.maxAlternatives = 3;
      recog.continuous = false;
      listening = true;
      setMic(true);
      $('#readHeard').hidden = true;
      $('#readHint').textContent = '듣고 있어요… 읽어 보세요.';
      var finished = false;
      function finishNow(text) {
        if (finished) return;
        finished = true;
        listening = false;
        setMic(false);
        var r = recog; recog = null;
        if (r) { try { r.stop(); } catch (e) { /* 무시 */ } }
        if (!alive(my)) return;
        judge(text);
      }
      recog.onresult = function (e) {
        var interim = '';
        for (var k = e.resultIndex; k < e.results.length; k++) {
          var res = e.results[k];
          if (res.isFinal) finalText += ' ' + res[0].transcript;
          else interim += ' ' + res[0].transcript;
        }
        var now = (finalText + ' ' + interim).trim();
        if (now) {
          $('#readHeard').hidden = false;
          $('#readHeard').textContent = '“' + now + '”';
        }
      };
      recog.onerror = function (e) {
        if (e && (e.error === 'not-allowed' || e.error === 'service-not-allowed')) {
          $('#readWarn').hidden = false;
          $('#readWarn').textContent = '마이크 권한이 필요해요. 주소창의 마이크 아이콘에서 허용해 주세요.';
          finished = true; listening = false; setMic(false);
        }
      };
      recog.onend = function () { finishNow(finalText.trim()); };
      try { recog.start(); } catch (e) { finishNow(''); }
      later(function () { finishNow(finalText.trim()); }, 9000);
    }

    function judge(text) {
      var s = queue[i];
      var res = App.wordMatch(s.en, text || '');
      var words = $$('#readEn .w');
      res.ok.forEach(function (ok, k) {
        if (!words[k]) return;
        words[k].classList.toggle('ok', ok);
        words[k].classList.toggle('miss', !ok && !!text);
      });
      if (!text) {
        $('#readHint').textContent = '잘 안 들렸어요. 한 번 더 읽어 볼까요?';
        return;
      }
      scores.push(res.score);
      if (res.score >= TH.read) {
        App.Sound.sfx('yes');
        $('#readHint').textContent = 'Yes! ' + pct(res.score) + '% 알아들었어요.';
        later(next, 1300);
      } else {
        App.Sound.chime('no');
        $('#readHint').textContent = '알아들은 단어는 초록색이에요. ' + pct(res.score) + '% — 조금 더 또렷하게 읽어 볼까요?';
      }
    }

    function next() {
      if (!t) return;
      stopRecog();
      if (i >= queue.length - 1) { finish(); return; }
      i++;
      render();
    }

    function stopRecog() {
      listening = false;
      setMic(false);
      if (recog) { try { recog.stop(); } catch (e) { /* 무시 */ } recog = null; }
    }

    function finish() {
      var avg = scores.length ? scores.reduce(function (a, b) { return a + b; }, 0) / scores.length : 0;
      if (store() && t) store().mark(t.id, 'read', { best: avg, sentences: queue.length });
      App.modal({
        emoji: '📖',
        title: '스스로 읽어보기 끝!',
        score: pct(avg) + '%',
        body: queue.length + '문장을 끝까지 읽었어요.<br>평균 ' + pct(avg) + '%를 알아들었어요.',
        buttons: [
          { label: nextLabel('read') || '다음 게임', kind: 'primary', onClick: function () { goNext('read'); } },
          { label: '다시 읽기', kind: 'ghost', onClick: function () { Read.start(t); } },
          { label: '홈으로', kind: 'ghost', onClick: function () { App.goHome(); } },
        ],
      });
    }

    function stop() {
      token++;
      clearTimers();
      stopRecog();
      t = null;
    }

    document.addEventListener('DOMContentLoaded', function () {
      $('#readMic').addEventListener('click', listen);
      $('#readPass').addEventListener('click', next);
      $('#readListen').addEventListener('click', function () {
        if (t && queue[i]) App.Sound.play(audio(t, queue[i]), { text: queue[i].en });
      });
      $('#readHide').addEventListener('click', function () {
        var hidden = $('#readEn').classList.toggle('hidden-text');
        $('#readHide').textContent = hidden ? '👀 문장 보기' : '🙈 문장 가리기';
      });
    });

    return { start: start, stop: stop };
  })();

  /* ============================================================
     5. 문장 어순 맞추기
     ============================================================ */
  var Order = (function () {
    var t = null, queue = [], qi = 0, seq = [], placed = [], token = 0, timers = [], locked = false;

    function later(fn, ms) {
      var id = setTimeout(fn, App.FAST ? Math.min(ms, 90) : ms);
      timers.push(id);
      return id;
    }
    function clearTimers() { timers.forEach(clearTimeout); timers = []; }

    function start(topic) {
      t = topic;
      token++;
      clearTimers();
      queue = pickSentences(t, 8);   // 랜덤 8문장
      qi = 0;
      $('#orderTopic').textContent = t.title_en;
      open();
    }

    function open() {
      var s = queue[qi];
      locked = false;
      placed = [];
      seq = shuffle(String(s.en).split(/\s+/));
      if (seq.length > 1 && seq.join(' ') === String(s.en)) seq.reverse();
      $('#orderProgress').textContent = (qi + 1) + ' / ' + queue.length;
      $('#orderPhoto').innerHTML = App.photoHtml(t, s);
      $('#orderKo').dataset.ko = s.ko;
      $('#orderKo').setAttribute('data-open', '0');
      $('#orderKo').textContent = '해석 보기';
      if (!$('#orderKo').dataset.bound) {
        $('#orderKo').dataset.bound = '1';
        $('#orderKo').addEventListener('click', function () {
          var el = $('#orderKo');
          var open = el.getAttribute('data-open') === '1';
          el.setAttribute('data-open', open ? '0' : '1');
          el.textContent = open ? '해석 보기' : (el.dataset.ko || '');
        });
      }
      $('#orderMsg').textContent = '';
      $('#orderMsg').className = 'order-msg';
      $('#orderNext').hidden = true;
      render();
    }

    function render() {
      var s = queue[qi];
      var words = String(s.en).split(/\s+/);
      $('#orderAnswer').className = 'order-answer' + (placed.length ? ' filled' : '');
      $('#orderAnswer').innerHTML = placed.map(function (chip, k) {
        return '<button class="ochip" data-placed="' + k + '">' + esc(chip.word) + '</button>';
      }).join('') || '<span class="ph-text"></span>';
      $('#orderChips').innerHTML = seq.map(function (w, k) {
        var used = placed.some(function (p) { return p.src === k; });
        return '<button class="ochip' + (used ? ' used' : '') + '" data-src="' + k + '"' + (used ? ' disabled' : '') + '>' + esc(w) + '</button>';
      }).join('');
      if (placed.length === words.length) check();
    }

    function pick(e) {
      if (!t || locked) return;
      var answered = e.target.closest('#orderAnswer .ochip');
      if (answered) {
        var k = +answered.getAttribute('data-placed');
        placed.splice(k, 1);
        render();
        return;
      }
      var chip = e.target.closest('#orderChips .ochip');
      if (!chip) return;
      var src = +chip.getAttribute('data-src');
      if (placed.some(function (p) { return p.src === src; })) return;
      placed.push({ src: src, word: seq[src] });
      App.Sound.chime('ok');
      render();
    }

    function normalize(s) {
      return String(s).toLowerCase().replace(/[.,!?;:"]/g, '').replace(/\s+/g, ' ').trim();
    }

    function check() {
      var s = queue[qi];
      var mine = placed.map(function (p) { return p.word; }).join(' ');
      if (normalize(mine) === normalize(s.en)) {
        locked = true;
        $('#orderAnswer').classList.add('ok');
        $('#orderMsg').className = 'order-msg ok';
        $('#orderMsg').textContent = 'Yes! 문장을 완성했어요.';
        App.Sound.sfx('yes');
        App.Sound.play(audio(t, s), { text: s.en });
        if (store() && t) store().mark(t.id, 'order', { best: 1, sentences: t.sentences.length });
        later(function () {
          if (!t) return;
          next();
        }, 2000);
        $('#orderNext').hidden = false;
      } else {
        $('#orderAnswer').classList.add('bad');
        $('#orderMsg').className = 'order-msg bad';
        $('#orderMsg').textContent = '순서가 조금 달라요. 카드를 눌러 다시 맞춰 보세요.';
        App.Sound.chime('no');
        setTimeout(function () { $('#orderAnswer').classList.remove('bad'); }, 700);
      }
    }

    function next() {
      if (!t) return;
      if (qi >= queue.length - 1) { finish(); return; }
      qi++;
      open();
    }

    function reset() {
      placed = [];
      render();
      $('#orderMsg').textContent = '';
      $('#orderMsg').className = 'order-msg';
    }

    function hint() {
      var s = queue[qi];
      var first = String(s.en).split(/\s+/)[0];
      var target = null;
      $$('#orderChips .ochip').forEach(function (c) {
        if (c.textContent === first && !c.disabled) target = c;
      });
      $('#orderMsg').className = 'order-msg';
      $('#orderMsg').textContent = '첫 단어는 “' + first + '” 예요.';
      if (target) {
        target.style.outline = '3px solid #93c5fd';
        setTimeout(function () { target.style.outline = ''; }, 1600);
      }
    }

    function finish() {
      if (store() && t) store().mark(t.id, 'order', { best: 1 });
      App.modal({
        emoji: '🏁',
        title: '20분 코스 완주!',
        score: queue.length + '문장',
        body: '어순 맞추기까지 끝냈어요.<br>구문 연습부터 게임 5개까지 모두 지나왔어요. 정말 잘했어요!',
        buttons: [
          { label: '한 번 더 (사진 퀴즈부터)', kind: 'primary', onClick: function () { App.openMode('quiz'); } },
          { label: '홈으로', kind: 'ghost', onClick: function () { App.goHome(); } },
        ],
      });
    }

    function stop() {
      token++;
      clearTimers();
      t = null;
    }

    document.addEventListener('DOMContentLoaded', function () {
      $('#orderAnswer').addEventListener('click', pick);
      $('#orderChips').addEventListener('click', pick);
      $('#orderReset').addEventListener('click', reset);
      $('#orderHint').addEventListener('click', hint);
      $('#orderSkip').addEventListener('click', next);
      $('#orderNext').addEventListener('click', next);
    });

    return { start: start, stop: stop };
  })();

  /* ============================================================
     연결
     ============================================================ */
  window.Games = {
    start: function (mode, topic) {
      this.stopAll();
      var G = { quiz: Quiz, reply: Reply, find: Find, read: Read, order: Order }[mode];
      if (!G) return;
      current = G;
      G.start(topic);
    },
    stopAll: function () {
      if (current && current.stop) current.stop();
      current = null;
    },
  };
})();
