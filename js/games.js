/* ============================================================
   말하기 영어 90 · 게임 5종
   2 사진 섞기 매칭 · 3 목소리로 사진 찾기 · 4 스스로 읽기
   5 문장 어순 · 6 실전 랜덤 퀴즈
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
  /* 한 번에 다 돌리지 않고 랜덤으로 가볍게 (전체 6개 메뉴 ≈ 20분) */
  function pickSentences(topic, n) {
    return shuffle(topic.sentences).slice(0, Math.min(n, topic.sentences.length));
  }
  function wait(ms) {
    return new Promise(function (r) { setTimeout(r, App.FAST ? Math.min(ms, 60) : ms); });
  }
  function audio(t, s) { return App.audioUrl(t, s); }
  function store() { return window.ConvStore; }
  function pct(v) { return Math.round(v * 100); }

  var current = null;

  /* ============================================================
     2. 사진 섞기 매칭 게임
     ============================================================ */
  var Match = (function () {
    var t = null, sets = [], si = 0, order = [], target = null;
    var phase = '', solved = 0, wrong = 0, askI = 0, token = 0, timers = [];

    function later(fn, ms) {
      var id = setTimeout(fn, App.FAST ? Math.min(ms, 90) : ms);
      timers.push(id);
      return id;
    }
    function clearTimers() { timers.forEach(clearTimeout); timers = []; }
    function alive(my) { return my === token && !!t; }

    function cardHtml(s, pos) {
      return '' +
        '<button class="mcard" data-pos="' + pos + '" data-idx="' + s.idx + '" aria-label="' + (pos + 1) + '번 사진">' +
          '<span class="mcard-inner">' +
            '<span class="mface front">' +
              '<span class="mnum">' + (pos + 1) + '</span>' +
              '<span class="mimg">' + App.photoHtml(t, s) + '</span>' +
              '<span class="msent">' + App.renderEn(s) + '</span>' +
              '<span class="mcheck">✓</span>' +
            '</span>' +
            '<span class="mface back" aria-hidden="true">?</span>' +
          '</span>' +
        '</button>';
    }

    function dots() {
      $('#matchDots').innerHTML = sets.map(function (_, i) {
        return '<i class="' + (i < si ? 'done' : i === si ? 'on' : '') + '"></i>';
      }).join('');
    }

    function start(topic) {
      t = topic;
      token++;
      clearTimers();
      sets = chunk(pickSentences(t, 12), 4);  // 4장 × 3세트
      si = 0; solved = 0; wrong = 0;
      $('#matchTopic').textContent = t.title_en;
      dots();
      openSet();
    }

    async function openSet() {
      var my = token;
      order = shuffle(sets[si]);
      askI = 0; solved = 0;
      phase = 'preview';
      $('#matchProgress').textContent = '세트 ' + (si + 1) + ' / ' + sets.length;
      $('#matchAsk').textContent = '사진과 문장을 기억해 두세요.';
      $('#matchMsg').textContent = '';
      $('#matchMsg').className = 'game-msg';
      $('#matchNext').hidden = true;
      $('#matchReplay').hidden = true;
      $('#matchGrid').className = 'match-grid';
      $('#matchGrid').innerHTML = order.map(cardHtml).join('');
      dots();
      await wait(320);
      for (var i = 0; i < order.length; i++) {
        if (!alive(my)) return;
        var card = $('#matchGrid').querySelector('.mcard[data-pos="' + i + '"]');
        if (card) card.classList.add('cue');
        $('#matchMsg').textContent = (i + 1) + ' / ' + order.length + ' — ' + order[i].en;
        await App.Sound.play(audio(t, order[i]), { text: order[i].en });
        if (card) card.classList.remove('cue');
        if (!alive(my)) return;
        await wait(260);
      }
      if (!alive(my)) return;

      /* 뒤집고 → 자리를 섞고 → 다시 펼친다 */
      $('#matchAsk').textContent = '사진을 뒤집어 섞을게요.';
      $('#matchGrid').querySelectorAll('.mcard').forEach(function (c) { c.classList.add('flipped'); });
      await wait(500);
      if (!alive(my)) return;
      order = shuffle(order);
      $('#matchGrid').classList.add('shuffling');
      $('#matchGrid').innerHTML = order.map(cardHtml).join('');
      $('#matchGrid').querySelectorAll('.mcard').forEach(function (c) { c.classList.add('flipped'); });
      await wait(420);
      if (!alive(my)) return;
      $('#matchGrid').classList.remove('shuffling');
      $('#matchGrid').querySelectorAll('.mcard').forEach(function (c) { c.classList.remove('flipped'); });
      await wait(320);
      if (!alive(my)) return;
      $('#matchGrid').classList.add('phase-ask');
      $('#matchAsk').textContent = '문장을 듣고 맞는 사진을 골라 보세요.';
      $('#matchReplay').hidden = false;
      ask();
    }

    function ask() {
      if (!t) return;
      if (askI >= order.length) { completeSet(); return; }
      target = order[askI];
      phase = 'ask';
      $('#matchMsg').className = 'game-msg';
      $('#matchMsg').textContent = '♪ ' + (askI + 1) + ' / ' + order.length + ' 번째 문장';
      App.Sound.play(audio(t, target), { text: target.en });
    }

    function onGridClick(e) {
      var card = e.target.closest('.mcard');
      if (!card || !t) return;
      var pos = +card.getAttribute('data-pos');
      var s = order[pos];
      if (!s) return;
      if (phase === 'preview') {
        App.Sound.play(audio(t, s), { text: s.en });
        return;
      }
      if (phase !== 'ask' || !target) return;
      if (card.classList.contains('solved')) {
        App.Sound.play(audio(t, s), { text: s.en });
        return;
      }
      if (s.idx === target.idx) {
        card.classList.add('solved');
        solved++;
        App.Sound.sfx('yes');
        $('#matchMsg').className = 'game-msg ok';
        $('#matchMsg').textContent = 'Yes! 정답이에요.';
        if (solved >= order.length) { completeSet(); return; }
        askI++;
        setTimeout(function () {
          if (!t) return;
          $('#matchMsg').textContent = '다음 문장이에요.';
          ask();
        }, App.FAST ? 60 : 700);
      } else {
        wrong++;
        card.classList.add('wrong');
        App.Sound.sfx('no');
        $('#matchMsg').className = 'game-msg bad';
        $('#matchMsg').textContent = 'Oops! 다시 들어 볼까요?';
        setTimeout(function () {
          card.classList.remove('wrong');
          if (target) App.Sound.play(audio(t, target), { text: target.en });
        }, App.FAST ? 80 : 800);
      }
    }

    function completeSet() {
      phase = 'done';
      App.Sound.sfx('great');
      $('#matchMsg').className = 'game-msg ok';
      $('#matchMsg').textContent = order.length + '장을 모두 찾았어요!';
      if (si >= sets.length - 1) {
        finish();
      } else {
        $('#matchNext').hidden = false;
      }
      dots();
    }

    function finish() {
      var total = 0, hit = 0;
      sets.forEach(function (g) { total += g.length; });
      hit = total;
      var acc = total + wrong > 0 ? hit / (total + wrong) : 1;
      if (store() && t) store().mark(t.id, 'match', { best: acc, sets: sets.length, wrong: wrong });
      var stars = acc >= 0.95 ? '★★★' : acc >= 0.8 ? '★★☆' : '★☆☆';
      App.modal({
        emoji: '🃏',
        title: '사진 섞기 게임 끝!',
        score: pct(acc) + '%',
        stars: stars,
        body: '사진 ' + total + '장을 모두 찾았어요.<br>틀린 횟수는 ' + wrong + '번이에요.',        buttons: [
          { label: '실전 랜덤 퀴즈 도전', kind: 'primary', onClick: function () { App.openMode('quiz'); } },
          { label: '한 번 더 하기', kind: 'ghost', onClick: function () { Match.start(t); } },
          { label: '토픽 메뉴로', kind: 'ghost', onClick: function () { App.openTopic(t.id); } },
        ],
      });
    }

    function stop() {
      token++;
      clearTimers();
      t = null;
      target = null;
    }

    /* 이벤트는 한 번만 */
    document.addEventListener('DOMContentLoaded', function () {
      $('#matchGrid').addEventListener('click', onGridClick);
      $('#matchReplay').addEventListener('click', function () {
        if (t && target) App.Sound.play(audio(t, target), { text: target.en });
      });
      $('#matchNext').addEventListener('click', function () {
        if (!t) return;
        si++;
        openSet();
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
      var my = token;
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
          { label: '스스로 읽어보기', kind: 'primary', onClick: function () { App.openMode('read'); } },
          { label: '한 번 더 하기', kind: 'ghost', onClick: function () { Find.start(t); } },
          { label: '토픽 메뉴로', kind: 'ghost', onClick: function () { App.openTopic(t.id); } },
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
          { label: '문장 어순 맞추기', kind: 'primary', onClick: function () { App.openMode('order'); } },
          { label: '다시 읽기', kind: 'ghost', onClick: function () { Read.start(t); } },
          { label: '토픽 메뉴로', kind: 'ghost', onClick: function () { App.openTopic(t.id); } },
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
        emoji: '🧩',
        title: '어순 맞추기 끝!',
        score: queue.length + '문장',
        body: queue.length + '문장을 모두 완성했어요.<br>이제 실전 랜덤 퀴즈로 확인해 볼까요?',
        buttons: [
          { label: '실전 랜덤 퀴즈', kind: 'primary', onClick: function () { App.openMode('quiz'); } },
          { label: '한 번 더', kind: 'ghost', onClick: function () { Order.start(t); } },
          { label: '토픽 메뉴로', kind: 'ghost', onClick: function () { App.openTopic(t.id); } },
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
     6. 실전 랜덤 퀴즈
     ============================================================ */
  var Quiz = (function () {
    var t = null, qs = [], qi = 0, score = 0, answered = false;
    var token = 0, timers = [], results = [];

    function later(fn, ms) {
      var id = setTimeout(fn, App.FAST ? Math.min(ms, 60) : ms);
      timers.push(id);
      return id;
    }
    function clearTimers() { timers.forEach(clearTimeout); timers = []; }

    function start(topic) {
      t = topic;
      token++;
      clearTimers();
      qs = shuffle(t.sentences).slice(0, 10);
      qi = 0; score = 0; results = [];
      $('#quizTopic').textContent = t.title_en;
      render();
    }

    function options(s) {
      var others = shuffle(t.sentences.filter(function (x) { return x.idx !== s.idx; })).slice(0, 3);
      return shuffle([s].concat(others));
    }

    function render() {
      var s = qs[qi];
      answered = false;
      $('#quizProgress').textContent = (qi + 1) + ' / ' + qs.length;
      $('#quizQ').textContent = 'Q' + (qi + 1);
      $('#quizScore').textContent = '맞은 개수 ' + score;
      $('#quizMsg').textContent = '문장을 듣고 맞는 사진을 골라 보세요.';
      $('#quizMsg').className = 'quiz-msg';
      $('#quizNext').hidden = true;
      $('#quizGrid').innerHTML = options(s).map(function (o) {
        return '<button class="qcard" data-idx="' + o.idx + '" aria-label="사진 선택">' +
          App.photoHtml(t, o) + '<span class="qmark"></span></button>';
      }).join('');
      later(function () {
        if (!t) return;
        App.Sound.play(audio(t, s), { text: s.en });
      }, 350);
    }

    function pick(e) {
      var card = e.target.closest('.qcard');
      if (!card || answered || !t) return;
      answered = true;
      var s = qs[qi];
      var ok = +card.getAttribute('data-idx') === s.idx;
      var correct = $('#quizGrid').querySelector('.qcard[data-idx="' + s.idx + '"]');
      if (ok) {
        score++;
        card.classList.add('correct');
        card.querySelector('.qmark').textContent = '✓';
        App.Sound.sfx('yes');
        $('#quizMsg').className = 'quiz-msg ok';
        $('#quizMsg').textContent = 'Yes! 정답이에요.';
      } else {
        card.classList.add('wrong');
        card.querySelector('.qmark').textContent = '✕';
        if (correct) {
          correct.classList.add('correct');
          correct.querySelector('.qmark').textContent = '✓';
        }
        App.Sound.sfx('no');
        $('#quizMsg').className = 'quiz-msg bad';
        $('#quizMsg').textContent = '아쉬워요. 정답 사진을 표시했어요.';
      }
      $$('#quizGrid .qcard').forEach(function (c) {
        if (!c.classList.contains('correct') && !c.classList.contains('wrong')) c.classList.add('dim');
      });
      results.push({ idx: s.idx, ok: ok });
      $('#quizScore').textContent = '맞은 개수 ' + score;
      $('#quizNext').hidden = false;
      $('#quizNext').textContent = qi >= qs.length - 1 ? '결과 보기 →' : '다음 문제 →';
    }

    function next() {
      if (!t) return;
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
        title: '실전 랜덤 퀴즈 결과',
        score: score + ' / ' + qs.length,
        stars: stars,
        body: '정답률 ' + percent + '%' + (percent >= 90 ? ' — 아주 잘했어요!' : percent >= 70 ? ' — 좋아요!' : ' — 한 번 더 도전해 볼까요?'),
        list: dots,
        buttons: [
          { label: '한 번 더 풀기', kind: 'primary', onClick: function () { Quiz.start(t); } },
          { label: '사진 섞기 게임', kind: 'ghost', onClick: function () { App.openMode('match'); } },
          { label: '토픽 메뉴로', kind: 'ghost', onClick: function () { App.openTopic(t.id); } },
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
        if (t) App.Sound.play(audio(t, qs[qi]), { text: qs[qi].en });
      });
      $('#quizNext').addEventListener('click', next);
    });

    return { start: start, stop: stop };
  })();

  /* ============================================================
     연결
     ============================================================ */
  window.Games = {
    start: function (mode, topic) {
      this.stopAll();
      var G = { match: Match, find: Find, read: Read, order: Order, quiz: Quiz }[mode];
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
