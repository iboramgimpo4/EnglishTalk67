#!/usr/bin/env python3
"""영어회화 웹앱 자체 점검 (Playwright).

로그인 화면 → 관리자(학생 계정 만들기·학생 현황·미리보기) → 학생 학습 화면까지
실제 코드 경로를 그대로 지나가며 확인한다. Supabase 응답만 시험용 가짜 서버로
바꿔 끼운다(진짜 계정·진짜 기록은 건드리지 않는다).

사용:  python3 tools/test_app.py
"""
import json
import os
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SYSROOT = "/workspace/work/sysroot"
os.environ["LD_LIBRARY_PATH"] = SYSROOT + "/usr/lib/x86_64-linux-gnu:" + SYSROOT + "/lib/x86_64-linux-gnu"

from playwright.sync_api import sync_playwright  # noqa: E402

PORT = 8791
BASE = f"http://127.0.0.1:{PORT}"
SHOTS = os.path.join(ROOT, "screenshots")
with open(os.path.join(ROOT, "data", "topics.json"), encoding="utf-8") as _f:
    TOPIC_N = len(json.load(_f)["topics"])
RESULTS = []
PENDING_IMAGES = []

ADMIN = {"id": "11111111-1111-4111-8111-111111111111", "username": "admin", "name": "선생님", "is_admin": True}
S1 = {"id": "22222222-2222-4222-8222-222222222222", "username": "minji1", "name": "김민지", "is_admin": False}
S2 = {"id": "33333333-3333-4333-8333-333333333333", "username": "junho2", "name": "박준호", "is_admin": False}

# ── 시험용 Supabase (supabase-js 대신 이 스크립트를 내려 준다) ─────────────
MOCK_JS = r"""
(function () {
  var profiles = [
    { id: "%(admin_id)s", username: "admin", name: "선생님", is_admin: true },
    { id: "%(s1_id)s", username: "minji1", name: "김민지", is_admin: false },
    { id: "%(s2_id)s", username: "junho2", name: "박준호", is_admin: false }
  ];
  window.__DB = {
    profiles: profiles.slice(),
    conv_progress: [
      { user_id: "%(s1_id)s", learner: "김민지", topic_id: "countries", kind: "practice", best: null,
        detail: { done: true, reps: 4, sentences: 30 }, updated_at: "2026-12-11T10:00:00+00:00" },
      { user_id: "%(s1_id)s", learner: "김민지", topic_id: "countries", kind: "quiz", best: 8,
        detail: { best: 8, total: 10 }, updated_at: "2026-12-11T10:20:00+00:00" },
      { user_id: "%(s1_id)s", learner: "김민지", topic_id: "hotel", kind: "find", best: 0.82,
        detail: { game: "roleplay", best: 0.82, turns: 6, spoke: 5 }, updated_at: "2026-12-11T10:30:00+00:00" },
      { user_id: "%(s2_id)s", learner: "박준호", topic_id: "hotel", kind: "read", best: 0.87,
        detail: { best: 0.87 }, updated_at: "2026-12-11T09:00:00+00:00" }
    ],
    conv_quiz_results: [
      { user_id: "%(s1_id)s", learner: "김민지", topic_id: "countries", score: 8, total: 10, percent: 80,
        created_at: "2026-12-11T10:20:00+00:00" }
    ],
    conv_practice_log: [
      { user_id: "%(s1_id)s", learner: "김민지", topic_id: "countries", rounds: 4, sentences: 30,
        created_at: "2026-12-11T10:00:00+00:00" }
    ]
  };
  window.__CALLS = { signIn: [], rpc: [], writes: [] };
  var S = window.__SESSION || null;
  if (sessionStorage.getItem("__mock_signed_out") === "1") S = null;
  window.__AUTH = { signedIn: !!S, user: S ? S.user : null };

  function rowsFor(table, filters, order) {
    var rows = (window.__DB[table] || []).slice();
    filters.forEach(function (f) {
      rows = rows.filter(function (r) { return String(r[f.col]) === String(f.val); });
    });
    if (order) {
      rows.sort(function (a, b) {
        var x = String(a[order.col] || ""), y = String(b[order.col] || "");
        return order.asc ? x.localeCompare(y) : y.localeCompare(x);
      });
    }
    return rows;
  }

  function builder(table) {
    var filters = [], order = null, mode = null, single = false;
    var api = {};
    api.select = function () { if (!mode) mode = "select"; return api; };
    api.eq = function (col, val) { filters.push({ col: col, val: val }); return api; };
    api.order = function (col, opt) { order = { col: col, asc: !(opt && opt.ascending === false) }; return api; };
    api.limit = function () { return api; };
    api.range = function () { return api; };
    api.single = function () { single = true; return api; };
    api.maybeSingle = function () { single = true; return api; };
    api.upsert = function (row) { mode = mode || "upsert"; window.__CALLS.writes.push({ table: table, kind: "upsert", row: row }); return api; };
    api.insert = function (row) { mode = mode || "insert"; window.__CALLS.writes.push({ table: table, kind: "insert", row: row }); return api; };
    api.update = function (row) { mode = mode || "update"; window.__CALLS.writes.push({ table: table, kind: "update", row: row }); return api; };
    api.delete = function () { mode = mode || "delete"; return api; };
    api.then = function (ok, ng) {
      var out;
      if (mode && mode !== "select") out = { data: null, error: null };
      else {
        var rows = rowsFor(table, filters, order);
        out = { data: single ? (rows[0] || null) : rows, error: null };
      }
      return Promise.resolve(out).then(ok, ng);
    };
    return api;
  }

  window.supabase = {
    createClient: function (url, key) {
      window.__SB_URL = url;
      window.__SB_KEY = key;
      return {
        auth: {
          getSession: function () {
            return Promise.resolve({ data: { session: window.__AUTH.signedIn ? { access_token: "test", user: window.__AUTH.user } : null }, error: null });
          },
          getUser: function () { return Promise.resolve({ data: { user: window.__AUTH.user }, error: null }); },
          signInWithPassword: function (cred) {
            window.__CALLS.signIn.push({ email: cred.email, password: cred.password });
            var id = String(cred.email || "").split("@")[0];
            var p = (window.__DB.profiles || []).filter(function (x) { return x.username === id; })[0];
            if (!p || cred.password !== "pw1234") {
              return Promise.resolve({ data: null, error: { message: "Invalid login credentials" } });
            }
            window.__AUTH.signedIn = true;
            window.__AUTH.user = { id: p.id, email: p.username + "@student.local" };
            return Promise.resolve({ data: { user: window.__AUTH.user, session: { access_token: "test" } }, error: null });
          },
          signOut: function () {
            window.__AUTH.signedIn = false;
            window.__AUTH.user = null;
            try { sessionStorage.setItem("__mock_signed_out", "1"); } catch (e) {}
            return Promise.resolve({ error: null });
          },
          onAuthStateChange: function () { return { data: { subscription: { unsubscribe: function () {} } } }; }
        },
        from: builder,
        rpc: function (name, params) {
          window.__CALLS.rpc.push({ name: name, params: params });
          if (name === "admin_create_student") {
            var u = params.p_username;
            var dup = (window.__DB.profiles || []).some(function (p) { return p.username === u; });
            if (dup) return Promise.resolve({ data: null, error: { message: "duplicate key value violates unique constraint" } });
            window.__DB.profiles.push({
              id: "99999999-9999-4999-8999-" + String(window.__DB.profiles.length).padStart(12, "0"),
              username: u, name: params.p_name, is_admin: false
            });
            return Promise.resolve({ data: { username: u }, error: null });
          }
          return Promise.resolve({ data: null, error: { message: "function " + name + " does not exist" } });
        }
      };
    }
  };
})();
""" % {"admin_id": ADMIN["id"], "s1_id": S1["id"], "s2_id": S2["id"]}


def session_js(user):
    if not user:
        return "window.__SESSION = null;"
    return "window.__SESSION = " + json.dumps({"user": {"id": user["id"], "email": user["username"] + "@student.local"}}) + ";"


def check(name, ok, detail=""):
    RESULTS.append({"name": name, "ok": bool(ok), "detail": str(detail)[:400]})
    print(("PASS  " if ok else "FAIL  ") + name + ("  · " + str(detail)[:200] if detail else ""))


def shot(page, name):
    os.makedirs(SHOTS, exist_ok=True)
    page.wait_for_timeout(260)
    page.screenshot(path=os.path.join(SHOTS, name))


def colors(page, selector):
    return page.eval_on_selector(selector, "el => getComputedStyle(el).color")


def header_fits(page):
    """상단 헤더 항목이 화면 밖으로 나가거나 글자가 잘리지 않았는지."""
    return page.evaluate("""() => {
      var vw = window.innerWidth, bad = [];
      ['#adminBtn', '#userChip', '#previewBadge', '#logoutBtn'].forEach(function (sel) {
        var el = document.querySelector(sel);
        if (!el || el.hidden || el.offsetParent === null) return;
        var r = el.getBoundingClientRect();
        if (r.width < 4 || r.left < -1 || r.right > vw + 1) {
          bad.push(sel + ' ' + Math.round(r.left) + '~' + Math.round(r.right) + '/' + vw);
        }
        if (el.scrollWidth > el.clientWidth + 1) bad.push(sel + ' 글자 잘림');
      });
      return bad;
    }""")


def start_server():
    p = subprocess.Popen(
        [sys.executable, "-m", "http.server", str(PORT), "--bind", "127.0.0.1"],
        cwd=ROOT,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    for _ in range(40):
        try:
            import urllib.request

            urllib.request.urlopen(BASE + "/index.html", timeout=1).read(10)
            return p
        except Exception:
            time.sleep(0.15)
    raise RuntimeError("로컬 서버가 뜨지 않았습니다")


def new_page(browser, user=None, **ctx_kw):
    """가짜 Supabase를 물린 페이지. user 를 주면 이미 로그인한 상태로 시작한다."""
    ctx = browser.new_context(locale="ko-KR", reduced_motion="reduce", **ctx_kw)
    ctx.route("**/supabase-js*", lambda route: route.fulfill(
        status=200, content_type="application/javascript", body=MOCK_JS))
    page = ctx.new_page()
    page.add_init_script(session_js(user))
    errors = []
    page.on("pageerror", lambda e: errors.append("pageerror: " + str(e)))
    page.on("console", lambda m: errors.append("console: " + m.text) if m.type == "error" else None)
    page.on("response", lambda r: PENDING_IMAGES.append(r.url) if r.status == 404 else None)
    page.errors = errors
    return ctx, page


# ══════════════════════════════════════════════════════════════
# 1. 로그인 · 관리자 · 미리보기
# ══════════════════════════════════════════════════════════════
def auth_flow(browser):
    ctx, page = new_page(browser, None, viewport={"width": 1280, "height": 800})
    page.goto(BASE + "/index.html", wait_until="load")

    # ① 로그인 화면
    page.wait_for_selector("#loginScreen:not([hidden])")
    check("로그인: 아이디·비밀번호 입력칸과 로그인 버튼",
          page.locator("#loginId").is_visible() and page.locator("#loginPw").is_visible()
          and page.locator("#loginBtn").is_visible(),
          page.locator("#loginBtn").inner_text())
    check("로그인: 로그인 전에는 앱 화면 감춤", page.locator("#app").is_hidden(), "app hidden")
    check("로그인: 이름 입력(게스트) 버튼 없음", page.locator("[data-act='user']").count() == 0, "없음")
    shot(page, "00_login_desktop.png")

    # ② 틀린 비밀번호
    page.fill("#loginId", "admin")
    page.fill("#loginPw", "wrong-pw")
    page.click("#loginBtn")
    page.wait_for_timeout(500)
    msg = page.locator("#loginMsg").inner_text()
    check("로그인: 틀린 비밀번호 안내", "비밀번호" in msg or "맞지" in msg, msg)
    check("로그인: 아이디는 {아이디}@student.local 로 보냄",
          page.evaluate("window.__CALLS.signIn[0].email") == "admin@student.local",
          page.evaluate("window.__CALLS.signIn[0].email"))

    # ③ 관리자 로그인 → 관리자 화면
    page.fill("#loginPw", "pw1234")
    page.click("#loginBtn")
    page.wait_for_selector("#screen-admin:not([hidden])", timeout=8000)
    check("관리자 로그인: 로그인 뒤 앱 화면", page.locator("#app").is_visible(), "보임")
    check("관리자 로그인: 관리자 화면으로 들어감", page.locator("#screen-admin").is_visible(), "관리자")
    check("관리자: 헤더에 이름·관리자·로그아웃",
          page.locator("#userName").inner_text() == "선생님"
          and page.locator("#adminBtn").is_visible() and page.locator("#logoutBtn").is_visible(),
          f"{page.locator('#userName').inner_text()} / 관리자 {page.locator('#adminBtn').is_visible()}")
    page.wait_for_selector("#adminRows .admin-row")
    check("관리자: 학생 목록(관리자 제외 2명)", page.locator("#adminRows .admin-row").count() == 2,
          page.locator("#adminRows .admin-row").count())
    check("관리자: 학생 계정 만들기 폼", page.locator("#newUsername").is_visible()
          and page.locator("#newPassword").is_visible() and page.locator("#newStudentBtn").is_visible(), "있음")
    shot(page, "20_admin_desktop.png")

    # ④ 학생 한 명 펼치기 → 토픽별 현황
    page.locator("#adminRows .admin-row").first.click()
    page.wait_for_timeout(200)
    detail = page.locator(".admin-detail").first
    check("관리자: 학생별 회화 현황(토픽·연습·퀴즈)",
          detail.is_visible() and "Countries" in detail.inner_text(),
          detail.inner_text().replace("\n", " ")[:120])
    check("관리자: 예전 find 자리에 담긴 롤플레이 기록을 '롤플레이'로 표시",
          "롤플레이 82%" in detail.inner_text(), detail.inner_text().replace("\n", " ")[:220])
    shot(page, "20b_admin_detail.png")

    # ⑤ 학생 계정 만들기
    page.fill("#newUsername", "sujin3")
    page.fill("#newName", "이수진")
    page.fill("#newPassword", "pw1234")
    page.click("#newStudentBtn")
    page.wait_for_timeout(600)
    check("관리자: 학생 계정 만들기 성공 안내", "만들었어요" in page.locator("#newStudentMsg").inner_text(),
          page.locator("#newStudentMsg").inner_text())
    rpc = page.evaluate("window.__CALLS.rpc[0]")
    check("관리자: admin_create_student RPC 로 만듦(단어장과 같은 함수)",
          rpc and rpc["name"] == "admin_create_student"
          and rpc["params"] == {"p_username": "sujin3", "p_password": "pw1234", "p_name": "이수진"}, rpc)
    page.wait_for_timeout(400)
    check("관리자: 만든 학생이 목록에 추가", page.locator("#adminRows .admin-row").count() == 3,
          page.locator("#adminRows .admin-row").count())
    page.fill("#newUsername", "sujin3")
    page.fill("#newName", "이수진")
    page.fill("#newPassword", "pw1234")
    page.click("#newStudentBtn")
    page.wait_for_timeout(500)
    check("관리자: 같은 아이디는 안내", "이미" in page.locator("#newStudentMsg").inner_text(),
          page.locator("#newStudentMsg").inner_text())

    # ⑥ 학생 화면 보기(미리보기): 저장하지 않는다
    page.click("#adminPreview")
    page.wait_for_selector("#screen-home:not([hidden])")
    page.wait_for_selector(".topic-card")
    check(f"미리보기: {TOPIC_N}토픽 학습 화면", page.locator(".topic-card").count() == TOPIC_N,
          page.locator(".topic-card").count())
    check("미리보기: 헤더에 미리보기 표시", page.locator("#previewBadge").is_visible(), "미리보기")
    before = page.evaluate("window.__CALLS.writes.length")
    page.evaluate("window.ConvStore.mark('countries','quiz',{best:5,total:10})")
    page.wait_for_timeout(200)
    after = page.evaluate("window.__CALLS.writes.length")
    check("미리보기: 학습해도 기록을 저장하지 않음", before == after, f"저장 {after - before}건")
    shot(page, "21_admin_preview_desktop.png")

    # ⑦ 관리자로 돌아가기
    page.click("#adminBtn")
    page.wait_for_selector("#screen-admin:not([hidden])")
    check("미리보기: 관리자로 돌아가기", page.locator("#screen-admin").is_visible(), "관리자")

    # ⑧ 로그아웃 → 다시 로그인 화면
    page.click("#logoutBtn")
    page.wait_for_selector("#loginScreen:not([hidden])", timeout=8000)
    check("로그아웃: 로그인 화면으로", page.locator("#loginScreen").is_visible() and page.locator("#app").is_hidden(), "로그인")

    # ⑨ 학생 로그인
    page.fill("#loginId", "minji1")
    page.fill("#loginPw", "pw1234")
    page.click("#loginBtn")
    page.wait_for_selector("#screen-home:not([hidden])", timeout=8000)
    page.wait_for_selector(".topic-card")
    check("학생 로그인: 홈으로", page.locator("#screen-home").is_visible(), "홈")
    check("학생: 헤더 이름", page.locator("#userName").inner_text() == "김민지",
          page.locator("#userName").inner_text())
    check("학생: 관리자 버튼 감춤", page.locator("#adminBtn").is_hidden(), "숨김")
    me = page.evaluate("({id: window.ConvStore.user().id, name: window.ConvStore.current(), admin: window.Auth.me().is_admin})")
    check("학생: ME·표시 이름 연결", me["id"] == S1["id"] and me["name"] == "김민지" and me["admin"] is False, me)
    check("학생: 내 기록만 불러옴(연습·퀴즈만 있어 ✓는 아직)",
          page.locator(".topic-done-badge").count() == 0 and
          sorted(page.evaluate("Object.keys(window.ConvStore.all())")) == ["countries", "hotel"],
          page.locator(".topic-done-badge").count())
    keys = page.evaluate("Object.keys(localStorage)")
    check("저장 키가 계정별로 분리", any(S1["id"] in k for k in keys), keys)

    page.evaluate("window.ConvStore.mark('hotel','quiz',{best:7,total:10,percent:70,answers:[]})")
    page.wait_for_timeout(400)
    w = page.evaluate("window.__CALLS.writes")
    prog = [x for x in w if x["table"] == "conv_progress"]
    quiz = [x for x in w if x["table"] == "conv_quiz_results"]
    check("학생 저장: conv_progress 에 user_id·learner",
          prog and prog[-1]["row"]["user_id"] == S1["id"] and prog[-1]["row"]["learner"] == "김민지",
          prog[-1]["row"] if prog else "없음")
    check("학생 저장: conv_quiz_results 에 user_id",
          quiz and quiz[-1]["row"]["user_id"] == S1["id"], quiz[-1]["row"] if quiz else "없음")
    shot(page, "22_student_home_desktop.png")

    app_errors = [e for e in page.errors]
    check("로그인·관리자: 콘솔 에러 0건", len(app_errors) == 0, "; ".join(app_errors[:5]))
    ctx.close()


# ══════════════════════════════════════════════════════════════
# 2. 학생 학습 흐름 (데스크톱): 토픽 → 구문 연습 → 게임 1~5
# ══════════════════════════════════════════════════════════════
AUDIO_SPY = r"""
(function () {
  var A = window.Audio;
  window.__AUDIO = [];
  window.__RATES = [];          /* 실제로 재생기에 걸린 playbackRate 기록 */
  window.Audio = function (src) {
    window.__AUDIO.push(String(src));
    return new A(src);
  };
  window.Audio.prototype = A.prototype;
  try {
    var d = Object.getOwnPropertyDescriptor(HTMLMediaElement.prototype, 'playbackRate');
    Object.defineProperty(HTMLMediaElement.prototype, 'playbackRate', {
      configurable: true,
      get: function () { return (d && d.get) ? d.get.call(this) : this.__pr; },
      set: function (v) {
        if (d && d.set) d.set.call(this, v);
        this.__pr = v;
        window.__RATES.push({ src: String(this.currentSrc || this.src || ''), rate: v });
      }
    });
  } catch (e) {}
})();
"""

# 음성 인식 흔들기: window.__SR_SCRIPT 에 넣은 대사가 한 번씩 "들은 것"으로 돌아온다
FAKE_SR = r"""
(function () {
  function SR() {
    this.lang = ''; this.interimResults = false; this.maxAlternatives = 1; this.continuous = false;
  }
  window.__SR_SCRIPT = window.__SR_SCRIPT || [];
  SR.prototype.start = function () {
    var self = this;
    var text = window.__SR_SCRIPT.shift() || '';
    setTimeout(function () {
      if (self.onresult) {
        var r = [{ transcript: text }];
        r.isFinal = true;
        self.onresult({ resultIndex: 0, results: [r] });
      }
      if (self.onend) self.onend();
    }, 40);
  };
  SR.prototype.stop = function () { if (this.onend) this.onend(); };
  window.SpeechRecognition = SR;
  window.webkitSpeechRecognition = SR;
})();
"""


def desktop(browser):
    # countries 에 아직 연습 기록이 없는 학생(박준호)으로 시작해 '처음 여는 화면'을 본다
    ctx, page = new_page(browser, S2, viewport={"width": 1280, "height": 800})
    page.add_init_script(AUDIO_SPY)

    page.goto(BASE + "/index.html?fast=1", wait_until="load")
    page.wait_for_selector(".topic-card")

    # 1. 메인: 토픽 목록
    cards = page.locator(".topic-card").count()
    active = page.locator(".topic-card:not(.locked)").count()
    locked = page.locator(".topic-card.locked").count()
    check(f"메인: 토픽 {TOPIC_N}개 그리드", cards == TOPIC_N, f"{cards}개 / {TOPIC_N}개")
    check(f"메인: {TOPIC_N}개 토픽 모두 열림", active == TOPIC_N and locked == 0, f"활성 {active}, 준비 중 {locked}")
    cats = page.evaluate("(window.CONV_DATA.categories || []).length")
    chips = page.locator(".chip")
    chip_text = [chips.nth(i).inner_text() for i in range(chips.count())]
    check("메인: 검색창·분류 칩", page.locator("#topicSearch").is_visible() and chips.count() == cats + 1
          and chip_text[0] == "전체",
          f"칩 {chips.count()}개 (분류 {cats}개 + 전체)")
    page.fill("#topicSearch", "호텔")
    page.wait_for_timeout(150)
    check("메인: 검색 '호텔' 결과", page.locator(".topic-card").count() == 1, page.locator(".topic-card").count())
    page.fill("#topicSearch", "")
    page.wait_for_timeout(120)
    icon_w = page.eval_on_selector(".topic-icon", "el => el.getBoundingClientRect().width")
    check("메인: 데스크톱 아이콘 확대(98px)", icon_w >= 96, f"{icon_w:.0f}px")
    check("메인: 아이콘마다 번호 배지", page.locator(".topic-num-badge").count() == TOPIC_N,
          page.locator(".topic-num-badge").count())
    check("메인: 번호는 아이콘 위 배지로만(제목 위 숫자 없음)", page.locator(".topic-title b").count() == 0,
          page.locator(".topic-title b").count())
    badge_style = page.eval_on_selector(
        '.topic-card[data-topic="countries"] .topic-num-badge',
        "el => { var s = getComputedStyle(el);"
        " return {r: s.borderTopLeftRadius, bg: s.backgroundColor, fg: s.color, bw: s.borderTopWidth}; }")
    check("메인: 번호표가 알림 배지가 아닌 둥근 네모(7px)·딥 슬레이트",
          badge_style["r"] == "7px" and badge_style["bg"] == "rgb(51, 65, 85)"
          and badge_style["fg"] == "rgb(255, 255, 255)", badge_style)
    check("메인: 카드에서 '30문장' 배지 제거",
          not page.eval_on_selector("#topicGrid", "el => el.innerText.indexOf('30문장') >= 0"),
          "30문장 없음")
    badge_box = page.locator('.topic-card[data-topic="countries"] .topic-num-badge').bounding_box()
    icon_box = page.locator('.topic-card[data-topic="countries"] .topic-icon').bounding_box()
    check("메인: 번호 배지가 아이콘 왼쪽 위에 붙음",
          bool(badge_box and icon_box) and abs(badge_box["x"] - icon_box["x"]) < 16
          and abs(badge_box["y"] - icon_box["y"]) < 16
          and badge_box["x"] + badge_box["width"] / 2 < icon_box["x"] + icon_box["width"] / 2,
          f"icon {icon_box['x']:.0f},{icon_box['y']:.0f} · badge {badge_box['x']:.0f},{badge_box['y']:.0f}")
    shot(page, "01_home_desktop.png")

    # 2. 토픽 클릭 → 제목 음원과 함께 바로 구문 연습
    page.evaluate("window.__AUDIO = []")
    page.click('.topic-card[data-topic="countries"]')
    page.wait_for_selector("#screen-practice:not([hidden])")
    page.wait_for_timeout(300)
    check("토픽 클릭: 6개 메뉴 화면 없이 구문 연습으로 직행",
          page.locator("#screen-menu").count() == 0 and page.locator("#screen-practice").is_visible(),
          "screen-menu 없음")
    title_num = page.evaluate("window.CONV_DATA.topics.filter(t => t.id === 'countries')[0].num")
    played = page.evaluate("window.__AUDIO")
    check("토픽 클릭: 토픽 제목 음원 재생",
          any(f"assets/audio/topics/{title_num:02d}.mp3" in x for x in played),
          str(played)[:160])
    check("구문 연습: 화면을 열면 '시작하기' 버튼이 바로 보임",
          page.locator("#startBtn").is_visible() and "시작하기" in page.locator("#startBtn").inner_text(),
          page.locator("#startBtn").inner_text().replace("\n", " "))
    check("구문 연습: '게임 시작' 버튼도 처음부터 활성",
          page.locator("#gameStart").is_visible() and page.locator("#gameStart").is_enabled()
          and "게임 시작" in page.locator("#gameStart").inner_text(),
          page.locator("#gameStart").inner_text())
    check("구문 연습: 아직 4회 전이라 게임 버튼은 보조 모양",
          page.evaluate("!document.querySelector('#gameStart').classList.contains('main')"), "보조")

    items = page.locator("#pList .sitem").count()
    check("구문연습: 문장 30개 목록", items == 30, f"{items}개")
    en_color = colors(page, "#pEn")
    hl_color = colors(page, "#pEn .hl")
    hl_text = page.locator("#pEn .hl").inner_text()
    check("구문연습: 나라 이름 파란색(#2563eb) 강조", hl_color == "rgb(37, 99, 235)", hl_color)
    check("구문연습: 나머지 문장은 검정(#111827)", en_color == "rgb(17, 24, 39)", en_color)
    check("구문연습: 강조 단어", hl_text.lower() == "the united states", hl_text)
    check("구문연습: 사진·문장 카운터", page.locator("#pPhotoBox").is_visible() and page.locator("#pIdx").inner_text() == "1",
          page.locator("#pIdx").inner_text())
    shot(page, "03_practice_desktop.png")

    # 3. 시작하기 → 자동재생(2회 × 2바퀴)
    page.evaluate("window.__AUDIO = []")
    page.click("#startBtn")
    page.wait_for_timeout(700)
    check("자동재생: 시작하면 진행 바가 뜨고 자동으로 넘어감",
          page.locator("#autoBar").is_visible()
          and page.locator("#autoPhase").inner_text() in ("LISTEN", "SPEAK")
          and page.evaluate("window.App.auto.running === true"),
          f"{page.locator('#autoPhase').inner_text()} / {page.locator('#autoDetail').inner_text()}")
    check("자동재생: 시작하기 버튼이 '멈추기'로 바뀜",
          "멈추기" in page.locator("#startBtn").inner_text(), page.locator("#startBtn").inner_text().replace("\n", " "))
    moved = page.evaluate("window.App.practice.idx")
    shot(page, "04_auto_desktop.png")

    # 4. 자동재생 중 문장을 누르면 즉시 멈추고 그 문장을 들려줌
    target_i = 8
    page.click(f"#pList .sitem[data-i='{target_i}']")
    page.wait_for_timeout(220)
    check("자동재생: 문장을 누르면 즉시 멈춤",
          page.evaluate("window.App.auto.running === false") and page.locator("#autoBar").is_hidden(),
          "running=false")
    check("자동재생: 누른 문장이 선택됨", page.locator("#pIdx").inner_text() == str(target_i + 1),
          page.locator("#pIdx").inner_text())
    played = page.evaluate("window.__AUDIO")
    check("자동재생: 누른 문장 소리 재생",
          any(f"assets/audio/countries/{target_i + 1:02d}.mp3" in x for x in played), str(played[-2:])[:160])
    check("자동재생: 멈춘 뒤 '이어서 자동재생' 버튼", page.locator("#resumeBtn").is_visible(),
          page.locator("#resumeNote").inner_text())

    # 5. 이어서 자동재생
    page.click("#resumeBtn")
    page.wait_for_timeout(500)
    check("이어서 자동재생: 누른 문장부터 다시 진행",
          page.evaluate("window.App.auto.running === true") and page.locator("#autoBar").is_visible()
          and page.locator("#resumeBtn").is_hidden(),
          f"idx={page.evaluate('window.App.auto.cur && window.App.auto.cur.i')}")
    check("이어서 자동재생: 멈췄던 문장 근처에서 이어짐",
          page.evaluate("window.App.auto.cur.i") >= target_i, page.evaluate("window.App.auto.cur.i"))
    page.click("#autoStop")
    page.wait_for_timeout(200)
    check("자동재생: 그만하기", page.evaluate("window.App.auto.running === false"), "멈춤")

    # 6. 4회 완주 → 게임 시작 버튼이 메인 버튼으로
    page.evaluate("window.App.finishAuto()")
    page.wait_for_selector("#modalRoot .modal")
    title = page.locator("#modalRoot .modal h3").inner_text()
    check("구문연습: 4회 완주 안내", "4회 따라 말하기 끝" in title, title)
    shot(page, "05_practice_done_modal.png")
    check("4회 완주: 게임 버튼이 '게임 시작하기!'로 강조",
          page.evaluate("document.querySelector('#gameStart').classList.contains('main')")
          and "게임 시작하기" in page.locator("#gameStart").inner_text(),
          page.locator("#gameStart").inner_text())
    check("4회 완주: 진행 기록 저장(practice)",
          page.evaluate("!!window.ConvStore.all()['countries'].practice.done"), "done")
    page.click("#modalRoot .m-btns .btn-primary")
    page.wait_for_selector("#screen-quiz:not([hidden])")
    page.wait_for_timeout(300)

    # 7. 게임 1 · 사진 퀴즈 (8문항: 새 사진 4장 하나씩 들려주기 → 섞기 → 1번 찍기)
    check("게임1: 문항 5개 표시(20장이 서로 겹치지 않게)", page.locator("#quizProgress").inner_text().strip() == "1 / 5",
          page.locator("#quizProgress").inner_text())
    check("게임1: 카드 4장", page.locator("#quizGrid .qcard").count() == 4,
          page.locator("#quizGrid .qcard").count())
    check("게임1: 시작하면 먼저 사진 미리보기", page.locator("#quizPreview").is_visible(), "미리보기")
    first_cards = page.eval_on_selector_all(
        "#quizGrid .qcard",
        "els => els.map(function (e) { return {down: e.classList.contains('face-down'), dis: e.disabled}; })")
    check("게임1: 미리보기 동안 카드는 뒤집혀 있고 누를 수 없음",
          len(first_cards) == 4 and all(c["down"] for c in first_cards) and all(c["dis"] for c in first_cards)
          and not page.locator("#quizPlay").is_enabled(),
          f"뒤집힘 {sum(1 for c in first_cards if c['down'])}/4 · 잠김 {sum(1 for c in first_cards if c['dis'])}/4")

    quiz_sets = []
    preview_ok = True
    preview_note = ""
    face_down_ok = True
    shuffled_ok = True
    shuffle_note = ""
    feedback_ok = True
    one_pick_ok = True
    correct_positions = set()

    for qi in range(5):
        if qi:
            page.wait_for_selector("#quizPreview:not([hidden])", timeout=25000)
        # ① 새 사진 4장을 하나씩 보여 주며 문장을 들려주는 단계
        seen_en, seen_src, seen_step = [], [], []
        deadline = time.time() + 25
        while time.time() < deadline:
            st = page.evaluate(
                "() => { var pv = document.querySelector('#quizPreview');"
                " var img = document.querySelector('#qpPhoto img');"
                " return {hidden: pv.hidden,"
                "  en: (document.querySelector('#qpEn') || {}).textContent || '',"
                "  src: img ? img.getAttribute('src') : '',"
                "  step: (document.querySelector('#qpStep') || {}).textContent || ''}; }")
            if st["hidden"]:
                break
            if st["en"] and st["en"] not in seen_en:
                seen_en.append(st["en"])
            if st["src"] and st["src"] not in seen_src:
                seen_src.append(st["src"])
            if st["step"] and st["step"] not in seen_step:
                seen_step.append(st["step"])
            page.wait_for_timeout(60)
        if len(seen_en) != 4 or len(seen_src) != 4 or sorted(seen_step) != ["1 / 4", "2 / 4", "3 / 4", "4 / 4"]:
            preview_ok = False
            preview_note = f"문장 {len(seen_en)}개 · 사진 {len(seen_src)}개 · 단계 {seen_step}"

        # 미리보기가 끝나면 카드는 여전히 뒤집힌 채 섞인다
        cards = page.eval_on_selector_all(
            "#quizGrid .qcard",
            "els => els.map(function (e) { var i = e.querySelector('img');"
            " return {idx: Number(e.dataset.idx), down: e.classList.contains('face-down'),"
            "  dis: e.disabled, src: i ? i.getAttribute('src') : ''}; })")
        if len(cards) != 4 or not all(c["down"] and c["dis"] for c in cards):
            face_down_ok = False
        preview_order = [c["idx"] for c in cards]
        quiz_sets.append(tuple(sorted(preview_order)))
        if sorted(seen_src) != sorted([c["src"] for c in cards if c["src"]]):
            preview_ok = False
            preview_note = "미리보기 사진과 카드 사진이 다름"
        if qi == 0:
            shot(page, "12_quiz_shuffle.png")   # 미리보기가 끝나고 카드를 섞는 장면

        # ② 섞은 뒤 앞면을 보여 주고 정답 문장을 들려준다 → 1번 찍기
        page.wait_for_function(
            "() => { var c = document.querySelector('#quizGrid .qcard');"
            " return !!c && !c.disabled && !c.classList.contains('face-down'); }", timeout=30000)
        page.wait_for_function("() => !document.querySelector('#quizPlay').disabled", timeout=8000)
        rcards = page.eval_on_selector_all("#quizGrid .qcard",
                                           "els => els.map(function (e) { return Number(e.dataset.idx); })")
        if rcards == preview_order or sorted(rcards) != sorted(preview_order):
            shuffled_ok = False
            shuffle_note = f"미리보기 {preview_order} → 섞은 뒤 {rcards}"

        page.locator("#quizGrid .qcard").first.click()
        page.wait_for_timeout(150)
        if page.locator("#quizGrid .qcard.correct, #quizGrid .qcard.wrong").count() == 0:
            feedback_ok = False
        score1 = page.locator("#quizScore").inner_text()
        correct_positions.add(page.evaluate(
            "() => Array.prototype.findIndex.call(document.querySelectorAll('#quizGrid .qcard'),"
            " function (e) { return e.classList.contains('correct'); })"))
        # 한 번 찍은 뒤 다른 카드를 눌러도 점수는 그대로
        page.locator("#quizGrid .qcard").nth(1).click()
        page.wait_for_timeout(80)
        if page.locator("#quizScore").inner_text() != score1:
            one_pick_ok = False
        if qi < 4:
            page.wait_for_function(
                "(n) => document.querySelector('#quizProgress').textContent.trim().indexOf(String(n) + ' /') === 0",
                arg=qi + 2, timeout=25000)
            page.wait_for_timeout(120)

    check("게임1: 문항마다 서로 다른 사진 4장 조합", len(set(quiz_sets)) == 5,
          f"서로 다른 조합 {len(set(quiz_sets))}/5")
    all_photos = [idx for st in quiz_sets for idx in st]
    check("게임1: 5문항 20장 사진이 한 장도 겹치지 않음",
          len(all_photos) == 20 and len(set(all_photos)) == 20,
          f"{len(set(all_photos))}장 / {len(all_photos)}장")
    check("게임1: 사진 4장을 하나씩 보여 주며 문장을 들려줌", preview_ok, preview_note or "4장 모두 확인")
    check("게임1: 섞는 동안 카드는 뒤집혀 있고 찍을 수 없음", face_down_ok, "뒤집힘 4/4")
    check("게임1: 섞은 뒤 정답이 미리보기 순서대로 나오지 않음", shuffled_ok, shuffle_note or "순서 뒤바뀜")
    check("게임1: 찍으면 바로 정답/오답 피드백", feedback_ok, "correct/wrong 표시")
    check("게임1: 한 문항에 딱 한 번만 찍힘", one_pick_ok, "두 번째 클릭 무시")
    check("게임1: 정답 카드 위치가 매번 달라짐", len(correct_positions) >= 2, sorted(correct_positions))
    page.wait_for_selector("#modalRoot .modal", timeout=20000)
    result = page.locator("#modalRoot .modal h3").inner_text()
    check("게임1: 결과 요약", "사진 퀴즈 결과" in result, result)
    shot(page, "13_quiz_result.png")
    nxt = page.locator("#modalRoot .m-btns .btn-primary").inner_text()
    check("게임1: 다음 게임은 '스스로 읽어보기'", "스스로 읽어보기" in nxt, nxt)
    page.click("#modalRoot .m-btns .btn-primary")
    page.wait_for_selector("#screen-read:not([hidden])")
    page.wait_for_timeout(300)

    # 8. 게임 2 · 스스로 읽어보기
    check("게임2: 랜덤 8문장 · 패스하기", page.locator("#readProgress").inner_text().strip() == "1 / 8"
          and page.locator("#readPass").is_visible(), page.locator("#readProgress").inner_text())
    page.click("#readHide")
    page.wait_for_timeout(150)
    check("게임2: 문장 가리기 동작", page.locator("#readEn.hidden-text").count() == 1, "가림")
    page.click("#readHide")
    shot(page, "10_read_desktop.png")
    for _ in range(8):
        page.click("#readPass")
        page.wait_for_timeout(140)
    page.wait_for_selector("#modalRoot .modal")
    nxt = page.locator("#modalRoot .m-btns .btn-primary").inner_text()
    check("게임2: 다음 게임은 '앞·뒤 대화 맞히기'", "앞·뒤 대화 맞히기" in nxt, nxt)
    page.click("#modalRoot .m-btns .btn-primary")
    page.wait_for_selector("#screen-reply:not([hidden])")
    page.wait_for_timeout(300)

    # 9. 게임 3 · 앞·뒤 대화 맞히기 (countries 는 나라 소개 문장이라 짝이 없다)
    page.wait_for_selector("#modalRoot .modal")
    skip_title = page.locator("#modalRoot .modal h3").inner_text()
    check("게임3: 대화 짝이 없는 토픽은 안내 뒤 다음 게임으로",
          "앞·뒤 대화가 없어요" in skip_title, skip_title)
    nxt = page.locator("#modalRoot .m-btns .btn-primary").inner_text()
    check("게임3: 건너뛸 때 '문장 어순 맞추기' 안내", "문장 어순 맞추기" in nxt, nxt)
    page.click("#modalRoot .m-btns .btn-primary")
    page.wait_for_selector("#screen-order:not([hidden])")
    page.wait_for_timeout(300)

    # 10. 게임 4 · 문장 어순 맞추기
    chips = page.locator("#orderChips .ochip").count()
    check("게임4: 단어 카드", chips >= 4, f"{chips}개")
    page.locator("#orderChips .ochip").nth(0).click()
    page.wait_for_timeout(150)
    check("게임4: 카드 탭 → 답 칸 이동", page.locator("#orderAnswer .ochip").count() == 1,
          page.locator("#orderAnswer .ochip").count())
    shot(page, "11_order_desktop.png")
    page.click("#orderReset")
    for _ in range(8):
        page.click("#orderSkip")
        page.wait_for_timeout(140)
    page.wait_for_selector("#modalRoot .modal")
    check("게임4: 완료 안내는 '문장 어순 맞추기 끝!'",
          "문장 어순 맞추기 끝" in page.locator("#modalRoot .modal h3").inner_text(),
          page.locator("#modalRoot .modal h3").inner_text())
    nxt = page.locator("#modalRoot .m-btns .btn-primary").inner_text()
    check("게임4: 다음 게임은 마지막 '실전 롤플레이 대화'", "실전 롤플레이 대화" in nxt, nxt)
    page.click("#modalRoot .m-btns .btn-primary")
    page.wait_for_selector("#screen-roleplay:not([hidden])")
    page.wait_for_timeout(400)

    # 11. 게임 5 · 실전 롤플레이 대화 (countries 는 대화 짝이 없어 안내 후 홈)
    page.wait_for_selector("#modalRoot .modal")
    rp_title = page.locator("#modalRoot .modal h3").inner_text()
    check("게임5: 대화 짝이 없는 토픽은 롤플레이를 건너뛴다고 안내",
          "실전 대화가 없어요" in rp_title, rp_title)
    check("게임5: 건너뛸 때도 '홈으로' 버튼", "홈으로" in page.locator("#modalRoot .m-btns .btn-primary").inner_text(),
          page.locator("#modalRoot .m-btns .btn-primary").inner_text())
    page.click("#modalRoot .m-btns .btn-primary")   # 홈으로
    page.wait_for_selector("#screen-home:not([hidden])")
    page.wait_for_timeout(200)

    # 12. 기록이 남았는지 · 서버 저장 형식
    kinds = page.evaluate("Object.keys(window.ConvStore.all()['countries'] || {})")
    for k in ("practice", "quiz", "read", "order"):
        check(f"기록: {k} 저장", k in kinds, str(kinds))
    check("기록: 대화 짝이 없어 reply 는 저장하지 않음", "reply" not in kinds, str(kinds))
    check("기록: 대화 짝이 없어 roleplay 도 저장하지 않음", "roleplay" not in kinds, str(kinds))
    writes = page.evaluate("window.__CALLS.writes")
    prog = [w["row"] for w in writes if w["table"] == "conv_progress" and w["row"].get("topic_id") == "countries"]
    check("서버 저장: user_id 가 내 계정", bool(prog) and all(r.get("user_id") == S2["id"] for r in prog),
          f"{len(prog)}건")
    check("서버 저장: quiz 는 기존 퀴즈 경로", any(w["table"] == "conv_quiz_results" for w in writes), "conv_quiz_results")
    check("서버 저장: 예전 'find' 자리에는 아무것도 쓰지 않음",
          not any(r.get("kind") == "find" for r in prog), "find 없음")

    # 13. 홈의 완료 배지 · 게임 n/3 표시
    card = page.locator('.topic-card[data-topic="countries"]')
    check("홈: 학습 완료 배지", card.locator(".topic-done-badge").count() == 1, "✓")
    check("홈: 게임 3/3 표시(대화·롤플레이 제외)", "3/3" in card.inner_text(), card.inner_text().replace("\n", " "))
    shot(page, "16_home_done.png")

    check("콘솔 에러 0건", len(page.errors) == 0, "; ".join(page.errors[:5]))
    ctx.close()


# ══════════════════════════════════════════════════════════════
# 2-2. 2바퀴 완주 → 차수 4회 갱신 · 연습 로그 한 줄
# ══════════════════════════════════════════════════════════════
def two_laps(browser):
    """문장 3개짜리 시험용 토픽으로 2바퀴(0.85× 2회 → 1× 2회)를 실제로 끝까지 돌린다."""
    ctx, page = new_page(browser, S2, viewport={"width": 1280, "height": 800})
    page.add_init_script(AUDIO_SPY)
    page.goto(BASE + "/index.html?fast=1", wait_until="load")
    page.wait_for_selector(".topic-card")

    page.evaluate("""() => {
      window.CONV_DATA.topics.push({
        num: 99, id: 'zz_speedcheck', title_ko: '배속 확인용', title_en: 'Speed Check', emoji: '🧪',
        category: '일상', active: true, sentence_count: 3,
        img_dir: 'assets/img/zz_speedcheck', audio_dir: 'assets/audio/zz_speedcheck',
        sentences: [
          { idx: 1, img: '01.jpg', en: 'One test sentence here.', ko: '하나' },
          { idx: 2, img: '02.jpg', en: 'Two test sentences here.', ko: '둘' },
          { idx: 3, img: '03.jpg', en: 'Three test sentences here.', ko: '셋' }
        ]
      });
    }""")
    page.evaluate("window.App.openTopic('zz_speedcheck')")
    page.wait_for_selector("#screen-practice:not([hidden])")
    page.wait_for_timeout(250)
    page.evaluate("window.__CALLS.writes = []")
    page.evaluate("window.__RATES = []")

    page.click("#startBtn")
    page.wait_for_function("() => window.App.auto.running === true", timeout=8000)
    page.wait_for_selector("#modalRoot .modal", timeout=120000)

    r = page.evaluate("window.__RATES.map(function (x) { return x.rate; })")
    title2 = page.locator("#modalRoot .modal h3").inner_text()
    rec2 = page.evaluate("((window.ConvStore.all()['zz_speedcheck'] || {}).practice) || null")
    check("2바퀴: 12회 재생이 0.85× 6회 → 1× 6회 순서",
          len(r) == 12 and all(abs(x - 0.85) < 0.001 for x in r[:6]) and all(abs(x - 1) < 0.001 for x in r[6:]),
          r)
    check("2바퀴: 완주하면 차수가 4회로 갱신", bool(rec2) and rec2.get("reps") == 4, rec2)
    check("2바퀴: 완주 안내는 '4회 따라 말하기 끝'", "4회 따라 말하기 끝" in title2, title2)
    shot(page, "44_four_reps_modal.png")
    log2 = page.evaluate("window.__CALLS.writes.filter(w => w.table === 'conv_practice_log' && w.row.topic_id === 'zz_speedcheck')")
    check("2바퀴: 연습 로그는 한 줄만(1바퀴·완주 중복 없음)", len(log2) == 1, f"{len(log2)}건")
    # 시험용 토픽의 음원·사진은 없으므로 404 는 뺀다
    errs2 = [e for e in page.errors if "404" not in e]
    check("2바퀴: 콘솔 에러 0건(404 제외)", len(errs2) == 0, "; ".join(errs2[:5]))
    ctx.close()


# ══════════════════════════════════════════════════════════════
# 2-3. 배속 규칙: 1회차 0.85× → 2회차 1× · 빠르게만 한 바퀴도 연습 완료 · 게임 1.0×
# ══════════════════════════════════════════════════════════════
def speed_rules(browser):
    ctx, page = new_page(browser, S2, viewport={"width": 1280, "height": 800})
    page.add_init_script(AUDIO_SPY)
    page.goto(BASE + "/index.html?fast=1", wait_until="load")
    page.wait_for_selector(".topic-card")

    def rates():
        return page.evaluate("window.__RATES.map(function (r) { return r.rate; })")

    def reset_rates():
        page.evaluate("window.__RATES = []")

    # ① 배속 선택지: 기본 0.85×
    sel = page.evaluate("""() => {
      var s = document.querySelector('#rateSelect');
      return { val: s.value, opts: Array.prototype.map.call(s.options, function (o) { return o.value; }) };
    }""")
    check("배속: 선택지 0.85·1·1.25 이고 기본 0.85×",
          sel["val"] == "0.85" and sel["opts"] == ["0.85", "1", "1.25"], sel)

    page.evaluate("window.App.openTopic('family')")
    page.wait_for_selector("#screen-practice:not([hidden])")
    page.wait_for_timeout(250)
    check("배속: 연습 화면에 '빠르게(1×)만 시작' 보조 버튼",
          page.locator("#fastBtn").is_visible() and "1×" in page.locator("#fastBtn").inner_text(),
          page.locator("#fastBtn").inner_text())

    # ② 문장을 직접 눌러 들을 때도 0.85×
    reset_rates()
    page.click("#pList .sitem[data-i='2']")
    page.wait_for_timeout(400)
    r = rates()
    check("배속: 문장 터치 재생은 0.85×", bool(r) and abs(r[-1] - 0.85) < 0.001, r[-3:])

    # ③ 시작하기 → 1회차는 0.85×
    reset_rates()
    page.click("#startBtn")
    page.wait_for_function("() => window.App.auto.running === true", timeout=8000)
    page.wait_for_timeout(320)
    r = rates()
    detail = page.locator("#autoDetail").inner_text()
    check("자동진행 1회차: 0.85× 로 재생", bool(r) and abs(r[0] - 0.85) < 0.001, r[:4])
    check("자동진행 1회차: 진행 배너에 '1회차(0.85×)'", "1회차(0.85×)" in detail, detail)
    page.click("#autoStop")
    page.wait_for_timeout(220)

    # ④ 빠르게(1×)만 시작 → 2회차 1× 부터, 1회차는 돌지 않음
    reset_rates()
    page.click("#fastBtn")
    page.wait_for_function("() => window.App.auto.running === true", timeout=8000)
    page.wait_for_timeout(320)
    r = rates()
    detail2 = page.locator("#autoDetail").inner_text()
    check("빠른 시작: 2회차(pass 2)부터 시작", page.evaluate("window.App.auto.cur.pass") == 2,
          page.evaluate("window.App.auto.cur.pass"))
    check("빠른 시작: 1.0× 로 재생", bool(r) and abs(r[0] - 1) < 0.001, r[:4])
    check("빠른 시작: 진행 배너에 '2회차(1×)'", "2회차(1×)" in detail2, detail2)

    # ⑤ 일시정지 → 다시 진행해도 자동 진행 상태가 꼬이지 않음
    page.click("#autoPause")
    page.wait_for_timeout(200)
    check("일시정지: 멈춰 있고 진행 바는 그대로",
          page.evaluate("window.App.auto.paused === true && window.App.auto.running === true")
          and page.locator("#autoBar").is_visible(),
          page.locator("#autoPhase").inner_text())
    page.click("#autoPause")
    page.wait_for_timeout(300)
    check("다시 진행: 일시정지가 풀리고 같은 회차에서 이어짐",
          page.evaluate("window.App.auto.paused === false && window.App.auto.running === true")
          and page.evaluate("window.App.auto.cur.pass") == 2,
          page.evaluate("window.App.auto.cur.pass"))
    page.click("#autoStop")
    page.wait_for_timeout(220)

    # ⑥ 빠르게만 한 바퀴를 끝내도 연습 완료로 저장 (마지막 두 문장으로 짧게)
    page.evaluate("window.App.openTopic('weathertalk')")
    page.wait_for_selector("#screen-practice:not([hidden])")
    page.wait_for_timeout(250)
    page.evaluate("window.__CALLS.writes = []")
    page.evaluate("window.App.startFresh({ pass: 2, i: 28 })")
    page.wait_for_selector("#modalRoot .modal", timeout=40000)
    title = page.locator("#modalRoot .modal h3").inner_text()
    rec = page.evaluate("((window.ConvStore.all()['weathertalk'] || {}).practice) || null")
    check("빠르게 1바퀴: 연습 완료로 저장", bool(rec) and rec.get("done") is True, rec)
    check("빠르게 1바퀴: 저장 차수는 2회", bool(rec) and rec.get("reps") == 2, rec)
    check("빠르게 1바퀴: 완료 안내도 '한 바퀴'", "한 바퀴" in title, title)
    shot(page, "43_fast_one_lap_modal.png")
    page.evaluate("window.App.closeModal()")
    page.wait_for_timeout(200)

    # ⑦ 게임 음성은 배속 선택과 무관하게 언제나 1.0×
    page.select_option("#rateSelect", "1.25")
    page.wait_for_timeout(120)
    reset_rates()
    page.evaluate("document.querySelector('#gameStart').click()")  # 강조 애니메이션 때문에 좌표 클릭 대신
    page.wait_for_timeout(1200)
    r = rates()
    check("게임 음성: 배속을 1.25× 로 바꿔도 언제나 1.0×",
          bool(r) and all(abs(x - 1) < 0.001 for x in r), r[:5])
    check("배속 규칙: 콘솔 에러 0건", len(page.errors) == 0, "; ".join(page.errors[:5]))
    ctx.close()


# ══════════════════════════════════════════════════════════════
# 3. 모바일

# ══════════════════════════════════════════════════════════════
def app_icon(browser):
    """앱 아이콘·manifest·파비콘 연결 (홈 화면에 추가했을 때 검은 모서리 없이 보라색으로 꾹 차는지)."""
    from PIL import Image
    ctx, page = new_page(browser, S2, viewport={"width": 1280, "height": 800})
    page.goto(BASE + "/index.html", wait_until="load")
    page.wait_for_selector(".topic-card")

    head = page.evaluate("""() => {
      function attr(sel, name) {
        var el = document.querySelector(sel);
        return el ? el.getAttribute(name) : null;
      }
      return {
        icon: attr('link[rel="icon"]', 'href'),
        apple: attr('link[rel="apple-touch-icon"]', 'href'),
        manifest: attr('link[rel="manifest"]', 'href'),
        theme: attr('meta[name="theme-color"]', 'content')
      };
    }""")
    check("앱 아이콘: 파비콘 링크", head["icon"] == "assets/favicon.png", head["icon"])
    check("앱 아이콘: 홈 화면(apple-touch) 아이콘 링크", head["apple"] == "assets/apple-touch-icon.png", head["apple"])
    check("앱 아이콘: manifest 링크·테마 색", head["manifest"] == "manifest.webmanifest" and head["theme"] == "#7C3AED",
          f"{head['manifest']} / {head['theme']}")

    files = ["assets/app-icon-512.png", "assets/app-icon-192.png",
             "assets/apple-touch-icon.png", "assets/favicon.png", "manifest.webmanifest"]
    status = {f: page.request.get(BASE + "/" + f).status for f in files}
    check("앱 아이콘: 파일 5개 모두 200", all(v == 200 for v in status.values()), status)

    man = json.loads(page.request.get(BASE + "/manifest.webmanifest").text())
    sizes = sorted(i["sizes"] for i in man.get("icons", []))
    check("manifest: 이름·짧은 이름·standalone",
          man.get("name") == "말하기 영어 67" and man.get("short_name") == "67 Talk"
          and man.get("start_url") == "./" and man.get("display") == "standalone",
          f"{man.get('name')} / {man.get('short_name')} / {man.get('start_url')} / {man.get('display')}")
    check("manifest: 테마·배경 색", man.get("theme_color") == "#7C3AED" and man.get("background_color") == "#F8FAFC",
          f"{man.get('theme_color')} / {man.get('background_color')}")
    check("manifest: 192·512 아이콘 등록", sizes == ["192x192", "512x512"], sizes)

    # 아이콘 그림 자체: 정사각형 꽉 참 · 모서리 검정 없음 · 말풍선(가운데) 살아 있음
    for name, px in [("app-icon-512.png", 512), ("app-icon-192.png", 192),
                     ("apple-touch-icon.png", 180), ("favicon.png", 64)]:
        im = Image.open(os.path.join(ROOT, "assets", name)).convert("RGB")
        w, h = im.size
        corners = [im.getpixel(p) for p in [(0, 0), (w - 1, 0), (0, h - 1), (w - 1, h - 1)]]
        darkest = min(sum(c) for c in corners)
        center = im.getpixel((w // 2, h // 2))
        ok = w == h == px and darkest > 200 and sum(center) > 600
        check(f"앱 아이콘 {px}px: 정사각형 · 모서리 검정 없음 · 말풍선 보임",
              ok, f"{w}x{h} · 모서리 최소합 {darkest} · 가운데 {center}")

    shot(page, "41_app_icon_home.png")
    check("앱 아이콘: 콘솔 에러 0건", len(page.errors) == 0, "; ".join(page.errors[:5]))
    ctx.close()


def badge_rule(browser):
    """1바퀴 연습 인정 · 연습+할 수 있는 게임 전부 완료 시에만 토픽 ✓ 배지."""
    ctx, page = new_page(browser, S2, viewport={"width": 1280, "height": 800})
    page.add_init_script(AUDIO_SPY)
    page.goto(BASE + "/index.html?fast=1", wait_until="load")
    page.wait_for_selector(".topic-card")

    def card(topic_id):
        return page.locator(f'.topic-card[data-topic="{topic_id}"]')

    def badge_n(topic_id):
        return card(topic_id).locator(".topic-done-badge").count()

    def card_text(topic_id):
        return card(topic_id).inner_text().replace("\n", " ")

    def mark(js):
        page.evaluate(js + "window.App.renderHome()")
        page.wait_for_timeout(200)

    # ① 1바퀴(30문장 × 2회)를 마치면 연습 완료로 바로 저장 · 2바퀴는 계속 재생
    page.evaluate("window.App.openTopic('family')")
    page.wait_for_selector("#screen-practice:not([hidden])")
    page.wait_for_timeout(250)
    page.evaluate("window.__CALLS.writes = []")
    check("1바퀴: 연습 전에는 기록 없음",
          page.evaluate("!(window.ConvStore.all()['family'] || {}).practice"), "기록 없음")
    # 마지막 두 문장만 남겨 1바퀴 끝을 짧게 본다(시작 위치는 Auto.from)
    page.click("#pList .sitem[data-i='28']")
    page.wait_for_timeout(150)
    check("1바퀴: 고른 문장부터 이어서 시작 준비", page.locator("#resumeBtn").is_visible(),
          page.locator("#resumeNote").inner_text())
    page.click("#resumeBtn")
    page.wait_for_function("() => window.App.auto.running === true", timeout=8000)
    page.wait_for_function("() => window.App.auto.pass === 2", timeout=40000)
    rec = page.evaluate("((window.ConvStore.all()['family'] || {}).practice) || null")
    check("1바퀴: 1바퀴가 끝나는 순간 연습 완료로 저장", bool(rec) and rec.get("done") is True, rec)
    check("1바퀴: 저장 차수는 2회(2바퀴 완주 전)", bool(rec) and rec.get("reps") == 2, rec)
    check("1바퀴: 완료를 인정해도 2바퀴는 그대로 이어서 재생",
          page.evaluate("window.App.auto.running === true && window.App.auto.pass === 2"),
          page.evaluate("window.App.auto.pass"))
    writes = page.evaluate("window.__CALLS.writes")
    prog = [w["row"] for w in writes
            if w["table"] == "conv_progress" and w["row"].get("topic_id") == "family"
            and w["row"].get("kind") == "practice"]
    check("1바퀴: 서버 progress 에도 연습 완료 저장",
          bool(prog) and (prog[-1].get("detail") or {}).get("reps") == 2,
          prog[-1] if prog else "없음")
    log1 = [w for w in writes
            if w["table"] == "conv_practice_log" and w["row"].get("topic_id") == "family"]
    check("1바퀴: 연습 로그는 아직 안 남김(연습 횟수 부풀리지 않게)", not log1, f"{len(log1)}건")

    # 2바퀴 중간(게임으로 넘어가기 전)에 멈춰도 연습 완료는 그대로
    page.click("#autoStop")
    page.wait_for_timeout(250)
    check("1바퀴: 2바퀴 중간에 멈춰도 연습 완료는 남음",
          page.evaluate("window.App.auto.running === false && !!((window.ConvStore.all()['family'] || {}).practice || {}).done"),
          page.evaluate("((window.ConvStore.all()['family'] || {}).practice || {}).done"))
    check("1바퀴: 완료를 인정하면 게임 버튼이 메인 모양",
          page.evaluate("document.querySelector('#gameStart').classList.contains('main')"),
          page.locator("#gameStart").inner_text())

    page.evaluate("window.App.goHome()")
    page.wait_for_timeout(250)
    check("✓ 배지: 연습만 하고 게임 전이면 없음", badge_n("family") == 0, card_text("family"))
    check("✓ 배지: 게임 0개라 진행 배지도 없음", "게임" not in card_text("family"), card_text("family"))

    # ② 게임 일부만 마쳤을 때 → ✓ 없음 · 게임 n/5 만
    mark("window.ConvStore.mark('family','quiz',{best:4,total:5});"
         "window.ConvStore.mark('family','read',{best:0.9});"
         "window.ConvStore.mark('family','reply',{best:3,total:8});")
    check("✓ 배지: 게임 5개 중 3개만 끝나면 없음", badge_n("family") == 0, card_text("family"))
    check("진행 배지: 일부만 끝난 토픽은 '게임 3/5'", "게임 3/5" in card_text("family"), card_text("family"))

    # ③ 연습 없이 게임만 전부 → ✓ 없음
    mark("window.ConvStore.mark('exam','quiz',{best:5,total:5});"
         "window.ConvStore.mark('exam','read',{best:1});"
         "window.ConvStore.mark('exam','reply',{best:1});"
         "window.ConvStore.mark('exam','order',{best:1});"
         "window.ConvStore.mark('exam','roleplay',{spoke:3});")
    check("✓ 배지: 게임을 다 해도 연습 기록이 없으면 없음",
          badge_n("exam") == 0 and "게임 5/5" in card_text("exam"), card_text("exam"))

    # ④ 연습 + 게임 5개 전부 → ✓ · 게임 5/5
    mark("window.ConvStore.mark('family','order',{best:1});"
         "window.ConvStore.mark('family','roleplay',{spoke:4});")
    check("✓ 배지: 연습+게임 5개를 모두 마치면 표시", badge_n("family") == 1, card_text("family"))
    check("진행 배지: 전부 끝낸 토픽은 '게임 5/5'", "게임 5/5" in card_text("family"), card_text("family"))
    badge_color = page.eval_on_selector('.topic-card[data-topic="family"] .topic-done-badge',
                                       "el => getComputedStyle(el).backgroundColor")
    check("✓ 배지: 초록색 원", badge_color == "rgb(22, 163, 74)", badge_color)

    # ⑤ 대화 짝이 없는 countries: 연습+quiz+read+order(3개)로 ✓ · 게임 3/3
    mark("window.ConvStore.mark('countries','practice',{done:true,reps:2});"
         "window.ConvStore.mark('countries','quiz',{best:4,total:5});"
         "window.ConvStore.mark('countries','read',{best:0.9});")
    check("✓ 배지: countries 는 3개 중 2개라 아직 없음", badge_n("countries") == 0, card_text("countries"))
    mark("window.ConvStore.mark('countries','order',{best:1});")
    check("✓ 배지: countries 연습+3개 게임(전부)이면 표시", badge_n("countries") == 1, card_text("countries"))
    check("진행 배지: 할 수 있는 게임이 3개인 토픽은 '게임 3/3'",
          "게임 3/3" in card_text("countries"), card_text("countries"))
    check("게임 수: reply·roleplay 기록이 없어도 countries 는 전체 완료",
          page.evaluate("!(window.ConvStore.all()['countries'].reply) && !(window.ConvStore.all()['countries'].roleplay)"),
          "없음")

    check("✓ 배지: 콘솔 에러 0건", len(page.errors) == 0, "; ".join(page.errors[:5]))
    ctx.close()


def mobile(browser):
    ctx, page = new_page(browser, S1, viewport={"width": 390, "height": 844}, is_mobile=True,
                         has_touch=True, device_scale_factor=2)

    page.goto(BASE + "/index.html?fast=1", wait_until="load")
    page.wait_for_selector(".topic-card")
    check(f"모바일: 토픽 {TOPIC_N}개", page.locator(".topic-card").count() == TOPIC_N, page.locator(".topic-card").count())
    cols = page.eval_on_selector("#topicGrid", "el => getComputedStyle(el).gridTemplateColumns.split(' ').length")
    check("모바일: 3열 그리드", cols == 3, f"{cols}열")
    # 아이콘 크기 · 왼쪽 위 번호 배지
    icon_w = page.eval_on_selector(".topic-icon", "el => el.getBoundingClientRect().width")
    check("모바일: 토픽 아이콘 확대(80px 이상)", icon_w >= 80, f"{icon_w:.0f}px")
    check("모바일: 아이콘마다 왼쪽 위 번호 배지", page.locator(".topic-num-badge").count() == TOPIC_N,
          page.locator(".topic-num-badge").count())
    check("모바일: 아이콘 아래 번호 글자 없음", page.locator(".topic-title b").count() == 0,
          page.locator(".topic-title b").count())
    num_text = page.locator('.topic-card[data-topic="hotel"] .topic-num-badge').inner_text()
    hotel_num = page.evaluate("window.CONV_DATA.topics.filter(t => t.id === 'hotel')[0].num")
    box_icon = page.locator('.topic-card[data-topic="hotel"] .topic-icon').bounding_box()
    box_badge = page.locator('.topic-card[data-topic="hotel"] .topic-num-badge').bounding_box()
    attached = bool(box_icon and box_badge) and \
        box_badge["x"] + box_badge["width"] / 2 < box_icon["x"] + box_icon["width"] / 2 and \
        box_badge["y"] + box_badge["height"] / 2 < box_icon["y"] + box_icon["height"] / 2 and \
        abs(box_badge["x"] - box_icon["x"]) < 16 and abs(box_badge["y"] - box_icon["y"]) < 16
    check("모바일: 번호 배지가 아이콘 왼쪽 위 모서리에 붙어 있음",
          str(num_text).strip() == str(hotel_num) and attached,
          f"{num_text} / icon {box_icon['x']:.0f},{box_icon['y']:.0f} · badge {box_badge['x']:.0f},{box_badge['y']:.0f}")
    shot(page, "14_home_mobile.png")

    page.click('.topic-card[data-topic="hotel"]')
    page.wait_for_selector("#screen-practice:not([hidden])")
    page.wait_for_timeout(300)
    check("모바일: 토픽 → 바로 구문 연습", page.locator("#screen-menu").count() == 0, "메뉴 없음")
    check("모바일: 시작하기·게임 시작 버튼이 보임",
          page.locator("#startBtn").is_visible() and page.locator("#gameStart").is_visible(),
          page.locator("#startBtn").inner_text().replace("\n", " "))
    photo = page.locator("#pPhotoBox").bounding_box()
    panel = page.locator(".panel").bounding_box()
    stacked = photo and panel and panel["y"] >= photo["y"] + photo["height"] - 10
    check("모바일: 사진 위 · 문장 아래 배치", bool(stacked), f"사진 y={photo['y']:.0f}, 목록 y={panel['y']:.0f}")
    check("모바일: 호텔 문장 30개", page.locator("#pList .sitem").count() == 30, page.locator("#pList .sitem").count())
    shot(page, "16_practice_mobile.png")

    page.click("#startBtn")
    page.wait_for_timeout(600)
    check("모바일: 자동재생 진행 바", page.locator("#autoBar").is_visible(), page.locator("#autoPhase").inner_text())
    shot(page, "17_auto_mobile.png")
    page.click("#pList .sitem[data-i='3']")
    page.wait_for_timeout(200)
    check("모바일: 문장 터치로 정지 + 이어서 버튼",
          page.evaluate("window.App.auto.running === false") and page.locator("#resumeBtn").is_visible(), "정지")
    page.click("#gameStart")
    page.evaluate("window.App.finishAuto()")
    page.wait_for_timeout(150)
    if page.locator("#modalRoot .modal").count():
        page.click("#modalRoot .m-btns .btn-primary")
    page.wait_for_selector("#screen-quiz:not([hidden])")
    page.wait_for_timeout(300)
    check("모바일: 게임1 카드 4장", page.locator("#quizGrid .qcard").count() == 4,
          page.locator("#quizGrid .qcard").count())
    check("모바일: 게임1은 사진 4장 미리보기부터", page.locator("#quizPreview").is_visible(), "미리보기")
    down = page.eval_on_selector_all("#quizGrid .qcard",
                                     "els => els.filter(function (e) { return e.classList.contains('face-down'); }).length")
    check("모바일: 미리보기 동안 카드 4장 뒤집힘", down == 4, f"{down}/4")
    shot(page, "18_quiz_mobile.png")

    page.wait_for_function(
        "() => { var c = document.querySelector('#quizGrid .qcard');"
        " return !!c && !c.disabled && !c.classList.contains('face-down'); }")
    page.wait_for_function("() => !document.querySelector('#quizPlay').disabled", timeout=8000)
    up = page.eval_on_selector_all("#quizGrid .qcard",
                                  "els => els.filter(function (e) { return !e.classList.contains('face-down'); }).length")
    check("모바일: 섞은 뒤 카드 4장 앞면", up == 4 and page.locator("#quizPlay").is_enabled(), f"{up}/4")
    page.locator("#quizGrid .qcard").first.click()
    page.wait_for_timeout(200)
    check("모바일: 게임1 피드백", page.locator("#quizGrid .qcard.correct, #quizGrid .qcard.wrong").count() >= 1,
          page.locator("#quizMsg").inner_text()[:60])

    # 게임4(앞·뒤 대화) 화면 모양 — 호텔은 엄선한 8쌍
    page.evaluate("window.App.openMode('reply')")
    page.wait_for_selector("#screen-reply:not([hidden])")
    page.wait_for_timeout(300)
    hotel_pairs = page.evaluate("(window.CONV_DATA.topics.filter(t => t.id === 'hotel')[0].qa_pairs || []).length")
    check("모바일: 게임4 문항 = min(8, 짝 수)",
          page.locator("#replyProgress").inner_text().strip() == f"1 / {min(8, hotel_pairs)}",
          f"{page.locator('#replyProgress').inner_text()} (짝 {hotel_pairs})")
    cols = page.eval_on_selector("#replyOptions", "el => getComputedStyle(el).gridTemplateColumns.split(' ').length")
    check("모바일: 게임4 보기 1열 배치", cols == 1, f"{cols}열")
    check("모바일: 게임4 보기 4개", page.locator("#replyOptions .rcard").count() == 4,
          page.locator("#replyOptions .rcard").count())
    shot(page, "19_reply_mobile.png")

    # 게임5(실전 롤플레이 대화) 화면 모양
    page.evaluate("window.App.openMode('roleplay')")
    page.wait_for_selector("#screen-roleplay:not([hidden])")
    page.wait_for_timeout(400)
    feed = page.locator("#rpFeed").bounding_box()
    mic = page.locator("#rpMic").bounding_box()
    check("모바일: 게임5 대화창과 내 차례 영역이 보임",
          page.locator("#rpFeed").is_visible() and page.locator("#rpTurn").is_visible()
          and page.locator("#rpFeed .chat-row.them").count() == 1,
          page.locator("#rpProgress").inner_text())
    check("모바일: 게임5 대화창·마이크 버튼이 화면 폭 안에",
          bool(feed and mic) and feed["width"] <= 390 and mic["width"] >= 240
          and feed["x"] >= 0 and feed["x"] + feed["width"] <= 391,
          f"feed {feed['width']:.0f}px · mic {mic['width']:.0f}px")
    shot(page, "29_roleplay_mobile.png")

    overflow = page.evaluate("() => document.documentElement.scrollWidth - document.documentElement.clientWidth")
    check("모바일: 가로 스크롤 없음", overflow <= 1, f"{overflow}px")
    check("모바일: 콘솔 에러 0건", len(page.errors) == 0, "; ".join(page.errors[:5]))
    ctx.close()


def mobile_login(browser):
    """휴대폰 화면의 로그인·관리자 모양"""
    ctx, page = new_page(browser, None, viewport={"width": 390, "height": 844}, is_mobile=True,
                         has_touch=True, device_scale_factor=2)
    page.goto(BASE + "/index.html", wait_until="load")
    page.wait_for_selector("#loginScreen:not([hidden])")
    overflow = page.evaluate("() => document.documentElement.scrollWidth - document.documentElement.clientWidth")
    check("모바일 로그인: 가로 넘침 없음", overflow <= 1, f"{overflow}px")
    shot(page, "23_login_mobile.png")
    page.fill("#loginId", "admin")
    page.fill("#loginPw", "pw1234")
    page.click("#loginBtn")
    page.wait_for_selector("#screen-admin:not([hidden])", timeout=8000)
    page.wait_for_selector("#adminRows .admin-row")
    shot(page, "24_admin_mobile.png")
    check("모바일 관리자: 학생 목록", page.locator("#adminRows .admin-row").count() == 2,
          page.locator("#adminRows .admin-row").count())
    check("모바일 관리자: 헤더 항목이 화면 안에 있음", not header_fits(page), header_fits(page))
    # 미리보기: '관리자 · 이름 · 미리보기 · 로그아웃'이 좁은 화면에 다 들어가는지
    page.click("#adminPreview")
    page.wait_for_selector("#screen-home:not([hidden])")
    page.wait_for_selector(".topic-card")
    bad = header_fits(page)
    check("모바일 미리보기: 헤더 네 항목이 잘리지 않음", not bad, bad)
    shot(page, "25_preview_mobile.png")
    check("모바일 관리자: 콘솔 에러 0건", len(page.errors) == 0, "; ".join(page.errors[:5]))
    ctx.close()


# ══════════════════════════════════════════════════════════════
# 4. 앞·뒤 대화 맞히기 — 엄선한 qa_pairs 만큼만 출제
# ══════════════════════════════════════════════════════════════
ASK_JS = """(shown) => {
  var t = window.CONV_DATA.topics.filter(function (x) { return x.id === 'family'; })[0];
  var byIdx = {};
  t.sentences.forEach(function (s) { byIdx[s.idx] = s; });
  var pairs = t.qa_pairs || [];
  for (var i = 0; i < pairs.length; i++) {
    var p = pairs[i];
    var anchor = byIdx[p.ask === 'before' ? p.answer : p.anchor];
    if (anchor && anchor.en === shown) return p.ask;
  }
  return null;
}"""


def reply_game(browser):
    """짝 3~8쌍만 문항으로 나오는지, 물음 방향이 짝 데이터(ask)와 맞는지."""
    ctx, page = new_page(browser, S2, viewport={"width": 1280, "height": 800})
    page.goto(BASE + "/index.html?fast=1", wait_until="load")
    page.wait_for_selector(".topic-card")

    def open_reply(topic_id):
        page.evaluate("(id) => window.App.openTopic(id)", topic_id)
        page.wait_for_selector("#screen-practice:not([hidden])")
        page.evaluate("() => window.App.openMode('reply')")
        page.wait_for_selector("#screen-reply:not([hidden])")
        page.wait_for_timeout(250)

    # family: 8쌍(모두 출제) — '앞' 질문 1개 포함
    open_reply("family")
    pairs = page.evaluate("(window.CONV_DATA.topics.filter(t => t.id === 'family')[0].qa_pairs || []).length")
    check("게임4: 엄선한 짝 3~8쌍", 3 <= pairs <= 8, f"{pairs}쌍")
    check("게임4: 문항 수 = min(8, 짝 수)",
          page.locator("#replyProgress").inner_text().strip() == f"1 / {min(8, pairs)}",
          f"{page.locator('#replyProgress').inner_text()} (짝 {pairs})")
    check("게임4: 기준 사진·문장", page.locator("#replyPhotoBox").is_visible()
          and len(page.locator("#replyEn").inner_text()) > 3, page.locator("#replyEn").inner_text()[:60])
    check("게임4: 4개 보기(사진+문장)", page.locator("#replyOptions .rcard").count() == 4
          and page.locator("#replyOptions .rcard .rcard-photo").count() == 4,
          page.locator("#replyOptions .rcard").count())
    page.click("#replyKoBtn")
    page.wait_for_timeout(150)
    ko_open = page.locator("#replyKo").is_visible() and len(page.locator("#replyKo").inner_text()) > 1
    page.click("#replyKoBtn")
    page.wait_for_timeout(150)
    check("게임4: 해석 보기 토글", ko_open and page.locator("#replyKo").is_hidden(), f"열림 {ko_open}")
    shot(page, "14_reply_desktop.png")

    n = min(8, pairs)
    tags = set()
    dir_ok = True
    feedback_ok = True
    for qi in range(n):
        if qi:
            page.wait_for_function(
                "(k) => document.querySelector('#replyProgress').textContent.trim().indexOf(String(k) + ' /') === 0",
                arg=qi + 1, timeout=25000)
            page.wait_for_timeout(150)
        tag = page.locator("#replyTag").inner_text()
        shown = page.locator("#replyEn").inner_text().strip()
        tags.add(tag)
        ask = page.evaluate(ASK_JS, shown)
        if (ask == "before") != (tag == "이 앞의 문장은?"):
            dir_ok = False
        page.locator("#replyOptions .rcard").first.click()
        page.wait_for_timeout(140)
        if page.locator("#replyOptions .rcard.correct, #replyOptions .rcard.wrong").count() == 0:
            feedback_ok = False
        if qi < n - 1:
            page.wait_for_function(
                "(k) => document.querySelector('#replyProgress').textContent.trim().indexOf(String(k) + ' /') === 0",
                arg=qi + 2, timeout=25000)
            page.wait_for_timeout(120)
    check("게임4: 물음 방향이 짝 데이터와 일치('다음' 위주 · 확실한 짝만 '앞')", dir_ok, sorted(tags))
    check("게임4: '앞'과 '다음' 질문 모두 확인", tags == {"이 다음에 나올 문장은?", "이 앞의 문장은?"}, sorted(tags))
    check("게임4: 고르면 정답/오답 피드백", feedback_ok, "correct/wrong 표시")
    page.wait_for_selector("#modalRoot .modal", timeout=15000)
    check("게임4: 결과 요약", "앞·뒤 대화 맞히기 결과" in page.locator("#modalRoot .modal h3").inner_text(),
          page.locator("#modalRoot .modal h3").inner_text())
    check("게임4: 완료 상태 저장(reply)", page.evaluate("!!(window.ConvStore.all()['family'] || {}).reply"), "reply 저장")
    nxt = page.locator("#modalRoot .m-btns .btn-primary").inner_text()
    check("게임4: 다음 게임은 '문장 어순 맞추기'", "문장 어순 맞추기" in nxt, nxt)
    writes = page.evaluate("window.__CALLS.writes")
    reply_rows = [w["row"] for w in writes
                  if w["table"] == "conv_progress" and w["row"].get("kind") == "match"
                  and w["row"].get("detail", {}).get("game") == "reply"]
    check("서버 저장: reply 는 기존 match 자리 + detail.game(스키마 변경 없음)", bool(reply_rows),
          reply_rows[0] if reply_rows else "없음")
    page.click("#modalRoot .m-btns .btn-primary")
    page.wait_for_selector("#screen-order:not([hidden])")

    # exam: 5쌍 → 5문항
    open_reply("exam")
    check("게임4: 5쌍 토픽은 5문항", page.locator("#replyProgress").inner_text().strip() == "1 / 5",
          page.locator("#replyProgress").inner_text())

    # countries: 대화가 없는 토픽 → 건너뛰고 어순 맞추기로
    open_reply("countries")
    page.wait_for_selector("#modalRoot .modal")
    check("게임4: 짝이 없는 countries 는 건너뛸 안내",
          "앞·뒤 대화가 없어요" in page.locator("#modalRoot .modal h3").inner_text(),
          page.locator("#modalRoot .modal h3").inner_text())

    check("게임4: 콘솔 에러 0건", len(page.errors) == 0, "; ".join(page.errors[:5]))
    ctx.close()


# ══════════════════════════════════════════════════════════════
# 5. 실전 롤플레이 대화 — 대화창·음성·패스·완료·저장 경로
# ══════════════════════════════════════════════════════════════
def roleplay_game(browser):
    ctx, page = new_page(browser, S2, viewport={"width": 1280, "height": 900})
    page.add_init_script(AUDIO_SPY)
    page.add_init_script(FAKE_SR)
    page.goto(BASE + "/index.html?fast=1", wait_until="load")
    page.wait_for_selector(".topic-card")

    page.evaluate("window.App.openTopic('hotel')")
    page.wait_for_selector("#screen-practice:not([hidden])")
    pairs = page.evaluate("(window.CONV_DATA.topics.filter(t => t.id === 'hotel')[0].qa_pairs || []).length")
    n = min(6, pairs)
    page.evaluate("window.App.openMode('roleplay')")
    page.wait_for_selector("#screen-roleplay:not([hidden])")
    page.wait_for_timeout(600)

    check("게임5: 차례 수 = min(6, 짝 수)", page.locator("#rpProgress").inner_text().strip() == f"1 / {n}",
          f"{page.locator('#rpProgress').inner_text()} (짝 {pairs})")
    check("게임5: 상대 말풍선이 먼저 올라옴(내 말풍선은 아직)",
          page.locator("#rpFeed .chat-row.them").count() == 1
          and page.locator("#rpFeed .chat-row.me").count() == 0,
          f"상대 {page.locator('#rpFeed .chat-row.them').count()} · 나 {page.locator('#rpFeed .chat-row.me').count()}")
    check("게임5: 상대 말풍선에 작은 사진 썸네일",
          page.locator("#rpFeed .chat-row.them .chat-thumb img, #rpFeed .chat-row.them .chat-thumb i").count() >= 1,
          page.locator("#rpFeed .chat-row.them .chat-thumb").count())
    check("게임5: 상대 말풍선에 다시 듣기·해석 보기 버튼",
          page.locator("#rpFeed .chat-row.them [data-chat='play']").count() == 1
          and page.locator("#rpFeed .chat-row.them [data-chat='ko']").count() == 1, "2개")
    partner_idx = page.eval_on_selector("#rpFeed .chat-row.them", "el => Number(el.getAttribute('data-s'))")
    played = page.evaluate("window.__AUDIO")
    partner_url = f"assets/audio/hotel/{partner_idx:02d}.mp3"
    check("게임5: 상대 문장 원어민 음성 자동 재생", any(partner_url in str(x) for x in played),
          f"{partner_url} / {str(played[-2:])[:120]}")
    shot(page, "26_roleplay_desktop.png")

    # 상대 말풍선: 해석 토글 · 다시 듣기
    page.click("#rpFeed .chat-row.them [data-chat='ko']")
    page.wait_for_timeout(120)
    ko_open = page.locator("#rpFeed .chat-row.them .chat-ko").is_visible()         and len(page.locator("#rpFeed .chat-row.them .chat-ko").inner_text()) > 1
    page.click("#rpFeed .chat-row.them [data-chat='ko']")
    page.wait_for_timeout(120)
    check("게임5: 상대 말풍선 해석 보기 토글", ko_open and page.locator("#rpFeed .chat-row.them .chat-ko").is_hidden(),
          f"열림 {ko_open}")
    page.evaluate("window.__AUDIO = []")
    page.click("#rpFeed .chat-row.them [data-chat='play']")
    page.wait_for_timeout(250)
    played = page.evaluate("window.__AUDIO")
    check("게임5: 다시 듣기로 같은 문장 재생", any(partner_url in str(x) for x in played), str(played)[:120])

    # 내 차례 영역
    mine = page.locator("#rpMine").inner_text().strip()
    in_topic = page.evaluate(
        "(en) => window.CONV_DATA.topics.filter(t => t.id === 'hotel')[0].sentences.some(s => s.en === en)", mine)
    check("게임5: 내 차례에 대답 문장 표시", len(mine) > 3 and in_topic, mine[:60])
    check("게임5: 내 문장은 기본으로 보임", page.locator("#rpMine.hidden-text").count() == 0, "보임")
    page.click("#rpKoBtn")
    page.wait_for_timeout(120)
    mine_ko = page.locator("#rpKo").is_visible() and len(page.locator("#rpKo").inner_text()) > 1
    page.click("#rpKoBtn")
    page.wait_for_timeout(120)
    check("게임5: 내 문장 해석 보기 토글", mine_ko and page.locator("#rpKo").is_hidden(), f"열림 {mine_ko}")
    page.click("#rpHide")
    page.wait_for_timeout(120)
    hidden_ok = page.locator("#rpMine.hidden-text").count() == 1 and "문장 보기" in page.locator("#rpHide").inner_text()
    page.click("#rpHide")
    page.wait_for_timeout(120)
    check("게임5: 문장 가리기/보이기", hidden_ok and page.locator("#rpMine.hidden-text").count() == 0, "가림→보임")

    mine_url = page.evaluate(
        "(en) => { var t = window.CONV_DATA.topics.filter(x => x.id === 'hotel')[0];"
        " var s = t.sentences.filter(x => x.en === en)[0];"
        " return 'assets/audio/hotel/' + String(s.idx).padStart(2, '0') + '.mp3'; }", mine)
    page.evaluate("window.__AUDIO = []")
    page.click("#rpListen")
    page.wait_for_timeout(250)
    played = page.evaluate("window.__AUDIO")
    check("게임5: 힌트 듣기(내 대답 음성)", any(mine_url in str(x) for x in played), str(played)[:120])

    # 말해서 대답하기 — 75% 넘게 알아들으면 내 말풍선이 올라간다
    page.evaluate("(txt) => { window.__SR_SCRIPT = [txt]; }", mine)
    page.click("#rpMic")
    page.wait_for_function("() => document.querySelectorAll('#rpFeed .chat-row.me').length === 1", timeout=8000)
    page.wait_for_timeout(150)
    hint = page.locator("#rpHint").inner_text()
    ok_words = page.locator("#rpMine .w.ok").count()
    total_words = page.locator("#rpMine .w").count()
    check("게임5: 말해서 대답 통과 → 'Yes!' 안내", "Yes!" in hint, hint)
    check("게임5: 내 말풍선(오른쪽)이 대화창에 올라감",
          page.locator("#rpFeed .chat-row.me .chat-en").first.inner_text().strip() == mine, mine[:50])
    check("게임5: 알아들은 단어가 초록색", ok_words == total_words and total_words >= 3, f"{ok_words}/{total_words}")
    check("게임5: 들은 대사를 보여 줌", mine.lower() in page.locator("#rpHeard").inner_text().lower(),
          page.locator("#rpHeard").inner_text()[:60])
    page.wait_for_function(
        "() => document.querySelector('#rpProgress').textContent.trim().indexOf('2 /') === 0", timeout=8000)
    check("게임5: 통과하면 다음 차례로", page.locator("#rpProgress").inner_text().strip() == f"2 / {n}",
          page.locator("#rpProgress").inner_text())
    check("게임5: 다음 차례 상대 말풍선 추가", page.locator("#rpFeed .chat-row.them").count() == 2,
          page.locator("#rpFeed .chat-row.them").count())

    # 못 알아들으면 통과하지 않고 단어별 빨강
    before_me = page.locator("#rpFeed .chat-row.me").count()
    page.evaluate("() => { window.__SR_SCRIPT = ['banana banana']; }")
    page.click("#rpMic")
    page.wait_for_timeout(500)
    check("게임5: 75% 미만이면 통과하지 않고 안내",
          "%" in page.locator("#rpHint").inner_text()
          and page.locator("#rpFeed .chat-row.me").count() == before_me,
          page.locator("#rpHint").inner_text())
    check("게임5: 못 알아들은 단어는 빨강", page.locator("#rpMine .w.miss").count() >= 1,
          page.locator("#rpMine .w.miss").count())

    # 패스하기 — 내 말풍선이 올라가고 다음 차례로
    page.click("#rpPass")
    page.wait_for_function(
        "() => document.querySelector('#rpProgress').textContent.trim().indexOf('3 /') === 0", timeout=8000)
    check("게임5: 패스해도 내 말풍선이 올라가고 다음 차례로",
          page.locator("#rpFeed .chat-row.me").count() == before_me + 1
          and page.locator("#rpProgress").inner_text().strip() == f"3 / {n}",
          f"나 {page.locator('#rpFeed .chat-row.me').count()} · {page.locator('#rpProgress').inner_text()}")

    # 남은 차례(3번째부터)는 패스로 끝까지
    for k in range(3, n + 1):
        page.wait_for_function(
            "(k) => document.querySelector('#rpProgress').textContent.trim().indexOf(String(k) + ' /') === 0",
            arg=k, timeout=8000)
        page.click("#rpPass")
        page.wait_for_timeout(120)
    page.wait_for_selector("#modalRoot .modal", timeout=15000)
    check("게임5: 모든 차례를 마치면 '이번 토픽 5개 게임 모두 완료!'",
          "이번 토픽 5개 게임 모두 완료" in page.locator("#modalRoot .modal h3").inner_text(),
          page.locator("#modalRoot .modal h3").inner_text())
    check("게임5: 완료 모달 첫 버튼이 '홈으로'",
          "홈으로" in page.locator("#modalRoot .m-btns .btn-primary").inner_text(),
          page.locator("#modalRoot .m-btns .btn-primary").inner_text())
    check("게임5: 끝나면 대화창이 완성된 채로 남음",
          page.locator("#rpFeed .chat-row").count() == n * 2 and page.locator("#rpTurn").is_hidden(),
          f"{page.locator('#rpFeed .chat-row').count()}줄 / {n * 2}")
    shot(page, "27_roleplay_done.png")

    rp = page.evaluate("(window.ConvStore.all()['hotel'] || {}).roleplay || null")
    check("게임5: 기록 저장(roleplay·턴 수·말한 횟수)",
          bool(rp) and rp.get("turns") == n and rp.get("spoke") == 1, rp)
    writes = page.evaluate("window.__CALLS.writes")
    rows = [w["row"] for w in writes if w["table"] == "conv_progress"
            and w["row"].get("topic_id") == "hotel" and w["row"].get("kind") == "find"]
    check("게임5: 서버 저장은 예전 find 자리 + detail.game='roleplay'(스키마 변경 없음)",
          bool(rows) and rows[-1]["detail"].get("game") == "roleplay"
          and rows[-1]["detail"].get("turns") == n,
          rows[-1] if rows else "없음")

    page.click("#modalRoot .m-btns .btn-primary")   # 홈으로
    page.wait_for_selector("#screen-home:not([hidden])")
    page.wait_for_timeout(200)
    card = page.locator('.topic-card[data-topic="hotel"]')
    # 이 계정은 서버에서 호텔 '읽기' 기록도 받아 와서 롤플레이까지 2/5
    check("게임5: 홈으로 돌아오고 롤플레이 기록이 카드 진행에 반영",
          "게임 2/5" in card.inner_text(), card.inner_text().replace("\n", " "))
    check("게임5: 연습·다른 게임이 남아 있어 ✓ 배지는 아직 없음",
          card.locator(".topic-done-badge").count() == 0, card.locator(".topic-done-badge").count())
    shot(page, "28_home_after_roleplay.png")

    # 말한 문장의 단어 표시가 모든 문장에서 100% (하이픈 단어 포함)
    bad_words = page.evaluate(
        "() => { var bad = [];"
        " window.CONV_DATA.topics.forEach(function (t) {"
        "  t.sentences.forEach(function (s) {"
        "   if (window.App.wordMatch(s.en, s.en).score < 1) bad.push(t.id + ' ' + s.idx);"
        "  });"
        " }); return bad; }")
    check("단어 표시: 모든 문장이 스스로와 100% 일치(Wi-Fi·check-out 같은 단어 포함)",
          bad_words == [], str(bad_words[:5]))

    # 예전 게임 기록(목소리 find · match)은 진행 기록으로만 읽고, ✓ 배지 조건에는 넣지 않는다
    page.evaluate("window.ConvStore.mark('family','find',{best:1});"
                  "window.ConvStore.mark('greetings','match',{best:1});"
                  "window.App.renderHome()")
    page.wait_for_timeout(200)
    legacy = page.evaluate(
        "() => { var out = {};"
        " ['family','greetings'].forEach(function (id) {"
        "  var c = document.querySelector('.topic-card[data-topic=\"' + id + '\"]');"
        "  out[id] = !!c && c.querySelectorAll('.topic-done-badge').length === 1;"
        " }); return out; }")
    check("기록 호환: 예전 find·match 기록만으로는 ✓ 배지 없음(연습+게임 전체 필요)",
          not legacy.get("family") and not legacy.get("greetings"), legacy)
    check("기록 호환: 예전 기록만 있어도 '게임 n/5'에 세지 않음",
          "게임" not in page.locator('.topic-card[data-topic="family"]').inner_text(),
          page.locator('.topic-card[data-topic="family"]').inner_text().replace("\n", " "))

    # 모두 패스한 경우: 점수 없이 완료만 남긴다(관리자에 0%로 보이지 않게)
    page.evaluate("window.App.openTopic('family')")
    page.wait_for_selector("#screen-practice:not([hidden])")
    page.evaluate("window.App.openMode('roleplay')")
    page.wait_for_selector("#screen-roleplay:not([hidden])")
    page.wait_for_timeout(250)
    n2 = int(page.locator("#rpProgress").inner_text().split("/")[1].strip())
    for k in range(1, n2 + 1):
        page.wait_for_function(
            "(k) => document.querySelector('#rpProgress').textContent.trim().indexOf(String(k) + ' /') === 0",
            arg=k, timeout=8000)
        page.click("#rpPass")
        page.wait_for_timeout(120)
    page.wait_for_selector("#modalRoot .modal", timeout=15000)
    fam_rec = page.evaluate("(window.ConvStore.all()['family'] || {}).roleplay || null")
    check("게임5: 모두 패스하면 점수 없이 완료만 기록",
          bool(fam_rec) and "best" not in fam_rec and fam_rec.get("spoke") == 0, fam_rec)

    check("게임5: 콘솔 에러 0건", len(page.errors) == 0, "; ".join(page.errors[:5]))
    ctx.close()


SCENARIOS = [
    ("auth", auth_flow),
    ("desktop", desktop),
    ("reply", reply_game),
    ("roleplay", roleplay_game),
    ("icon", app_icon),
    ("badge", badge_rule),
    ("twolaps", two_laps),
    ("speed", speed_rules),
    ("mobile", mobile),
    ("mobile_login", mobile_login),
]


def main():
    subprocess.run([sys.executable, os.path.join(ROOT, "tools", "build_manifest.py")], check=False)
    want = [a for a in sys.argv[1:] if not a.startswith("-")]
    todo = [(n, f) for n, f in SCENARIOS if not want or n in want]
    server = start_server()
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch()
            try:
                for _n, fn in todo:
                    fn(browser)
            finally:
                browser.close()
    finally:
        server.terminate()
        try:
            server.wait(timeout=5)
        except Exception:
            server.kill()

    ok = sum(1 for r in RESULTS if r["ok"])
    print(f"\n결과: {ok}/{len(RESULTS)} 통과")
    pending = sorted(set(PENDING_IMAGES))
    if pending:
        print(f"이미지 404 {len(pending)}건: " + ", ".join(x.split('/')[-1] for x in pending[:6]))
    with open(os.path.join(SHOTS, "report.json"), "w", encoding="utf-8") as f:
        json.dump({"results": RESULTS, "passed": ok, "total": len(RESULTS), "pending_images": pending}, f,
                  ensure_ascii=False, indent=1)
    return 0 if ok == len(RESULTS) else 1


if __name__ == "__main__":
    sys.exit(main())
