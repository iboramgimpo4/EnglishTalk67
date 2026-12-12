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
    check("학생: 내 기록만 불러와 완료 배지",
          page.locator(".topic-done-badge").count() >= 1 and
          page.evaluate("Object.keys(window.ConvStore.all()).length") == 1,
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
# 2. 학생 학습 화면 (데스크톱)
# ══════════════════════════════════════════════════════════════
def desktop(browser):
    ctx, page = new_page(browser, S1, viewport={"width": 1280, "height": 800})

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
    shot(page, "01_home_desktop.png")

    # 2. 토픽 메뉴
    page.click('.topic-card[data-topic="countries"]')
    page.wait_for_selector("#screen-menu:not([hidden])")
    check("메뉴: 6가지 학습 카드", page.locator(".menu-card").count() == 6, page.locator(".menu-card").count())
    check("메뉴: 토픽 제목", "주요 30개국" in page.locator("#topicHead").inner_text(), page.locator("#topicHead h2").inner_text())
    shot(page, "02_menu_desktop.png")

    # 3. 구문 연습
    page.click('.menu-card[data-mode="practice"]')
    page.wait_for_selector("#screen-practice:not([hidden])")
    page.wait_for_timeout(300)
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
    page.click("#pList .sitem[data-i='2']")
    page.wait_for_timeout(250)
    check("구문연습: 3번 문장 선택", page.locator("#pIdx").inner_text() == "3", page.locator("#pIdx").inner_text())
    page.click("#pList .sitem[data-i='0']")
    page.wait_for_timeout(200)
    shot(page, "03_practice_desktop.png")

    # 자동 진행
    page.click("#autoStart")
    page.wait_for_timeout(2600)
    bar_visible = page.locator("#autoBar").is_visible()
    phase = page.locator("#autoPhase").inner_text()
    detail = page.locator("#autoDetail").inner_text()
    check("구문연습: 자동 진행 바", bar_visible and phase in ("LISTEN", "SPEAK"), f"{phase} / {detail}")
    shot(page, "04_auto_desktop.png")
    page.click("#autoPause")
    page.wait_for_timeout(200)
    paused = page.locator("#autoPhase").inner_text() == "PAUSE"
    check("구문연습: 일시정지", paused, page.locator("#autoPhase").inner_text())
    page.click("#autoPause")
    page.wait_for_timeout(200)

    page.click("#autoSkip")
    page.wait_for_selector("#modalRoot .modal")
    title = page.locator("#modalRoot .modal h3").inner_text()
    check("구문연습: 완료 팝업", "문장 따라 말하기 끝" in title and "게임" in title, title)
    shot(page, "05_practice_done_modal.png")
    page.click("#modalRoot .m-btns .btn-primary")
    page.wait_for_selector("#screen-match:not([hidden])")
    page.wait_for_timeout(500)
    shot(page, "06_match_preview.png")

    # 4. 사진 섞기 매칭 게임
    check("매칭: 4장 카드", page.locator("#matchGrid .mcard").count() == 4, page.locator("#matchGrid .mcard").count())
    check("매칭: 4장 × 3세트", page.locator("#matchDots i").count() == 3 and "세트 1 / 3" in page.locator("#matchProgress").inner_text(),
          f"{page.locator('#matchDots i').count()}세트 · {page.locator('#matchProgress').inner_text()}")
    page.wait_for_selector("#matchGrid.phase-ask", timeout=20000)
    flipped_now = page.locator("#matchGrid .mcard.flipped").count()
    check("매칭: 섞은 뒤 앞면 공개", flipped_now == 0, f"뒤집힌 카드 {flipped_now}")
    shot(page, "07_match_desktop.png")
    saw_oops = False
    first = page.locator('#matchGrid .mcard[data-pos="3"]')
    if first.count():
        first.click()
        page.wait_for_timeout(180)
        if "Oops" in page.locator("#matchMsg").inner_text():
            saw_oops = True
    for _ in range(30):
        solved = page.locator("#matchGrid .mcard.solved").count()
        if solved >= 4:
            break
        cards_el = page.locator("#matchGrid .mcard:not(.solved)")
        if cards_el.count() == 0:
            break
        cards_el.nth(0).click()
        page.wait_for_timeout(180)
        if "Oops" in page.locator("#matchMsg").inner_text():
            saw_oops = True
    solved = page.locator("#matchGrid .mcard.solved").count()
    check("매칭: 한 세트 4장 모두 맞히기", solved == 4, f"{solved}/4")
    check("매칭: 오답 시 Oops 피드백", saw_oops, "오답 메시지 확인" if saw_oops else "오답 없이 통과")
    if page.locator("#matchNext").is_visible():
        check("매칭: 다음 세트 버튼", True, "표시됨")
        shot(page, "08_match_solved.png")
    else:
        check("매칭: 다음 세트 버튼", False, "보이지 않음")

    # 5. 내 목소리로 사진 찾기 (패스하기)
    page.click("#screen-match [data-act='menu']")
    page.wait_for_selector("#screen-menu:not([hidden])")
    page.click('.menu-card[data-mode="find"]')
    page.wait_for_selector("#screen-find:not([hidden])")
    page.wait_for_timeout(300)
    check("목소리찾기: 사진 4장", page.locator("#findGrid .find-card").count() == 4, page.locator("#findGrid .find-card").count())
    check("목소리찾기: 4장 × 2세트", "세트 1 / 2" in page.locator("#findProgress").inner_text(), page.locator("#findProgress").inner_text())
    check("목소리찾기: 패스하기 버튼", page.locator("#findPass").is_visible(), page.locator("#findPass").inner_text())
    check("목소리찾기: 마이크 버튼", page.locator("#findMic").is_visible(), "있음")
    shot(page, "09_find_desktop.png")
    page.click("#findPass")
    page.wait_for_timeout(2400)
    check("목소리찾기: 패스 후 다음 세트", "세트 2" in page.locator("#findProgress").inner_text() or
          page.locator("#modalRoot .modal").count() > 0, page.locator("#findProgress").inner_text())

    # 6. 스스로 읽어보기 (패스하기)
    if page.locator("#modalRoot .modal").count():
        page.click("#modalRoot .m-btns .btn-ghost")
    page.click("#screen-find [data-act='menu']")
    page.wait_for_selector("#screen-menu:not([hidden])")
    page.click('.menu-card[data-mode="read"]')
    page.wait_for_selector("#screen-read:not([hidden])")
    page.wait_for_timeout(300)
    check("읽기: 패스하기 버튼", page.locator("#readPass").is_visible(), page.locator("#readPass").inner_text())
    check("읽기: 랜덤 8문장", page.locator("#readProgress").inner_text().strip() == "1 / 8", page.locator("#readProgress").inner_text())
    check("읽기: 문장 가리기 토글", page.locator("#readHide").is_visible(), page.locator("#readHide").inner_text())
    page.click("#readHide")
    page.wait_for_timeout(200)
    blurred = page.locator("#readEn.hidden-text").count() == 1
    check("읽기: 문장 가리기 동작", blurred, "흐리게 처리됨" if blurred else "동작 안 함")
    page.click("#readHide")
    shot(page, "10_read_desktop.png")
    page.click("#readPass")
    page.wait_for_timeout(400)
    check("읽기: 패스 후 다음 문장", page.locator("#readProgress").inner_text().startswith("2"), page.locator("#readProgress").inner_text())

    # 7. 문장 어순 맞추기
    page.click("#screen-read [data-act='menu']")
    page.wait_for_selector("#screen-menu:not([hidden])")
    page.click('.menu-card[data-mode="order"]')
    page.wait_for_selector("#screen-order:not([hidden])")
    page.wait_for_timeout(300)
    chips = page.locator("#orderChips .ochip").count()
    check("어순: 단어 카드", chips >= 4, f"{chips}개")
    check("어순: 랜덤 8문장", page.locator("#orderProgress").inner_text().strip() == "1 / 8", page.locator("#orderProgress").inner_text())
    page.locator("#orderChips .ochip").nth(0).click()
    page.wait_for_timeout(200)
    placed = page.locator("#orderAnswer .ochip").count()
    check("어순: 카드 탭 → 답 칸 이동", placed == 1, f"{placed}개")
    shot(page, "11_order_desktop.png")
    page.click("#orderReset")
    page.wait_for_timeout(150)

    # 8. 실전 랜덤 퀴즈
    page.click("#screen-order [data-act='menu']")
    page.wait_for_selector("#screen-menu:not([hidden])")
    page.click('.menu-card[data-mode="quiz"]')
    page.wait_for_selector("#screen-quiz:not([hidden])")
    page.wait_for_timeout(400)
    check("퀴즈: 보기 4장", page.locator("#quizGrid .qcard").count() == 4, page.locator("#quizGrid .qcard").count())
    check("퀴즈: 10문제 표시", page.locator("#quizProgress").inner_text().strip() == "1 / 10", page.locator("#quizProgress").inner_text())
    shot(page, "12_quiz_desktop.png")
    for i in range(10):
        page.locator("#quizGrid .qcard").nth(0).click()
        page.wait_for_timeout(200)
        if i == 0:
            check("퀴즈: 정답/오답 표시", page.locator("#quizGrid .qcard.correct").count() >= 1,
                  page.locator("#quizMsg").inner_text())
        page.click("#quizNext")
        page.wait_for_timeout(320)
    page.wait_for_selector("#modalRoot .modal h3")
    result = page.locator("#modalRoot .modal h3").inner_text()
    score = page.locator("#modalRoot .m-score").inner_text()
    check("퀴즈: 결과 요약", "결과" in result and "/" in score, f"{result} · {score}")
    shot(page, "13_quiz_result.png")
    page.click("#modalRoot .m-btns .btn-ghost")

    # 저장이 실제 내 계정으로 갔는지
    check("퀴즈 저장: 내 user_id 로 전송",
          any(x["table"] == "conv_quiz_results" and x["row"].get("user_id") == S1["id"]
              for x in page.evaluate("window.__CALLS.writes")), "user_id 확인")

    check("콘솔 에러 0건", len(page.errors) == 0, "; ".join(page.errors[:5]))
    ctx.close()


# ══════════════════════════════════════════════════════════════
# 3. 모바일
# ══════════════════════════════════════════════════════════════
def mobile(browser):
    ctx, page = new_page(browser, S1, viewport={"width": 390, "height": 844}, is_mobile=True,
                         has_touch=True, device_scale_factor=2)

    page.goto(BASE + "/index.html?fast=1", wait_until="load")
    page.wait_for_selector(".topic-card")
    check(f"모바일: 토픽 {TOPIC_N}개", page.locator(".topic-card").count() == TOPIC_N, page.locator(".topic-card").count())
    cols = page.eval_on_selector("#topicGrid", "el => getComputedStyle(el).gridTemplateColumns.split(' ').length")
    check("모바일: 3열 그리드", cols == 3, f"{cols}열")
    shot(page, "14_home_mobile.png")

    page.click('.topic-card[data-topic="hotel"]')
    page.wait_for_selector("#screen-menu:not([hidden])")
    shot(page, "15_menu_mobile.png")
    page.click('.menu-card[data-mode="practice"]')
    page.wait_for_selector("#screen-practice:not([hidden])")
    page.wait_for_timeout(300)
    photo = page.locator("#pPhotoBox").bounding_box()
    panel = page.locator(".panel").bounding_box()
    stacked = photo and panel and panel["y"] >= photo["y"] + photo["height"] - 10
    check("모바일: 사진 위 · 문장 아래 배치", bool(stacked), f"사진 y={photo['y']:.0f}, 목록 y={panel['y']:.0f}")
    check("모바일: 호텔 문장 30개", page.locator("#pList .sitem").count() == 30, page.locator("#pList .sitem").count())
    shot(page, "16_practice_mobile.png")

    page.click("#autoStart")
    page.wait_for_timeout(1800)
    check("모바일: 자동 진행 바 보임", page.locator("#autoBar").is_visible(), page.locator("#autoPhase").inner_text())
    shot(page, "17_auto_mobile.png")
    page.click("#autoStop")

    page.click("#screen-practice [data-act='menu']")
    page.wait_for_selector("#screen-menu:not([hidden])")
    page.click('.menu-card[data-mode="match"]')
    page.wait_for_selector("#screen-match:not([hidden])")
    page.wait_for_timeout(400)
    check("모바일: 매칭 4장", page.locator("#matchGrid .mcard").count() == 4, page.locator("#matchGrid .mcard").count())
    shot(page, "18_match_mobile.png")

    page.click("#screen-match [data-act='menu']")
    page.wait_for_selector("#screen-menu:not([hidden])")
    page.click('.menu-card[data-mode="find"]')
    page.wait_for_selector("#screen-find:not([hidden])")
    page.wait_for_timeout(300)
    check("모바일: 패스하기 버튼 보임", page.locator("#findPass").is_visible(), page.locator("#findPass").inner_text())
    shot(page, "19_find_mobile.png")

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
    check("모바일 관리자: 콘솔 에러 0건", len(page.errors) == 0, "; ".join(page.errors[:5]))
    ctx.close()


def main():
    subprocess.run([sys.executable, os.path.join(ROOT, "tools", "build_manifest.py")], check=False)
    server = start_server()
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch()
            try:
                auth_flow(browser)
                desktop(browser)
                mobile(browser)
                mobile_login(browser)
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
