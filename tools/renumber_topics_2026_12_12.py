#!/usr/bin/env python3
"""90토픽 순서 재배치 (2026-12-12).

- 새 1번 토픽 `greetings`(첫만남 & 자기소개)를 넣고 `cleaning`(청소와 정리)을 뺀다.
- 남은 90개 토픽을 '인사·첫만남 → 학교·일상·식당·카페 → 생활·쇼핑 → 여행·교통
  → 건강 → 직장 → 감정 → 날씨 → 스포츠·여가' 순으로 다시 번호를 매긴다.
- 토픽 JSON(`data/topics/{nn}_{id}.json`), `data/topics.json`, 아이콘 파일 이름,
  제목 음원(`assets/audio/topics/{nn}.mp3`)을 새 번호에 1:1로 맞춘다.

되돌리기가 어려운 이동이므로 임시 폴더를 거쳐 바꾸고, 뺀 토픽 파일은
저장소 밖(`work/_removed_cleaning/`)으로 옮겨 둔다.

사용:  python3 tools/renumber_topics_2026_12_12.py --check   (검사만)
       python3 tools/renumber_topics_2026_12_12.py           (실행)
"""
import json
import os
import shutil
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data")
TOPIC_DIR = os.path.join(DATA, "topics")
ICON_DIR = os.path.join(ROOT, "assets", "icons")
TITLE_AUDIO_DIR = os.path.join(ROOT, "assets", "audio", "topics")
IMG_DIR = os.path.join(ROOT, "assets", "img")
AUDIO_DIR = os.path.join(ROOT, "assets", "audio")
TMP_ICON = os.path.join(os.path.dirname(ROOT), "_tmp_icons_new")
TMP_AUDIO = os.path.join(os.path.dirname(ROOT), "_tmp_title_audio_new")
REMOVED = os.path.join(os.path.dirname(ROOT), "_removed_cleaning")

DROP = "cleaning"

# 새 순서 (1번부터 90번까지)
ORDER = [
    # 인사·첫만남
    "greetings",
    # 학교 (쉬운 학교생활부터)
    "firstday", "friends", "inclass", "homework", "exam",
    "groupproject", "library", "pe", "afterschool", "graduation",
    # 식당·카페
    "cafe", "ordering", "fastfood", "dessert", "streetfood", "foodtalk", "reservation",
    # 생활 (집·가족)
    "family", "plans", "chores", "cooking", "pets",
    # 쇼핑
    "convenience", "supermarket", "shopping", "clothes", "shoes", "market",
    # 생활 (행사·공공기관·집구하기)
    "birthday", "gift", "dating", "bank", "postoffice", "office", "findinghome", "moving",
    # 여행·교통
    "countries", "airport", "customs", "hotel", "directions", "taxi",
    "subway", "bus", "train", "sightseeing", "rentalcar",
    # 건강
    "pharmacy", "hospital", "cold", "dentist", "eyedoctor", "emergency",
    # 직장
    "firstwork", "meeting", "emailphone", "smalltalk", "overtime", "interview", "parttime",
    # 감정
    "thanks", "sorry", "praise", "favor", "refuse", "feelings", "comfort", "angry", "opinion",
    # 날씨
    "weather", "seasons", "rainy", "snowy", "airquality",
    # 스포츠
    "soccer", "baseball", "basketball", "sportsgame",
    "swimming", "gym", "hiking", "cycling", "camping",
    # 여가
    "movie", "concert", "karaoke", "games", "reading", "travelplan",
]

# 카테고리 표시 순서도 새 토픽 순서를 따른다.
CATEGORIES = ["일상", "학교", "식당", "생활", "쇼핑", "여행", "건강", "직장", "감정", "날씨", "스포츠", "여가"]

GREETINGS_ICON = "assets/icons/topic_greetings.png"


def icon_path(tid, num):
    return GREETINGS_ICON if tid == "greetings" else f"assets/icons/topic_{num:02d}.png"


def load():
    with open(os.path.join(DATA, "topics.json"), encoding="utf-8") as f:
        data = json.load(f)
    old = {t["id"]: t for t in data["topics"]}
    # 개별 토픽 JSON(수정된 문장이 반영된 원본)으로 덮어쓴다.
    for fn in sorted(os.listdir(TOPIC_DIR)):
        if not fn.endswith(".json"):
            continue
        with open(os.path.join(TOPIC_DIR, fn), encoding="utf-8") as f:
            t = json.load(f)
        if t["id"] in old:
            old[t["id"]].update(t)
        else:
            old[t["id"]] = t
    return data, old


def check(old):
    ok = True
    if len(ORDER) != 90:
        print(f"! ORDER length {len(ORDER)} != 90")
        ok = False
    if len(set(ORDER)) != len(ORDER):
        dup = sorted({x for x in ORDER if ORDER.count(x) > 1})
        print("! duplicate ids:", dup)
        ok = False
    missing = sorted(set(old) - set(ORDER) - {DROP})
    extra = sorted(set(ORDER) - set(old))
    if missing:
        print("! 토픽이 빠짐:", missing)
        ok = False
    if extra:
        print("! 없는 토픽:", extra)
        ok = False
    print(f"ORDER 90개 / 기존 토픽 {len(old)}개 / 뺀 토픽 {DROP}")
    return ok


def main(apply):
    data, old = load()
    if not check(old):
        sys.exit(1)
    if not apply:
        for i, tid in enumerate(ORDER, 1):
            t = old[tid]
            print(f"{i:2d}  {tid:14s} {t['title_en']:28s} {t['category']}")
        return

    # 1) 뺀 토픽은 저장소 밖으로 옮긴다(사진 30장·음원 30개·아이콘).
    os.makedirs(REMOVED, exist_ok=True)
    for src, name in [
        (os.path.join(IMG_DIR, DROP), "img_" + DROP),
        (os.path.join(AUDIO_DIR, DROP), "audio_" + DROP),
        (os.path.join(ICON_DIR, f"topic_{old[DROP]['num']:02d}.png"), f"topic_{old[DROP]['num']:02d}.png"),
    ]:
        if os.path.isdir(src):
            shutil.move(src, os.path.join(REMOVED, name))
            print("moved out:", src)

    # 2) 새 topics.json + 토픽 JSON 90개
    topics = []
    for num, tid in enumerate(ORDER, 1):
        t = dict(old[tid])
        t["num"] = num
        t["active"] = True
        t["icon"] = icon_path(tid, num)
        topics.append(t)
    new_data = {"version": "2026-12-12", "app": data.get("app", "영어회화 90"),
                "categories": CATEGORIES, "topics": topics}
    for fn in os.listdir(TOPIC_DIR):
        if fn.endswith(".json"):
            os.remove(os.path.join(TOPIC_DIR, fn))
    for t in topics:
        path = os.path.join(TOPIC_DIR, f"{t['num']:02d}_{t['id']}.json")
        with open(path, "w", encoding="utf-8") as f:
            json.dump(t, f, ensure_ascii=False, indent=1)
    with open(os.path.join(DATA, "topics.json"), "w", encoding="utf-8") as f:
        json.dump(new_data, f, ensure_ascii=False, indent=1)
    print(f"wrote topics.json + {len(topics)} topic JSON")

    # 3) 아이콘 파일 이름을 새 번호로 (임시 폴더 경유)
    os.makedirs(TMP_ICON, exist_ok=True)
    moves = []
    for num, tid in enumerate(ORDER, 1):
        if tid == "greetings":
            continue
        src = os.path.join(ICON_DIR, f"topic_{old[tid]['num']:02d}.png")
        dst = os.path.join(TMP_ICON, f"topic_{num:02d}.png")
        if not os.path.isfile(src):
            print("! 아이콘 없음:", src)
            sys.exit(1)
        shutil.copy2(src, dst)
        moves.append(dst)
    for fn in os.listdir(ICON_DIR):
        if fn.startswith("topic_") and fn != "topic_greetings.png" and fn.endswith(".png"):
            os.remove(os.path.join(ICON_DIR, fn))
    for p in moves:
        shutil.copy2(p, os.path.join(ICON_DIR, os.path.basename(p)))
    shutil.rmtree(TMP_ICON)
    print(f"renamed {len(moves)} icons (+ topic_greetings.png)")

    # 4) 제목 음원 이름을 새 번호로 (임시 폴더 경유)
    os.makedirs(TMP_AUDIO, exist_ok=True)
    moves = []
    for num, tid in enumerate(ORDER, 1):
        if tid == "greetings":
            src = os.path.join(TITLE_AUDIO_DIR, "greetings.mp3")
        else:
            src = os.path.join(TITLE_AUDIO_DIR, f"{old[tid]['num']:02d}.mp3")
        dst = os.path.join(TMP_AUDIO, f"{num:02d}.mp3")
        if not os.path.isfile(src):
            print("! 제목 음원 없음:", src)
            sys.exit(1)
        shutil.copy2(src, dst)
        moves.append(dst)
    for fn in os.listdir(TITLE_AUDIO_DIR):
        if fn.endswith(".mp3"):
            os.remove(os.path.join(TITLE_AUDIO_DIR, fn))
    for p in moves:
        shutil.copy2(p, os.path.join(TITLE_AUDIO_DIR, os.path.basename(p)))
    shutil.rmtree(TMP_AUDIO)
    print(f"renamed {len(moves)} title audios")


if __name__ == "__main__":
    main("--check" not in sys.argv)
