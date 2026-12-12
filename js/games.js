/* ============================================================
   말하기 영어 · 게임 5종 (이 순서로 20분 코스를 이어서 진행)
   1 사진 퀴즈 · 2 스스로 읽기 · 3 앞·뒤 대화 맞히기
   4 문장 어순 · 5 실전 롤플레이 대화 (마지막)
   끝나면 '다음 게임' 버튼으로 다음 게임을 이어서 연다.
   ============================================================ */
(function () {
  'use strict';

  var App = window.App;
  var $ = function (s, r) { return (r || document).querySelector(s); };
  var $$ = function (s, r) { return Array.prototype.slice.call((r || document).querySelectorAll(s)); };
  var esc = App.esc;
  var shuffle = App.shuffle;
  var CFG = window.CONV_CONFIG || {};
  var TH = CFG.thresholds || { read: 0.75, roleplay: 0.75 };
  var SR = window.SpeechRecognition || window.webkitSpeechRecognition;

  /* 한 번에 다 돌리지 않고 랜덤으로 가볍게 (5개 게임 ≈ 20분) */
  function pickSentences(topic, n) {
    return shuffle(topic.sentences).slice(0, Math.min(n, topic.sentences.length));
  }
  function chunk(arr, n) {
    var out = [];
    for (var i = 0; i < arr.length; i += n) out.push(arr.slice(i, i + n));
    return out;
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
     1. 사진 퀴즈  — 5문항 (한 번 섞은 30문장 중 20장을 4장씩 5세트, 사진 중복 0)
     문항마다 ① 새로운 사진 4장을 하나씩 보여 주며 문장을 들려주고
              ② 카드를 뒤집어 완전히 무작위로 섞은 뒤
              ③ 앞면을 보여 주고 정답 문장만 1번 들려주고 딱 1번 찍게 한다.
     ============================================================ */
  var Quiz = (function () {
    var QUIZ_N = 5;          /* 5문항 × 4장 = 20장 (30문장 중 20장만 쓰므로 그림이 겹치지 않는다) */
    var t = null, qs = [], qi = 0, score = 0, answered = false, picking = false;
    var token = 0, timers = [], autoNext = null, results = [];

    function later(fn, ms) {
      var id = setTimeout(fn, App.FAST ? Math.min(ms, 260) : ms);
      timers.push(id);
      return id;
    }
    function clearTimers() { timers.forEach(clearTimeout); timers = []; autoNext = null; }
    function alive(my) { return my === token && !!t; }
    function cardOrder() {
      return $$('#quizGrid .qcard').map(function (c) { return +c.getAttribute('data-idx'); }).join(',');
    }

    function start(topic) {
      t = topic;
      token++;
      clearTimers();
      /* 30문장을 한 번에 섞어 앞 20장을 4장씩 5세트로 나눠 쓴다.
         세트마다 그중 1장을 정답으로 뽑으므로, 5문항 20장의 사진이
         서로 한 장도 겹치지 않고 매번 완전히 새 사진으로 나온다. */
      qs = chunk(shuffle(t.sentences), 4).slice(0, QUIZ_N).map(function (set) {
        var s = set[Math.floor(Math.random() * set.length)];
        return { s: s, options: shuffle(set.slice()), order: '' };
      });
      qi = 0; score = 0; results = [];
      $('#quizTopic').textContent = t.title_en;
      render();
    }

    function cardHtml(o) {
      return '<button class="qcard face-down" data-idx="' + o.idx + '" aria-label="사진 카드" disabled>' +
        '<span class="qcard-inner">' +
          '<span class="qcard-front">' + App.photoHtml(t, o) + '<span class="qmark"></span></span>' +
          '<span class="qcard-back" aria-hidden="true">?</span>' +
        '</span>' +
      '</button>';
    }

    function render() {
      var q = qs[qi];
      answered = false;
      picking = false;
      $('#quizProgress').textContent = (qi + 1) + ' / ' + qs.length;
      $('#quizQ').textContent = 'Q' + (qi + 1);
      $('#quizScore').textContent = '맞은 개수 ' + score;
      $('#quizMsg').className = 'quiz-msg';
      $('#quizMsg').textContent = '먼저 사진 4장을 하나씩 보며 문장을 들어 보세요.';
      $('#quizNext').hidden = true;
      $('#quizNext').textContent = qi >= qs.length - 1 ? '결과 보기 →' : '다음 문제 →';
      $('#quizPlay').disabled = true;
      $('#quizPreview').hidden = false;
      var grid = $('#quizGrid');
      grid.className = 'quiz-grid dealing';
      grid.innerHTML = q.options.map(cardHtml).join('');
      preview(q, token);
    }

    /* ① 사진 4장을 순서대로 1회씩: 사진과 문장을 보여 주고 들려준다 */
    function preview(q, my) {
      var i = 0;
      (function step() {
        if (!alive(my)) return;
        if (i >= q.options.length) {
          $('#quizPreview').hidden = true;
          $('#qpPhoto').innerHTML = '';   /* 미리보기 그림을 지워 다음 화면에 겹쳐 그려지지 않게 */
          shuffleStage(q, my);
          return;
        }
        var s = q.options[i];
        $('#qpPhoto').innerHTML = App.photoHtml(t, s);
        $('#qpEn').innerHTML = App.renderEn(s);
        $('#qpKo').textContent = s.ko;
        $('#qpStep').textContent = (i + 1) + ' / ' + q.options.length;
        i++;
        App.Sound.play(audio(t, s), { text: s.en }).then(function () {
          if (!alive(my)) return;
          later(step, 480);
        });
      })();
    }

    /* ② 카드를 뒤집은 채로 완전히 무작위로 섞는다 */
    function shuffleStage(q, my) {
      if (!alive(my)) return;
      q.order = cardOrder();
      $('#quizMsg').textContent = '카드를 섞고 있어요…';
      var grid = $('#quizGrid');
      var rounds = 0;
      (function mix() {
        if (!alive(my)) return;
        if (rounds >= 3) {
          later(function () { revealStage(q, my); }, 380);
          return;
        }
        rounds++;
        shuffle($$('#quizGrid .qcard')).forEach(function (c) { grid.appendChild(c); });
        grid.classList.remove('mix');
        void grid.offsetWidth;
        grid.classList.add('mix');
        later(mix, 380);
      })();
    }

    /* ③ 앞면을 보여 주고 정답 문장 1번 → 1번 찍기 */
    function revealStage(q, my) {
      if (!alive(my)) return;
      /* 미리보기 순서 그대로 나오지 않게 한 번 더 비튼다 */
      if (cardOrder() === q.order) {
        var first = $('#quizGrid .qcard');
        if (first) $('#quizGrid').appendChild(first);
      }
      var grid = $('#quizGrid');
      grid.classList.remove('dealing', 'mix');
      $$('#quizGrid .qcard').forEach(function (c) { c.classList.remove('face-down'); });
      $('#quizMsg').className = 'quiz-msg';
      $('#quizMsg').textContent = '문장을 듣고 맞는 사진을 골라 보세요 — 한 번만 찍을 수 있어요.';
      later(function () {
        if (!alive(my)) return;
        /* 뒤집는 동작이 끝나고 소리가 시작될 때부터 누를 수 있다 */
        picking = true;
        $('#quizPlay').disabled = false;
        $$('#quizGrid .qcard').forEach(function (c) { c.disabled = false; });
        App.Sound.play(audio(t, q.s), { text: q.s.en });
      }, 520);
    }

    function pick(e) {
      var card = e.target.closest('.qcard');
      if (!card || answered || !picking || !t) return;
      answered = true;
      picking = false;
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
      picking = false;
      $('#quizPreview').hidden = true;
      t = null;
    }

    document.addEventListener('DOMContentLoaded', function () {
      $('#quizGrid').addEventListener('click', pick);
      $('#quizPlay').addEventListener('click', function () {
        if (t && picking) App.Sound.play(audio(t, qs[qi].s), { text: qs[qi].s.en });
      });
      $('#quizNext').addEventListener('click', function () { next(false); });
    });

    return { start: start, stop: stop };
  })();

  /* ============================================================
     3. 앞·뒤 대화 맞히기  — 엄선한 qa_pairs(3~8쌍) 만큼 문항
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

    /* qa_pairs → 문항 (토픽에 엄선해 둔 5~8쌍을 그대로 쓴다)
       물음의 방향도 짝 데이터(ask)를 따른다: 대부분 'after'(이 다음 문장은?),
       앞 문장이 100% 추론되는 질문-대답 쌍만 'before'(이 앞의 문장은?)로 둔다. */
    function buildQuestions(topic) {
      var byIdx = {};
      topic.sentences.forEach(function (s) { byIdx[s.idx] = s; });
      var pairs = (topic.qa_pairs || []).filter(function (p) {
        return byIdx[p.anchor] && byIdx[p.answer] && p.anchor !== p.answer;
      });
      var picked = shuffle(pairs).slice(0, Math.min(8, pairs.length));
      return picked.map(function (p) {
        var first = byIdx[p.anchor];
        var second = byIdx[p.answer];
        var dir = p.ask === 'before' ? 'before' : 'after';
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
      if (!qs.length) {
        /* 대화가 없는 토픽(나라 소개 등)은 건너뛰고 마지막 게임으로 안내 */
        App.modal({
          emoji: '💬',
          title: '이 토픽은 앞·뒤 대화가 없어요',
          body: '나라 소개 문장으로만 이루어진 토픽이라 앞·뒤 대화 맞히기는 건너뛰어요.<br>다음 게임인 어순 맞추기로 넘어갈게요.',
          buttons: [
            { label: '문장 어순 맞추기 →', kind: 'primary', onClick: function () { App.openMode('order'); } },
            { label: '홈으로', kind: 'ghost', onClick: function () { App.goHome(); } },
          ],
        });
        return;
      }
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
      /* 해석 토글은 start() 에서 한 번만 묶는다(여기서 또 묶으면 두 번 뒤집혀 안 열린다) */
    });

    return { start: start, stop: stop };
  })();

  /* ============================================================
     5. 실전 롤플레이 대화 (마지막 게임) — AI 호출 없이 100% 무료
     qa_pairs 에서 최대 6쌍을 뽑아 메신저 대화창으로 진행한다.
     상대(왼쪽) 말풍선은 원어민 MP3 가 자동 재생되고, 내 대답을
     마이크로 말해 App.similarity() 75% 를 넘기면 통과한다.
     ============================================================ */
  var Roleplay = (function () {
    var TURNS = 6;
    var THRESH = TH.roleplay || 0.75;
    var t = null, turns = [], ti = 0, token = 0, timers = [];
    var recog = null, listening = false, answered = false, scores = [];

    function later(fn, ms) {
      var id = setTimeout(fn, App.FAST ? Math.min(ms, 600) : ms);
      timers.push(id);
      return id;
    }
    function clearTimers() { timers.forEach(clearTimeout); timers = []; }
    function alive(my) { return my === token && !!t; }
    function byIdxOf(i) {
      if (!t) return null;
      for (var k = 0; k < t.sentences.length; k++) if (t.sentences[k].idx === i) return t.sentences[k];
      return null;
    }

    /* qa_pairs → 대화 차례. 상대가 먼저 말하고 내가 대답한다.
       ask:'before' 짝은 순서를 뒤집어 (앞 문장 = 내 대답, 기준 문장 = 상대 말) 로 놓는다. */
    function buildTurns(topic) {
      var byIdx = {};
      topic.sentences.forEach(function (s) { byIdx[s.idx] = s; });
      var pairs = (topic.qa_pairs || []).filter(function (p) {
        return p && p.anchor !== p.answer && byIdx[p.anchor] && byIdx[p.answer];
      });
      return shuffle(pairs).slice(0, Math.min(TURNS, pairs.length)).map(function (p) {
        var anchor = byIdx[p.anchor], answer = byIdx[p.answer];
        var before = p.ask === 'before';
        return { partner: before ? answer : anchor, mine: before ? anchor : answer };
      });
    }

    /* 말풍선 옆 작은 사진 썸네일 (사진이 없으면 토픽 이모지) */
    function thumb(s) {
      var url = s && s.img ? t.img_dir + '/' + s.img : '';
      var img = url && App.hasImage && App.hasImage(url)
        ? '<img src="' + esc(url) + '" alt="">' : '';
      return '<span class="chat-thumb">' + img + '<i>' + esc(t.emoji || '💬') + '</i></span>';
    }

    function scrollFeed() {
      var feed = $('#rpFeed');
      if (feed) feed.scrollTop = feed.scrollHeight;
    }

    function start(topic) {
      t = topic;
      token++;
      clearTimers();
      stopRecog();
      turns = buildTurns(topic);
      ti = 0;
      answered = false;
      scores = [];
      $('#rpTopic').textContent = t.title_en;
      $('#rpFeed').innerHTML = '';
      $('#rpProgress').textContent = turns.length ? '1 / ' + turns.length : '';
      bind();
      if (!turns.length) {
        /* 대화 짝이 없는 토픽(나라 소개 등)은 안내하고 홈으로 */
        $('#rpTurn').hidden = true;
        App.modal({
          emoji: '💬',
          title: '이 토픽은 실전 대화가 없어요',
          body: '나라 소개 문장으로만 이루어진 토픽이라 실전 롤플레이 대화는 건너뛰어요.<br>대화가 있는 다른 토픽에서 내 목소리로 대답해 볼까요?',
          buttons: [
            { label: '홈으로', kind: 'primary', onClick: function () { App.goHome(); } },
            { label: '사진 퀴즈부터 다시', kind: 'ghost', onClick: function () { App.openMode('quiz'); } },
          ],
        });
        return;
      }
      openTurn();
    }

    function openTurn() {
      if (!t) return;
      if (ti >= turns.length) { finish(); return; }
      var turn = turns[ti];
      answered = false;
      $('#rpProgress').textContent = (ti + 1) + ' / ' + turns.length;
      $('#rpTurn').hidden = false;
      var mine = $('#rpMine');
      mine.className = 'rp-mine';
      mine.innerHTML = String(turn.mine.en).split(/\s+/).map(function (w) {
        return '<span class="w">' + esc(w) + '</span>';
      }).join(' ');
      $('#rpKo').textContent = turn.mine.ko;
      $('#rpKo').hidden = true;
      $('#rpKoBtn').setAttribute('data-open', '0');
      $('#rpKoBtn').textContent = '해석 보기';
      $('#rpHide').textContent = '🙈 문장 가리기';
      $('#rpHeard').hidden = true;
      $('#rpWarn').hidden = true;
      $('#rpHint').textContent = '마이크를 누르고 대답해 보세요. 75%만 알아들어도 통과예요.';
      setMic(false, false);
      if (!SR) {
        $('#rpWarn').hidden = false;
        $('#rpWarn').textContent = '이 브라우저는 음성 인식을 지원하지 않아요. 🔊 힌트 듣기로 연습하고 패스하기로 넘어가세요.';
      }
      sayPartner(turn);
    }

    /* 상대 말풍선(왼쪽)이 올라오고 원어민 음성이 자동으로 흐른다 */
    function sayPartner(turn) {
      var my = token;
      var s = turn.partner;
      var row = document.createElement('div');
      row.className = 'chat-row them';
      row.setAttribute('data-s', s.idx);
      row.innerHTML = thumb(s) +
        '<div class="chat-stack">' +
          '<div class="chat-bubble">' +
            '<p class="chat-en">' + App.renderEn(s) + '</p>' +
            '<p class="chat-ko" hidden>' + esc(s.ko) + '</p>' +
          '</div>' +
          '<div class="chat-tools">' +
            '<button class="chat-mini" data-chat="play" type="button">🔊 다시 듣기</button>' +
            '<button class="chat-mini" data-chat="ko" type="button">해석 보기</button>' +
          '</div>' +
        '</div>';
      $('#rpFeed').appendChild(row);
      scrollFeed();
      later(function () {
        if (!alive(my)) return;
        App.Sound.play(audio(t, s), { text: s.en });
      }, 260);
    }

    /* 내 말풍선(오른쪽) */
    function pushMine(s) {
      var row = document.createElement('div');
      row.className = 'chat-row me';
      row.innerHTML = '<div class="chat-stack"><div class="chat-bubble">' +
        '<p class="chat-en">' + esc(s.en) + '</p></div></div>';
      $('#rpFeed').appendChild(row);
      scrollFeed();
    }

    function setMic(on, locked) {
      var b = $('#rpMic');
      if (!b) return;
      b.classList.toggle('listening', !!on);
      b.setAttribute('aria-pressed', on ? 'true' : 'false');
      b.textContent = locked ? '✓ 대답했어요'
        : on ? '🎙️ 듣고 있어요… 대답해 보세요' : '🎤 말해서 대답하기';
      b.disabled = !!locked;
    }

    function judge(text) {
      if (!t || answered) return;
      var turn = turns[ti];
      if (!turn) return;
      var clean = String(text || '').trim();
      if (!clean) {
        $('#rpHint').textContent = '잘 안 들렸어요. 한 번 더 또렷하게 말해 볼까요?';
        return;
      }
      $('#rpHeard').hidden = false;
      $('#rpHeard').textContent = '“' + clean + '”';
      /* 단어별 초록/빨강 */
      var res = App.wordMatch(turn.mine.en, clean);
      var ws = $$('#rpMine .w');
      res.ok.forEach(function (ok, k) {
        if (!ws[k]) return;
        ws[k].classList.toggle('ok', ok);
        ws[k].classList.toggle('miss', !ok);
      });
      var score = App.similarity(clean, turn.mine.en);
      if (score >= THRESH) {
        answered = true;
        scores.push(score);
        App.Sound.sfx('yes');
        $('#rpHint').textContent = 'Yes! ' + pct(score) + '% 알아들었어요. 대화가 이어져요!';
        pushMine(turn.mine);
        setMic(false, true);
        later(nextTurn, 1200);
      } else {
        App.Sound.chime('no');
        $('#rpHint').textContent = pct(score) + '% — 빨간 단어를 다시 한 번 말해 볼까요? (75%면 통과)';
      }
    }

    function listen() {
      if (!t || answered) return;
      if (!SR) {
        $('#rpWarn').hidden = false;
        $('#rpWarn').textContent = '이 브라우저는 음성 인식을 지원하지 않아요. 🔊 힌트 듣기로 연습하고 패스하기로 넘어가세요.';
        return;
      }
      if (listening) { stopRecog(); setMic(false, false); return; }
      var my = token;
      var finalText = '';
      try {
        recog = new SR();
      } catch (e) {
        $('#rpWarn').hidden = false;
        $('#rpWarn').textContent = '음성 인식을 시작할 수 없어요. 패스하기로 넘어가도 괜찮아요.';
        return;
      }
      recog.lang = 'en-US';
      recog.interimResults = true;
      recog.maxAlternatives = 3;
      recog.continuous = false;
      listening = true;
      setMic(true, false);
      $('#rpHeard').hidden = true;
      $('#rpHint').textContent = '듣고 있어요… 대답을 말해 보세요.';

      var finished = false;
      function finishNow(text) {
        if (finished) return;
        finished = true;
        listening = false;
        var r = recog;
        recog = null;
        if (r) { try { r.stop(); } catch (e) { /* 무시 */ } }
        if (!alive(my) || answered) { setMic(false, answered); return; }
        setMic(false, false);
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
          $('#rpHeard').hidden = false;
          $('#rpHeard').textContent = '“' + now + '”';
        }
      };
      recog.onerror = function (e) {
        if (e && (e.error === 'not-allowed' || e.error === 'service-not-allowed')) {
          $('#rpWarn').hidden = false;
          $('#rpWarn').textContent = '마이크 권한이 필요해요. 주소창의 마이크 아이콘에서 허용해 주세요.';
          finished = true;
          listening = false;
          setMic(false, false);
        } else if (e && e.error === 'no-speech') {
          finishNow(finalText);
        }
      };
      recog.onend = function () { finishNow(finalText.trim()); };
      try { recog.start(); } catch (e) { finishNow(''); }
      later(function () { finishNow(finalText.trim()); }, 9000);
    }

    function stopRecog() {
      listening = false;
      if (recog) { try { recog.stop(); } catch (e) { /* 무시 */ } recog = null; }
    }

    /* 패스하기 — 내 대답 말풍선을 올리고 다음 차례로 */
    function pass() {
      if (!t || answered) return;
      var turn = turns[ti];
      if (!turn) return;
      answered = true;
      stopRecog();
      setMic(false, true);
      $('#rpHint').textContent = '패스! 내 대답을 보여 주고 다음 차례로 넘어갈게요.';
      pushMine(turn.mine);
      later(nextTurn, 900);
    }

    function nextTurn() {
      if (!t || !answered) return;
      ti++;
      if (ti >= turns.length) { finish(); return; }
      openTurn();
    }

    function finish() {
      if (!t) return;
      var n = turns.length;
      var avg = scores.length
        ? scores.reduce(function (a, b) { return a + b; }, 0) / scores.length : 0;
      /* 말해서 통과한 차례가 있을 때만 점수를 남긴다(모두 패스면 점수 없음) */
      var rec = { turns: n, spoke: scores.length };
      if (scores.length) rec.best = avg;
      if (store()) store().mark(t.id, 'roleplay', rec);
      $('#rpTurn').hidden = true;
      $('#rpProgress').textContent = n + ' / ' + n;
      App.Sound.sfx('finish');
      App.modal({
        emoji: '🎉',
        title: '이번 토픽 5개 게임 모두 완료!',
        score: n + '턴 대화',
        body: '실전 롤플레이 대화까지 끝내고 <b>5개 게임을 모두 마쳤어요</b>.' +
          (scores.length
            ? '<br>내 목소리로 ' + scores.length + '번 대답했어요.'
            : '<br>다음엔 마이크로 직접 대답해 볼까요?') +
          '<br>홈으로 돌아가 다른 상황도 말해 볼까요?',
        buttons: [
          { label: '홈으로', kind: 'primary', onClick: function () { App.goHome(); } },
          { label: '한 번 더 (사진 퀴즈부터)', kind: 'ghost', onClick: function () { App.openMode('quiz'); } },
        ],
      });
    }

    function bind() {
      var feed = $('#rpFeed');
      if (feed.dataset.bound) return;
      feed.dataset.bound = '1';
      feed.addEventListener('click', function (e) {
        var btn = e.target.closest('[data-chat]');
        if (!btn || !t) return;
        var row = btn.closest('.chat-row');
        if (!row) return;
        var ko = row.querySelector('.chat-ko');
        if (btn.getAttribute('data-chat') === 'ko') {
          if (!ko) return;
          ko.hidden = !ko.hidden;
          btn.textContent = ko.hidden ? '해석 보기' : '해석 닫기';
          return;
        }
        var s = byIdxOf(+row.getAttribute('data-s'));
        if (s) { App.Sound.stop(); App.Sound.play(audio(t, s), { text: s.en }); }
      });
      $('#rpKoBtn').addEventListener('click', function () {
        var el = $('#rpKoBtn');
        var open = el.getAttribute('data-open') === '1';
        el.setAttribute('data-open', open ? '0' : '1');
        el.textContent = open ? '해석 보기' : '해석 닫기';
        $('#rpKo').hidden = open;
      });
      $('#rpHide').addEventListener('click', function () {
        var hidden = $('#rpMine').classList.toggle('hidden-text');
        $('#rpHide').textContent = hidden ? '👀 문장 보기' : '🙈 문장 가리기';
      });
      $('#rpListen').addEventListener('click', function () {
        if (!t || !turns[ti]) return;
        App.Sound.stop();
        App.Sound.play(audio(t, turns[ti].mine), { text: turns[ti].mine.en });
      });
      $('#rpPass').addEventListener('click', pass);
      $('#rpMic').addEventListener('click', listen);
    }

    function stop() {
      token++;
      clearTimers();
      stopRecog();
      answered = false;
      t = null;
    }

    return { start: start, stop: stop };
  })();

  /* ============================================================
     2. 스스로 읽어보기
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
     4. 문장 어순 맞추기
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
        title: '문장 어순 맞추기 끝!',
        score: queue.length + '문장',
        body: '어순까지 잡았어요. 이제 마지막 게임인 <b>실전 롤플레이 대화</b>로 가 볼까요?',
        buttons: [
          { label: nextLabel('order') || '다음 게임', kind: 'primary', onClick: function () { goNext('order'); } },
          { label: '한 번 더 맞추기', kind: 'ghost', onClick: function () { Order.start(t); } },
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
      var G = { quiz: Quiz, reply: Reply, read: Read, order: Order, roleplay: Roleplay }[mode];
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
