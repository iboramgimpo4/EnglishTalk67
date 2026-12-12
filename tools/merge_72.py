#!/usr/bin/env python3
"""90토픽 → 통합 정리안(18묶음) 적용 + 번호·아이콘·제목 음원 재정렬 (2026-12-12).

사용자가 확정한 정리안: 아래 18묶음(2~3개 토픽)을 각각 30문장짜리 1개 토픽으로 합친다.
  · 문장은 원래 토픽에서 실용적인 것을 골라 30개(SELECT)만 남기고,
    그 문장의 사진(`assets/img/{orig}/{idx:02d}.jpg`)과 음원(`assets/audio/{orig}/{idx:02d}.mp3`)을
    그대로 새 토픽 폴더(`assets/img/{new}/{01..30}.jpg`)로 복사한다.
  · 남는 토픽은 번호만 새로 매기고(id·폴더 그대로) 아이콘·제목 음원 이름을 새 번호에 맞춘다.
  · 18묶음이 합쳐지면 90 → 67토픽이 된다.
  · 합쳐져 빠지는 토픽의 폴더·JSON은 지우기 전에 저장소 밖 `work/_bk_72merge/`에 백업한다.

사용:  python3 tools/merge_72.py --check   (무엇이 바뀌는지만 출력)
       python3 tools/merge_72.py           (실행)
"""
import json
import os
import shutil
import subprocess
import sys
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUTSIDE = os.path.dirname(ROOT)
DATA = os.path.join(ROOT, "data")
TOPIC_DIR = os.path.join(DATA, "topics")
IMG_DIR = os.path.join(ROOT, "assets", "img")
AUDIO_DIR = os.path.join(ROOT, "assets", "audio")
ICON_DIR = os.path.join(ROOT, "assets", "icons")
TITLE_DIR = os.path.join(AUDIO_DIR, "topics")
BACKUP = os.path.join(OUTSIDE, "_bk_72merge")

VOICE = "en-US-AriaNeural"
RATE = "-8%"

# ── 18묶음: 새 토픽 정보 + 30문장 선별(원래 토픽 id, 원래 idx) ────────────────
MERGES = [
    {
        "id": "classhomework", "title_ko": "수업과 숙제", "title_en": "Class & Homework",
        "parts": ["inclass", "homework"], "icon_from": "inclass",
        "pick": [("inclass", 1), ("inclass", 2), ("inclass", 5), ("inclass", 6), ("inclass", 7),
                 ("inclass", 8), ("inclass", 9), ("inclass", 10), ("inclass", 11), ("inclass", 13),
                 ("inclass", 18), ("inclass", 19), ("inclass", 22), ("inclass", 27), ("inclass", 28),
                 ("homework", 2), ("homework", 4), ("homework", 5), ("homework", 6), ("homework", 7),
                 ("homework", 8), ("homework", 10), ("homework", 13), ("homework", 14), ("homework", 15),
                 ("homework", 17), ("homework", 19), ("homework", 21), ("homework", 23), ("homework", 29)],
    },
    {
        "id": "cafedessert", "title_ko": "카페와 디저트", "title_en": "Cafe & Desserts",
        "parts": ["cafe", "dessert"], "icon_from": "cafe",
        "pick": [("cafe", 1), ("cafe", 2), ("cafe", 3), ("cafe", 4), ("cafe", 5),
                 ("cafe", 6), ("cafe", 7), ("cafe", 9), ("cafe", 10), ("cafe", 11),
                 ("cafe", 12), ("cafe", 15), ("cafe", 19), ("cafe", 20), ("cafe", 23),
                 ("dessert", 1), ("dessert", 2), ("dessert", 4), ("dessert", 5), ("dessert", 7),
                 ("dessert", 8), ("dessert", 9), ("dessert", 10), ("dessert", 11), ("dessert", 13),
                 ("dessert", 14), ("dessert", 17), ("dessert", 19), ("dessert", 23), ("dessert", 25)],
    },
    {
        "id": "orderingfood", "title_ko": "식당에서 주문하기", "title_en": "Ordering Food",
        "parts": ["ordering", "fastfood"], "icon_from": "ordering",
        "pick": [("ordering", 1), ("ordering", 3), ("ordering", 4), ("ordering", 5), ("ordering", 6),
                 ("ordering", 7), ("ordering", 8), ("ordering", 9), ("ordering", 11), ("ordering", 12),
                 ("ordering", 14), ("ordering", 18), ("ordering", 21), ("ordering", 27), ("ordering", 28),
                 ("fastfood", 1), ("fastfood", 2), ("fastfood", 3), ("fastfood", 4), ("fastfood", 5),
                 ("fastfood", 6), ("fastfood", 8), ("fastfood", 9), ("fastfood", 11), ("fastfood", 13),
                 ("fastfood", 15), ("fastfood", 17), ("fastfood", 21), ("fastfood", 23), ("fastfood", 28)],
    },
    {
        "id": "streetfoodtaste", "title_ko": "길거리 음식과 맛", "title_en": "Street Food & Taste",
        "parts": ["streetfood", "foodtalk"], "icon_from": "streetfood",
        "pick": [("streetfood", 1), ("streetfood", 2), ("streetfood", 3), ("streetfood", 4), ("streetfood", 5),
                 ("streetfood", 6), ("streetfood", 9), ("streetfood", 11), ("streetfood", 12), ("streetfood", 13),
                 ("streetfood", 14), ("streetfood", 16), ("streetfood", 17), ("streetfood", 21), ("streetfood", 30),
                 ("foodtalk", 1), ("foodtalk", 2), ("foodtalk", 4), ("foodtalk", 5), ("foodtalk", 6),
                 ("foodtalk", 8), ("foodtalk", 9), ("foodtalk", 10), ("foodtalk", 11), ("foodtalk", 12),
                 ("foodtalk", 16), ("foodtalk", 18), ("foodtalk", 20), ("foodtalk", 23), ("foodtalk", 29)],
    },
    {
        "id": "grocerymarket", "title_ko": "마트·편의점·시장", "title_en": "Grocery & Market",
        "parts": ["convenience", "supermarket", "market"], "icon_from": "supermarket",
        "pick": [("convenience", 1), ("convenience", 2), ("convenience", 4), ("convenience", 5),
                 ("convenience", 8), ("convenience", 9), ("convenience", 15), ("convenience", 17),
                 ("convenience", 18), ("convenience", 20),
                 ("supermarket", 1), ("supermarket", 3), ("supermarket", 4), ("supermarket", 7),
                 ("supermarket", 9), ("supermarket", 10), ("supermarket", 11), ("supermarket", 15),
                 ("supermarket", 17), ("supermarket", 21),
                 ("market", 1), ("market", 4), ("market", 5), ("market", 6), ("market", 9),
                 ("market", 10), ("market", 13), ("market", 14), ("market", 16), ("market", 27)],
    },
    {
        "id": "clothesshoes", "title_ko": "옷·신발 쇼핑하기", "title_en": "Clothes & Shoes",
        "parts": ["shopping", "clothes", "shoes"], "icon_from": "clothes",
        "pick": [("shopping", 1), ("shopping", 3), ("shopping", 5), ("shopping", 6), ("shopping", 8),
                 ("shopping", 10), ("shopping", 13), ("shopping", 15), ("shopping", 18), ("shopping", 20),
                 ("clothes", 1), ("clothes", 3), ("clothes", 4), ("clothes", 5), ("clothes", 7),
                 ("clothes", 8), ("clothes", 11), ("clothes", 13), ("clothes", 18), ("clothes", 21),
                 ("shoes", 1), ("shoes", 2), ("shoes", 4), ("shoes", 6), ("shoes", 9),
                 ("shoes", 10), ("shoes", 12), ("shoes", 16), ("shoes", 21), ("shoes", 26)],
    },
    {
        "id": "birthdaygift", "title_ko": "생일과 선물", "title_en": "Birthdays & Gifts",
        "parts": ["birthday", "gift"], "icon_from": "birthday",
        "pick": [("birthday", 1), ("birthday", 2), ("birthday", 3), ("birthday", 4), ("birthday", 6),
                 ("birthday", 7), ("birthday", 9), ("birthday", 10), ("birthday", 13), ("birthday", 14),
                 ("birthday", 16), ("birthday", 19), ("birthday", 20), ("birthday", 21), ("birthday", 22),
                 ("gift", 1), ("gift", 2), ("gift", 3), ("gift", 4), ("gift", 6),
                 ("gift", 7), ("gift", 8), ("gift", 11), ("gift", 12), ("gift", 13),
                 ("gift", 17), ("gift", 19), ("gift", 20), ("gift", 22), ("gift", 28)],
    },
    {
        "id": "homemoving", "title_ko": "집 구하기와 이사", "title_en": "Finding a Home & Moving",
        "parts": ["findinghome", "moving"], "icon_from": "findinghome",
        "pick": [("findinghome", 1), ("findinghome", 2), ("findinghome", 3), ("findinghome", 4), ("findinghome", 5),
                 ("findinghome", 6), ("findinghome", 9), ("findinghome", 10), ("findinghome", 11), ("findinghome", 15),
                 ("findinghome", 18), ("findinghome", 20), ("findinghome", 22), ("findinghome", 24), ("findinghome", 27),
                 ("moving", 1), ("moving", 2), ("moving", 3), ("moving", 4), ("moving", 6),
                 ("moving", 8), ("moving", 11), ("moving", 12), ("moving", 15), ("moving", 17),
                 ("moving", 20), ("moving", 21), ("moving", 24), ("moving", 28), ("moving", 30)],
    },
    {
        "id": "airportimmigration", "title_ko": "공항과 입국 심사", "title_en": "Airport & Immigration",
        "parts": ["airport", "customs"], "icon_from": "airport",
        "pick": [("airport", 1), ("airport", 2), ("airport", 4), ("airport", 5), ("airport", 6),
                 ("airport", 8), ("airport", 9), ("airport", 10), ("airport", 11), ("airport", 16),
                 ("airport", 17), ("airport", 21), ("airport", 27), ("airport", 28), ("airport", 29),
                 ("customs", 1), ("customs", 2), ("customs", 3), ("customs", 4), ("customs", 6),
                 ("customs", 7), ("customs", 8), ("customs", 9), ("customs", 11), ("customs", 15),
                 ("customs", 17), ("customs", 18), ("customs", 25), ("customs", 26), ("customs", 28)],
    },
    {
        "id": "publictransit", "title_ko": "대중교통 타기", "title_en": "Public Transit",
        "parts": ["subway", "bus", "train"], "icon_from": "subway",
        "pick": [("subway", 1), ("subway", 3), ("subway", 6), ("subway", 7), ("subway", 9),
                 ("subway", 11), ("subway", 14), ("subway", 15), ("subway", 20), ("subway", 24),
                 ("bus", 2), ("bus", 3), ("bus", 5), ("bus", 8), ("bus", 9),
                 ("bus", 12), ("bus", 14), ("bus", 16), ("bus", 17), ("bus", 26),
                 ("train", 1), ("train", 4), ("train", 7), ("train", 8), ("train", 15),
                 ("train", 17), ("train", 18), ("train", 21), ("train", 23), ("train", 25)],
    },
    {
        "id": "coldpharmacy", "title_ko": "감기와 약국", "title_en": "Cold & Pharmacy",
        "parts": ["pharmacy", "cold"], "icon_from": "pharmacy",
        "pick": [("pharmacy", 2), ("pharmacy", 4), ("pharmacy", 6), ("pharmacy", 7), ("pharmacy", 8),
                 ("pharmacy", 10), ("pharmacy", 11), ("pharmacy", 12), ("pharmacy", 14), ("pharmacy", 15),
                 ("pharmacy", 16), ("pharmacy", 19), ("pharmacy", 21), ("pharmacy", 28), ("pharmacy", 29),
                 ("cold", 1), ("cold", 3), ("cold", 4), ("cold", 6), ("cold", 7),
                 ("cold", 8), ("cold", 10), ("cold", 12), ("cold", 14), ("cold", 17),
                 ("cold", 21), ("cold", 22), ("cold", 24), ("cold", 26), ("cold", 28)],
    },
    {
        "id": "hospitaler", "title_ko": "병원과 응급실", "title_en": "Hospital & ER",
        "parts": ["hospital", "emergency"], "icon_from": "hospital",
        "pick": [("hospital", 1), ("hospital", 2), ("hospital", 3), ("hospital", 4), ("hospital", 5),
                 ("hospital", 6), ("hospital", 8), ("hospital", 9), ("hospital", 10), ("hospital", 13),
                 ("hospital", 14), ("hospital", 17), ("hospital", 19), ("hospital", 21), ("hospital", 26),
                 ("emergency", 1), ("emergency", 2), ("emergency", 4), ("emergency", 5), ("emergency", 7),
                 ("emergency", 8), ("emergency", 11), ("emergency", 12), ("emergency", 13), ("emergency", 14),
                 ("emergency", 15), ("emergency", 16), ("emergency", 17), ("emergency", 26), ("emergency", 29)],
    },
    {
        "id": "firstdaycoworkers", "title_ko": "직장 첫 출근과 동료", "title_en": "First Day & Coworkers",
        "parts": ["firstwork", "smalltalk"], "icon_from": "firstwork",
        "pick": [("firstwork", 1), ("firstwork", 2), ("firstwork", 3), ("firstwork", 4), ("firstwork", 6),
                 ("firstwork", 7), ("firstwork", 8), ("firstwork", 11), ("firstwork", 14), ("firstwork", 15),
                 ("firstwork", 16), ("firstwork", 18), ("firstwork", 20), ("firstwork", 25), ("firstwork", 28),
                 ("smalltalk", 1), ("smalltalk", 3), ("smalltalk", 4), ("smalltalk", 5), ("smalltalk", 6),
                 ("smalltalk", 7), ("smalltalk", 8), ("smalltalk", 10), ("smalltalk", 11), ("smalltalk", 13),
                 ("smalltalk", 15), ("smalltalk", 17), ("smalltalk", 19), ("smalltalk", 23), ("smalltalk", 27)],
    },
    {
        "id": "thankscompliments", "title_ko": "감사와 칭찬", "title_en": "Thanks & Compliments",
        "parts": ["thanks", "praise"], "icon_from": "thanks",
        "pick": [("thanks", 1), ("thanks", 2), ("thanks", 3), ("thanks", 4), ("thanks", 6),
                 ("thanks", 7), ("thanks", 9), ("thanks", 10), ("thanks", 11), ("thanks", 12),
                 ("thanks", 14), ("thanks", 16), ("thanks", 18), ("thanks", 19), ("thanks", 23),
                 ("praise", 1), ("praise", 2), ("praise", 3), ("praise", 4), ("praise", 5),
                 ("praise", 7), ("praise", 9), ("praise", 10), ("praise", 12), ("praise", 13),
                 ("praise", 15), ("praise", 19), ("praise", 20), ("praise", 21), ("praise", 27)],
    },
    {
        "id": "feelingscomfort", "title_ko": "기분 표현과 위로", "title_en": "Feelings & Comfort",
        "parts": ["feelings", "comfort"], "icon_from": "feelings",
        "pick": [("feelings", 1), ("feelings", 2), ("feelings", 3), ("feelings", 4), ("feelings", 5),
                 ("feelings", 6), ("feelings", 8), ("feelings", 9), ("feelings", 11), ("feelings", 12),
                 ("feelings", 14), ("feelings", 16), ("feelings", 21), ("feelings", 22), ("feelings", 29),
                 ("comfort", 2), ("comfort", 3), ("comfort", 4), ("comfort", 6), ("comfort", 7),
                 ("comfort", 9), ("comfort", 10), ("comfort", 11), ("comfort", 12), ("comfort", 13),
                 ("comfort", 16), ("comfort", 17), ("comfort", 19), ("comfort", 23), ("comfort", 29)],
    },
    {
        "id": "weathertalk", "title_ko": "날씨 이야기", "title_en": "Talking About Weather",
        "parts": ["weather", "rainy", "snowy"], "icon_from": "weather",
        "pick": [("weather", 1), ("weather", 2), ("weather", 3), ("weather", 4), ("weather", 5),
                 ("weather", 8), ("weather", 10), ("weather", 14), ("weather", 19), ("weather", 23),
                 ("rainy", 2), ("rainy", 4), ("rainy", 7), ("rainy", 9), ("rainy", 12),
                 ("rainy", 14), ("rainy", 17), ("rainy", 19), ("rainy", 24), ("rainy", 27),
                 ("snowy", 2), ("snowy", 3), ("snowy", 6), ("snowy", 7), ("snowy", 9),
                 ("snowy", 10), ("snowy", 13), ("snowy", 16), ("snowy", 23), ("snowy", 30)],
    },
    {
        "id": "ballsports", "title_ko": "구기 스포츠", "title_en": "Ball Sports",
        "parts": ["soccer", "baseball", "basketball"], "icon_from": "soccer",
        "pick": [("soccer", 1), ("soccer", 3), ("soccer", 4), ("soccer", 6), ("soccer", 9),
                 ("soccer", 12), ("soccer", 15), ("soccer", 21), ("soccer", 24), ("soccer", 30),
                 ("baseball", 1), ("baseball", 2), ("baseball", 3), ("baseball", 7), ("baseball", 11),
                 ("baseball", 14), ("baseball", 15), ("baseball", 18), ("baseball", 19), ("baseball", 24),
                 ("basketball", 1), ("basketball", 2), ("basketball", 4), ("basketball", 7), ("basketball", 10),
                 ("basketball", 12), ("basketball", 13), ("basketball", 17), ("basketball", 18), ("basketball", 30)],
    },
    {
        "id": "movieconcert", "title_ko": "영화관과 콘서트", "title_en": "Movies & Concerts",
        "parts": ["movie", "concert"], "icon_from": "movie",
        "pick": [("movie", 1), ("movie", 3), ("movie", 4), ("movie", 5), ("movie", 6),
                 ("movie", 7), ("movie", 8), ("movie", 10), ("movie", 13), ("movie", 16),
                 ("movie", 18), ("movie", 21), ("movie", 23), ("movie", 26), ("movie", 29),
                 ("concert", 1), ("concert", 2), ("concert", 3), ("concert", 5), ("concert", 7),
                 ("concert", 9), ("concert", 10), ("concert", 11), ("concert", 13), ("concert", 18),
                 ("concert", 20), ("concert", 23), ("concert", 24), ("concert", 27), ("concert", 30)],
    },
]


def load():
    with open(os.path.join(DATA, "topics.json"), encoding="utf-8") as f:
        return json.load(f)


def plan(data):
    """새 토픽 목록(순서대로) + 합쳐지는 id 집합을 만든다."""
    by_id = {t["id"]: t for t in data["topics"]}
    merged_by_rep = {}
    absorbed = set()
    for m in MERGES:
        for p in m["parts"]:
            if p not in by_id:
                raise SystemExit(f"없는 토픽 id: {p}")
        merged_by_rep[m["parts"][0]] = m
        absorbed.update(m["parts"][1:])
    new_list = []
    for t in data["topics"]:
        if t["id"] in absorbed:
            continue
        if t["id"] in merged_by_rep:
            new_list.append(("merge", merged_by_rep[t["id"]], t))
        else:
            new_list.append(("keep", t, t))
    return new_list, by_id


def build_topic(m, rep, by_id, new_num):
    src = by_id[m["parts"][0]]
    sents = []
    for k, (oid, oidx) in enumerate(m["pick"], 1):
        o = by_id[oid]
        old = next(s for s in o["sentences"] if s["idx"] == oidx)
        sents.append({"idx": k, "img": f"{k:02d}.jpg", "en": old["en"], "ko": old["ko"],
                      "_src": (oid, oidx)})
    return {
        "num": new_num,
        "id": m["id"],
        "title_ko": m["title_ko"],
        "title_en": m["title_en"],
        "emoji": src.get("emoji", ""),
        "category": src["category"],
        "color": src.get("color", "#2563eb"),
        "ink": src.get("ink", "#1e3a8a"),
        "active": True,
        "icon": None,  # 아래에서 채운다
        "img_dir": f"assets/img/{m['id']}",
        "audio_dir": f"assets/audio/{m['id']}",
        "sentence_count": 30,
        "sentences": sents,
    }


def main():
    check = "--check" in sys.argv
    data = load()
    new_list, by_id = plan(data)
    n_total = len(new_list)
    print(f"새 토픽 수: {n_total} (기존 {len(data['topics'])}), 병합 {len(MERGES)}묶음")

    # 선별 검증
    for m in MERGES:
        assert len(m["pick"]) == 30, (m["id"], len(m["pick"]))
        for oid, oidx in m["pick"]:
            assert 1 <= oidx <= 30, (m["id"], oid, oidx)
        keys = [f"{o}#{i}" for o, i in m["pick"]]
        assert len(set(keys)) == 30, m["id"]
    print("선별 문장 18×30=540개 확인 OK")

    if check:
        for i, (kind, obj, rep) in enumerate(new_list, 1):
            label = obj["id"] if kind == "keep" else f"{obj['id']} ← {'+'.join(obj['parts'])}"
            print(f"  {i:02d} [{kind:5}] {label}")
        return

    # ── 백업 ─────────────────────────────────────────────────────────────
    if os.path.isdir(BACKUP):
        raise SystemExit(f"백업 폴더가 이미 있음: {BACKUP} — 먼저 확인하세요")
    os.makedirs(BACKUP)
    shutil.copytree(TOPIC_DIR, os.path.join(BACKUP, "data_topics"))
    for fn in ("topics.json", "pilot_data.js", "images.js"):
        shutil.copy2(os.path.join(DATA, fn), BACKUP)
    shutil.copytree(ICON_DIR, os.path.join(BACKUP, "assets_icons"))
    shutil.copytree(TITLE_DIR, os.path.join(BACKUP, "assets_audio_topics"))
    removed_ids = sorted({p for m in MERGES for p in m["parts"]})
    for rid in removed_ids:
        for base in (IMG_DIR, AUDIO_DIR):
            p = os.path.join(base, rid)
            if os.path.isdir(p):
                shutil.copytree(p, os.path.join(BACKUP, os.path.basename(base) + "_" + rid))
    print(f"백업 완료: {BACKUP}")

    # ── 합쳐지는 토픽: 사진·음원 복사 + JSON ────────────────────────────
    new_topics = []
    for i, (kind, obj, rep) in enumerate(new_list, 1):
        if kind == "merge":
            t = build_topic(obj, rep, by_id, i)
            new_img = os.path.join(IMG_DIR, obj["id"])
            new_aud = os.path.join(AUDIO_DIR, obj["id"])
            if os.path.isdir(new_img) or os.path.isdir(new_aud):
                raise SystemExit(f"이미 존재: {new_img} / {new_aud}")
            os.makedirs(new_img)
            os.makedirs(new_aud)
            for s in t["sentences"]:
                oid, oidx = s["_src"]
                s.pop("_src")
                shutil.copy2(os.path.join(IMG_DIR, oid, f"{oidx:02d}.jpg"),
                             os.path.join(new_img, s["img"]))
                shutil.copy2(os.path.join(AUDIO_DIR, oid, f"{oidx:02d}.mp3"),
                             os.path.join(new_aud, f"{s['idx']:02d}.mp3"))
            t["icon"] = f"assets/icons/topic_{i:02d}.png"
            new_topics.append(t)
        else:
            t = dict(obj)
            t["num"] = i
            t["icon"] = rep["icon"] if rep["id"] == "greetings" else f"assets/icons/topic_{i:02d}.png"
            new_topics.append(t)
    print(f"합친 토픽 폴더 18개 생성 (사진·음원 복사)")

    # ── 아이콘·제목 음원 재정렬 ─────────────────────────────────────────
    icon_tmp = os.path.join(OUTSIDE, "_tmp_icons_72")
    title_tmp = os.path.join(OUTSIDE, "_tmp_title_72")
    for d in (icon_tmp, title_tmp):
        if os.path.isdir(d):
            shutil.rmtree(d)
        os.makedirs(d)
    merge_ids = {m["id"] for m in MERGES}
    title_jobs = []
    for i, (kind, obj, rep) in enumerate(new_list, 1):
        if kind == "merge":
            src_icon = os.path.join(ICON_DIR, os.path.basename(rep["icon"]))
            shutil.copy2(src_icon, os.path.join(icon_tmp, f"topic_{i:02d}.png"))
            title_jobs.append((i, obj["title_en"]))
        else:
            if rep["id"] == "greetings":
                shutil.copy2(os.path.join(ICON_DIR, "topic_greetings.png"),
                             os.path.join(icon_tmp, "topic_greetings.png"))
                shutil.copy2(os.path.join(TITLE_DIR, f"{rep['num']:02d}.mp3"),
                             os.path.join(title_tmp, f"{i:02d}.mp3"))
            else:
                src_icon = os.path.join(ICON_DIR, f"topic_{rep['num']:02d}.png")
                shutil.copy2(src_icon, os.path.join(icon_tmp, f"topic_{i:02d}.png"))
                shutil.copy2(os.path.join(TITLE_DIR, f"{rep['num']:02d}.mp3"),
                             os.path.join(title_tmp, f"{i:02d}.mp3"))
    print("아이콘·기존 제목 음원 새 번호로 복사 완료")

    # 합친 토픽 제목 음원 새로 생성
    for num, title in title_jobs:
        out = os.path.join(title_tmp, f"{num:02d}.mp3")
        subprocess.run(["python3", "-m", "edge_tts", "--voice", VOICE, f"--rate={RATE}",
                        "--text", title, "--write-media", out], check=True)
    print(f"합친 토픽 제목 음원 {len(title_jobs)}개 생성")

    # 교체
    old_icons = os.path.join(OUTSIDE, "_old_icons_72")
    old_titles = os.path.join(OUTSIDE, "_old_title_72")
    shutil.move(ICON_DIR, old_icons)
    shutil.move(TITLE_DIR, old_titles)
    shutil.move(icon_tmp, ICON_DIR)
    shutil.move(title_tmp, TITLE_DIR)
    print(f"예전 아이콘 폴더 {old_icons}, 예선 제목 음원 {old_titles} 로 이동")

    # ── JSON 쓰기 ───────────────────────────────────────────────────────
    for fn in os.listdir(TOPIC_DIR):
        if fn.endswith(".json"):
            os.remove(os.path.join(TOPIC_DIR, fn))
    for t in new_topics:
        with open(os.path.join(TOPIC_DIR, f"{t['num']:02d}_{t['id']}.json"), "w",
                  encoding="utf-8") as f:
            json.dump(t, f, ensure_ascii=False, indent=2)
    meta = {k: v for k, v in data.items() if k != "topics"}
    meta["version"] = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    meta["app"] = "영어회화"
    meta["topics"] = new_topics
    with open(os.path.join(DATA, "topics.json"), "w", encoding="utf-8") as f:
        json.dump(meta, f, ensure_ascii=False, indent=1)
    with open(os.path.join(DATA, "pilot_data.js"), "w", encoding="utf-8") as f:
        f.write("window.CONV_DATA = ")
        json.dump(meta, f, ensure_ascii=False)
        f.write(";\n")
    print(f"토픽 JSON {len(new_topics)}개 + topics.json + pilot_data.js 작성")

    # 빠진 토픽 폴더 제거(백업 완료 후)
    for rid in removed_ids:
        if rid in merge_ids:
            continue
        for base in (IMG_DIR, AUDIO_DIR):
            p = os.path.join(base, rid)
            if os.path.isdir(p):
                shutil.rmtree(p)
    print("합쳐진 예전 토픽 폴더 삭제 (백업은 work/_bk_72merge)")


if __name__ == "__main__":
    main()
