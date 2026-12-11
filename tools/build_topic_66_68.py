#!/usr/bin/env python3
"""66~68 토픽 JSON을 tools/prompts/66_refuse.json 등 스펙에서 만든다.

emoji/category/color/ink 는 data/topics.json 의 기존 자리표시 값에서 그대로 가져와
merge_topics.py 가 돌 때 카드가 기존 디자인과 같게 유지되도록 한다.
공용 topics.json / pilot_data.js / images.js / tools/audio_manifest.json 은 쓰지 않는다(읽기만).
"""
import glob
import json
import os

BASE = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
SPECS = ["66_refuse", "67_opinion", "68_feelings"]

meta = {}
with open(os.path.join(BASE, "data", "topics.json"), encoding="utf-8") as f:
    for t in json.load(f)["topics"]:
        meta[t["num"]] = t

for name in SPECS:
    with open(os.path.join(BASE, "tools", "prompts", name + ".json"), encoding="utf-8") as f:
        spec = json.load(f)
    num, tid = spec["num"], spec["id"]
    m = meta[num]
    out = {
        "num": num,
        "id": tid,
        "title_ko": spec["title_ko"],
        "title_en": spec["title_en"],
        "emoji": m["emoji"],
        "category": m["category"],
        "color": m["color"],
        "ink": m["ink"],
        "active": True,
        "icon": f"assets/icons/topic_{num:02d}.png",
        "img_dir": f"assets/img/{tid}",
        "audio_dir": f"assets/audio/{tid}",
        "sentence_count": len(spec["sentences"]),
        "sentences": [
            {"idx": s["idx"], "img": f"{s['idx']:02d}.jpg", "en": s["en"], "ko": s["ko"]}
            for s in spec["sentences"]
        ],
    }
    path = os.path.join(BASE, "data", "topics", f"{num:02d}_{tid}.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print(path, out["sentence_count"], out["title_ko"])

# 문장 중복 점검: 기존 토픽과 같은 영어 문장이 있는지
seen = {}
for p in sorted(glob.glob(os.path.join(BASE, "data", "topics", "*.json"))):
    t = json.load(open(p, encoding="utf-8"))
    for s in t["sentences"]:
        seen.setdefault(s["en"].strip().lower(), []).append(f"{t['id']}/{s['idx']:02d}")
dups = {k: v for k, v in seen.items() if len(v) > 1}
print("중복 문장:", len(dups))
for k, v in list(dups.items())[:20]:
    print("  ", k, v)
