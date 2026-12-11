#!/usr/bin/env python3
"""토픽 75~77 JSON 생성 — tools/prompts/{nn}_{id}.json 원본에서 data/topics/{nn}_{id}.json 으로.

공용 파일(topics.json, pilot_data.js, images.js, audio_manifest.json)은 건드리지 않는다.
사용: python3 tools/build_topic_75_77.py
"""
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROMPT_DIR = os.path.join(ROOT, "tools", "prompts")
OUT_DIR = os.path.join(ROOT, "data", "topics")

FILES = ["75_airquality.json", "76_sportsgame.json", "77_soccer.json"]
# topics.json 의 해당 번호 메타 (그대로 사용)
META = {
    75: {"emoji": "😷", "category": "날씨", "color": "#DCFCE7", "ink": "#15803D"},
    76: {"emoji": "🏟️", "category": "스포츠", "color": "#FCE7F3", "ink": "#BE185D"},
    77: {"emoji": "⚽", "category": "스포츠", "color": "#EDE9FE", "ink": "#6D28D9"},
}


def main():
    for name in FILES:
        with open(os.path.join(PROMPT_DIR, name), encoding="utf-8") as f:
            spec = json.load(f)
        num, tid = spec["num"], spec["id"]
        sents = spec["sentences"]
        assert len(sents) == 30, (tid, len(sents))
        assert [s["idx"] for s in sents] == list(range(1, 31)), tid
        meta = META[num]
        out = {
            "num": num,
            "id": tid,
            "title_ko": spec["title_ko"],
            "title_en": spec["title_en"],
            "emoji": meta["emoji"],
            "category": meta["category"],
            "color": meta["color"],
            "ink": meta["ink"],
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
