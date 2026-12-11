#!/usr/bin/env python3
"""영어회화 웹앱 자체 점검 (Playwright).

로컬 서버를 띄우고 데스크톱(1280x800)·모바일(390x844)에서
메인 90토픽, 6개 메뉴, 구문 연습, 사진 섞기 게임, 패스하기 버튼,
나라 이름 파란색 강조, 콘솔 에러 0건을 확인하고 스크린샷을 남긴다.

사용:  python3 tools/test_app.py
"""
import json
import os
import subprocess
import sys
import time
import traceback

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SYSROOT = "/workspace/work/sysroot"
os.environ["LD_LIBRARY_PATH"] = SYSROOT + "/usr/lib/x86_64-linux-gnu:" + SYSROOT + "/lib/x86_64-linux-gnu"

from playwright.sync_api import sync_playwright  # noqa: E402

PORT = 8791
BASE = f"http://127.0.0.1:{PORT}"
SHOTS = os.path.join(ROOT, "screenshots")
RESULTS = []
PENDING_IMAGES = []


def check(name, ok, detail=""):
    RESULTS.append({"name": name, "ok": bool(ok), "detail": str(detail)[:400]})
    print(("PASS  " if ok else "FAIL  ") + name + ("  · " + str(detail)[:160] if detail else ""))


def shot(page, name):
    os.makedirs(SHOTS, exist_ok=True)
    page.wait_for_timeout(260)  # 화면 전환 애니메이션이 끝난 뒤 찍는다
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


def desktop(browser):
    ctx = browser.new_context(viewport={"width": 1280, "height": 800}, locale="ko-KR",
                              reduced_motion="reduce")
    page = ctx.new_page()
    errors = []
    page.on("pageerror", lambda e: errors.append("pageerror: " + str(e)))
    page.on("console", lambda m: errors.append("console: " + m.text) if m.type == "error" else None)
    page.on("response", lambda r: PENDING_IMAGES.append(r.url) if r.status == 404 else None)

    page.goto(BASE + "/index.html?fast=1", wait_until="load")
    page.wait_for_selector(".topic-card")

    # 1. 메인: 90개 토픽
    cards = page.locator(".topic-card").count()
    active = page.locator(".topic-card:not(.locked)").count()
    locked = page.locator(".topic-card.locked").count()
    check("메인: 토픽 90개 그리드", cards == 90, f"{cards}개")
    check("메인: 90개 토픽 모두 열림", active == 90 and locked == 0, f"활성 {active}, 준비 중 {locked}")
    check("메인: 검색창·분류 칩", page.locator("#topicSearch").is_visible() and page.locator(".chip").count() == 12,
          f"칩 {page.locator('.chip').count()}개")
    page.fill("#topicSearch", "호텔")
    page.wait_for_timeout(150)
    check("메인: 검색 '호텔' 결과", page.locator(".topic-card").count() == 1, page.locator(".topic-card").count())
    page.fill("#topicSearch", "")
    page.wait_for_timeout(120)
    shot(page, "01_home_desktop.png")

    # 잠긴 토픽이 남아 있을 때만 안내를 확인한다(90개 모두 열리면 건너뜀)
    if locked:
        page.click('.topic-card.locked')
        page.wait_for_timeout(250)
        toast_visible = page.locator("#toast.show").count() == 1
        check("메인: 준비 중 토픽 클릭 안내", toast_visible, page.locator("#toast").inner_text())
        page.wait_for_timeout(2300)  # 안내가 사라진 뒤 화면을 찍는다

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
    # 문장 목록 클릭 → 사진/문장 바뀜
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

    # 4회 따라 말하기 완료 → 팝업 → 게임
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
    # 미리보기 → 섞기 → 문제 단계까지
    page.wait_for_selector("#matchGrid.phase-ask", timeout=20000)
    flipped_now = page.locator("#matchGrid .mcard.flipped").count()
    check("매칭: 섞은 뒤 앞면 공개", flipped_now == 0, f"뒤집힌 카드 {flipped_now}")
    shot(page, "07_match_desktop.png")
    # 첫 문제: 4번 카드를 먼저 눌러 오답 피드백(Oops)을 확인한다 (정답은 1번부터 순서대로 나옴)
    solved = 0
    saw_oops = False
    first = page.locator('#matchGrid .mcard[data-pos="3"]')
    if first.count():
        first.click()
        page.wait_for_timeout(180)
        if "Oops" in page.locator("#matchMsg").inner_text():
            saw_oops = True
    # 정답 카드가 나올 때까지 차례로 탭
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
    page.click("#modalRoot .m-btns .btn-ghost")  # 토픽 메뉴로

    # 콘솔 에러 (Supabase 401 은 따로 센다: anon 권한이 없을 때 나는 응답)
    sb401 = [e for e in errors if "401" in e]
    app_errors = [e for e in errors if "401" not in e]
    check("콘솔 에러 0건", len(app_errors) == 0, "; ".join(app_errors[:5]))
    check("Supabase 401 없음(anon 권한)", len(sb401) == 0, "; ".join(sb401[:3]))
    ctx.close()
    return errors


def mobile(browser):
    ctx = browser.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True,
                              device_scale_factor=2, locale="ko-KR", reduced_motion="reduce")
    page = ctx.new_page()
    errors = []
    page.on("pageerror", lambda e: errors.append("pageerror: " + str(e)))
    page.on("console", lambda m: errors.append("console: " + m.text) if m.type == "error" else None)

    page.goto(BASE + "/index.html?fast=1", wait_until="load")
    page.wait_for_selector(".topic-card")
    check("모바일: 토픽 90개", page.locator(".topic-card").count() == 90, page.locator(".topic-card").count())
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

    # 화면이 가로로 넘치지 않는지
    overflow = page.evaluate("() => document.documentElement.scrollWidth - document.documentElement.clientWidth")
    check("모바일: 가로 스크롤 없음", overflow <= 1, f"{overflow}px")

    check("모바일: 콘솔 에러 0건", len([e for e in errors if "401" not in e]) == 0, "; ".join([e for e in errors if "401" not in e][:5]))
    ctx.close()
    return errors


def main():
    subprocess.run([sys.executable, os.path.join(ROOT, "tools", "build_manifest.py")], check=False)
    server = start_server()
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch()
            try:
                desktop(browser)
                mobile(browser)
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
        print(f"이미지 404 {len(pending)}건(다른 작업에서 생성 중): " + ", ".join(x.split('/')[-1] for x in pending[:6]))
    with open(os.path.join(SHOTS, "report.json"), "w", encoding="utf-8") as f:
        json.dump({"results": RESULTS, "passed": ok, "total": len(RESULTS), "pending_images": pending}, f,
                  ensure_ascii=False, indent=1)
    return 0 if ok == len(RESULTS) else 1


if __name__ == "__main__":
    sys.exit(main())
