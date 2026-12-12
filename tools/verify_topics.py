#!/usr/bin/env python3
"""영어회화 토픽 전수 검사(토픽 수는 data/topics.json 을 따른다).

`data/topics.json`(병합본)을 기준으로 토픽마다
  ① 번호·순서·문장 30개  ② 사진 30장  ③ 문장 음원 30개  ④ 아이콘 1장
  ⑤ 제목 음원 1개  ⑥ 개별 JSON(내용 일치)  을 0바이트·누락 없이 확인하고,
`data/pilot_data.js`·`data/images.js`가 병합본과 같은지도 본다.

사용:  python3 tools/verify_topics.py
"""
import json
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data")
TOPICS_JSON = os.path.join(DATA, "topics.json")

ok_all = True
problems = []


def bad(msg):
    global ok_all
    ok_all = False
    problems.append(msg)


def load_js(path, var):
    with open(path, encoding="utf-8") as f:
        s = f.read()
    m = re.search(re.escape(var) + r"\s*=\s*(.*);\s*$", s, re.S)
    return json.loads(m.group(1))


def size(path):
    return os.path.getsize(path) if os.path.isfile(path) else -1


def main():
    with open(TOPICS_JSON, encoding="utf-8") as f:
        data = json.load(f)
    topics = data["topics"]

    if len(topics) < 1:
        bad("토픽이 없음")
    n = len(topics)
    nums = [t["num"] for t in topics]
    if nums != list(range(1, n + 1)):
        bad(f"num 이 1..{n} 순서가 아님: {nums[:5]}...")
    ids = [t["id"] for t in topics]
    if len(set(ids)) != len(ids):
        bad("중복 id 있음")
    cats = set(data.get("categories", []))
    for t in topics:
        if t["category"] not in cats:
            bad(f"categories 에 없는 카테고리: {t['id']} {t['category']}")
    for c in cats:
        if c not in {t["category"] for t in topics}:
            bad(f"쓰이지 않는 카테고리: {c}")

    photo_n = audio_n = 0
    seen_dirs = set()
    for i, t in enumerate(topics, 1):
        tid, num = t["id"], t["num"]
        if num != i:
            bad(f"{tid}: num {num} != 위치 {i}")
        if not t.get("active"):
            bad(f"{tid}: active 가 아님")
        sents = t.get("sentences") or []
        if len(sents) != 30 or t.get("sentence_count") != 30:
            bad(f"{tid}: 문장 {len(sents)}개 (30이어야 함)")
        for k, s in enumerate(sents, 1):
            if s.get("idx") != k or s.get("img") != f"{k:02d}.jpg":
                bad(f"{tid}: {k}번째 문장 idx/img 불일치")
            if not (s.get("en") or "").strip() or not (s.get("ko") or "").strip():
                bad(f"{tid}: {k}번째 문장 빈 값")

        # 앞·뒤 대화 맞히기(qa_pairs): 엄선한 3~8쌍, 문장 번호·중복 확인
        # (countries 처럼 나라 소개 문장만 있는 토픽은 대화가 없어 0쌍)
        pairs = t.get("qa_pairs") or []
        if tid == "countries":
            if pairs:
                bad(f"{tid}: 대화가 없는 토픽인데 qa_pairs {len(pairs)}쌍")
        elif not (3 <= len(pairs) <= 8):
            bad(f"{tid}: qa_pairs {len(pairs)}쌍 (3~8쐍이어야 함)")
        seen_pairs = set()
        for pr in pairs:
            a, b, ask = pr.get("anchor"), pr.get("answer"), pr.get("ask")
            if ask not in ("after", "before"):
                bad(f"{tid}: qa_pairs ask 값 이상 {ask}")
            if not (isinstance(a, int) and isinstance(b, int) and 1 <= a <= 30 and 1 <= b <= 30):
                bad(f"{tid}: qa_pairs 문장 번호 이상 {a}→{b}")
            elif a == b:
                bad(f"{tid}: qa_pairs 같은 문장끼리 {a}")
            else:
                key = tuple(sorted((a, b)))
                if key in seen_pairs:
                    bad(f"{tid}: qa_pairs 중복 짝 {a}↔{b}")
                seen_pairs.add(key)

        img_dir = os.path.join(ROOT, t["img_dir"])
        aud_dir = os.path.join(ROOT, t["audio_dir"])
        seen_dirs.add(os.path.basename(img_dir))
        seen_dirs.add(os.path.basename(aud_dir))
        for k in range(1, 31):
            p = os.path.join(img_dir, f"{k:02d}.jpg")
            if size(p) < 10000:
                bad(f"{tid}: 사진 {k:02d}.jpg 없음/작음 ({size(p)})")
            else:
                photo_n += 1
            a = os.path.join(aud_dir, f"{k:02d}.mp3")
            if size(a) < 2000:
                bad(f"{tid}: 문장 음원 {k:02d}.mp3 없음/작음 ({size(a)})")
            else:
                audio_n += 1

        if size(os.path.join(ROOT, t["icon"])) < 1000:
            bad(f"{tid}: 아이콘 {t['icon']} 없음")
        title_mp3 = os.path.join(ROOT, "assets", "audio", "topics", f"{num:02d}.mp3")
        if size(title_mp3) < 2000:
            bad(f"{tid}: 제목 음원 {num:02d}.mp3 없음/작음")
        else:
            out = subprocess.run(
                ["ffprobe", "-v", "error", "-show_entries", "format=duration",
                 "-of", "default=nw=1:nk=1", title_mp3],
                capture_output=True, text=True)
            try:
                dur = float(out.stdout.strip())
            except ValueError:
                dur = -1
            if not (0.4 < dur < 8.0):
                bad(f"{tid}: 제목 음원 길이 이상 {dur}s")

        jp = os.path.join(DATA, "topics", f"{num:02d}_{tid}.json")
        if size(jp) < 500:
            bad(f"{tid}: 개별 JSON 없음/0바이트 ({jp})")
        else:
            with open(jp, encoding="utf-8") as f:
                j = json.load(f)
            if j != t:
                bad(f"{tid}: 개별 JSON 이 topics.json 과 다름")

    # 남은 폴더(지운 토픽 등) 확인
    for d in sorted(os.listdir(os.path.join(ROOT, "assets", "img"))):
        if d not in seen_dirs and os.path.isdir(os.path.join(ROOT, "assets", "img", d)):
            if os.listdir(os.path.join(ROOT, "assets", "img", d)):
                bad(f"assets/img/{d}: 토픽에 없는 폴더에 파일이 있음")
    for d in sorted(os.listdir(os.path.join(ROOT, "assets", "audio"))):
        p = os.path.join(ROOT, "assets", "audio", d)
        if os.path.isdir(p) and d != "topics" and d not in seen_dirs:
            bad(f"assets/audio/{d}: 토픽에 없는 폴더")

    # 병합 산출물
    pilot = load_js(os.path.join(DATA, "pilot_data.js"), "window.CONV_DATA")
    if pilot != data:
        bad("pilot_data.js 가 topics.json 과 다름")
    imgs = load_js(os.path.join(DATA, "images.js"), "window.CONV_IMAGES")["files"]
    expect_imgs = n * 30 + n  # 토픽당 사전 30장 + 아이콘 1장
    if len(imgs) != expect_imgs:
        bad(f"images.js {len(imgs)}장 ({expect_imgs}이어야 함)")
    for t in topics:
        for k in range(1, 31):
            p = f"{t['img_dir']}/{k:02d}.jpg"
            if p not in imgs:
                bad(f"images.js 에 {p} 없음")
        if t["icon"] not in imgs:
            bad(f"images.js 에 아이콘 {t['icon']} 없음")

    pair_n = sum(len(t.get("qa_pairs") or []) for t in topics)
    print(f"토픽 {len(topics)}개 / 사진 {photo_n}장 / 문장 음원 {audio_n}개 / "
          f"아이콘 {len(topics)}장 / 제목 음원 {len(topics)}개 / images.js {len(imgs)}장 / "
          f"qa_pairs {pair_n}쌍")
    if problems:
        print(f"\n문제 {len(problems)}건")
        for m in problems[:40]:
            print(" -", m)
        sys.exit(1)
    print("모두 일치 — 문제 없음")


if __name__ == "__main__":
    main()
