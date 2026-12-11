#!/usr/bin/env python3
"""토픽 78~80 JSON 생성 — tools/prompts/{nn}_{id}.json 원본에서 data/topics/{nn}_{id}.json 으로.

공용 파일(topics.json, pilot_data.js, images.js, audio_manifest.json)은 건드리지 않는다.
메타(emoji/category/color/ink)는 data/topics.json 의 해당 번호에서 그대로 읽어 맞춘다.
사용: python3 tools/build_topic_78_80.py
"""
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROMPT_DIR = os.path.join(ROOT, "tools", "prompts")
OUT_DIR = os.path.join(ROOT, "data", "topics")
TOPICS = os.path.join(ROOT, "data", "topics.json")

FILES = ["78_baseball.json", "79_basketball.json", "80_swimming.json"]


def main():
    with open(TOPICS, encoding="utf-8") as f:
        listing = json.load(f)
    metas = {t["num"]: t for t in listing["topics"]} if isinstance(listing, dict) else {t["num"]: t for t in listing}

    for name in FILES:
        with open(os.path.join(PROMPT_DIR, name), encoding="utf-8") as f:
            spec = json.load(f)
        num, tid = spec["num"], spec["id"]
        sents = spec["sentences"]
        assert len(sents) == 30, (tid, len(sents))
        assert [s["idx"] for s in sents] == list(range(1, 31)), tid
        m = metas[num]
        assert m["id"] == tid, (num, tid, m["id"])
        assert spec["title_ko"] == m["title_ko"], (tid, spec["title_ko"], m["title_ko"])
        assert spec["title_en"] == m["title_en"], (tid, spec["title_en"], m["title_en"])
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
            "sentence_count": 30,
            "sentences": [
                {"idx": s["idx"], "img": f"{s['idx']:02d}.jpg", "en": s["en"], "ko": s["ko"]}
                for s in sents
            ],
        }
        path = os.path.join(OUT_DIR, f"{num:02d}_{tid}.json")
        with open(path, "w", encoding="utf-8") as f:
            json.dump(out, f, ensure_ascii=False, indent=1)
            f.write("\n")
        print("wrote", os.path.relpath(path, ROOT))


if __name__ == "__main__":
    main()
