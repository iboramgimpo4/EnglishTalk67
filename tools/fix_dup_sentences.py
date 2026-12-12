#!/usr/bin/env python3
"""통합 후 남은 '완전 동일 문장' 중복 12쌍 정리 (2026-12-12).

한 곳에만 문장을 남기고, 나머지는 그 자리 사진 장면에 맞는 다른 문장으로 바꾼 뒤
음원을 edge-tts(en-US-AriaNeural, -8%)로 새로 만든다. 사진은 그대로 둔다
(장면을 직접 보고 문장을 맞췄다).

사용: python3 tools/fix_dup_sentences.py --check   (무엇이 바뀌는지만)
      python3 tools/fix_dup_sentences.py           (실행)
"""
import asyncio
import json
import os
import sys

import edge_tts

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data")
TOPIC_DIR = os.path.join(DATA, "topics")
AUDIO_DIR = os.path.join(ROOT, "assets", "audio")
VOICE = "en-US-AriaNeural"
RATE = "-8%"

# (토픽 id, 문장 idx, 새 영어, 새 한국어, 남겨 둔 쪽 메모)
CHANGES = [
    ("firstday", 8, "Are you in this class too?", "너도 이 반이야?", "friends #02 에서 'What's your name?' 유지"),
    ("firstday", 17, "Could you tell me where my classroom is?", "제 교실이 어디인지 알려 주시겠어요?",
     "sightseeing #19 에서 'Where is the restroom?' 유지"),
    ("directions", 19, "Is the cathedral near here?", "성당이 이 근처에 있나요?",
     "firstday #22 에서 'Could you say that again, please?' 유지(손을 귀에 대는 사진)"),
    ("pe", 29, "Let's run that drill again.", "그 연습 동작 다시 해 보자.",
     "groupproject #24 에서 'Let's practice one more time.' 유지"),
    ("library", 25, "Can you recommend a good novel?", "재미있는 소설 좀 추천해 주시겠어요?",
     "orderingfood #02 에서 'What do you recommend?' 유지"),
    ("library", 30, "Thanks, I'll bring these back next week.", "감사합니다, 다음 주에 반납할게요.",
     "directions #28 에서 'Thank you for your help.' 유지"),
    ("taxi", 24, "Do you accept cards?", "카드도 받으시나요?",
     "office #12 에서 'Can I pay by card?' 유지(카드 단말기 사진)"),
    ("directions", 2, "Is this the subway entrance?", "여기가 지하철 입구인가요?",
     "publictransit #01 에서 'Where is the nearest subway station?' 유지"),
    ("taxi", 4, "What's this area called?", "이 동네는 뭐라고 불러요?",
     "directions #04 에서 'Is it far from here?' 유지(긴 길을 바라보는 사진)"),
    ("directions", 24, "Is this the right building?", "이 건물이 맞나요?",
     "sightseeing #04 에서 'Where is the entrance?' 유지(입구 안내 사진)"),
    ("eyedoctor", 28, "Will my eyesight get worse?", "시력이 더 나빠질까요?",
     "hospitaler #10 에서 'Is it serious?' 유지"),
    ("favor", 23, "Mind if I sit here with you?", "여기 같이 앉아도 될까요?",
     "ballsports #22 에서 'Can I join your game?' 유지"),
]


async def synth(text, path):
    for attempt in range(1, 6):
        try:
            tmp = path + ".part"
            await edge_tts.Communicate(text, VOICE, rate=RATE).save(tmp)
            if os.path.getsize(tmp) < 2000:
                raise RuntimeError("too small")
            os.replace(tmp, path)
            return
        except Exception as e:  # noqa: BLE001
            print(f"  재시도 {attempt}: {e}")
            await asyncio.sleep(1.5 * attempt)
    raise SystemExit(f"음원 생성 실패: {path}")


def main():
    check = "--check" in sys.argv
    with open(os.path.join(DATA, "topics.json"), encoding="utf-8") as f:
        data = json.load(f)
    by_id = {t["id"]: t for t in data["topics"]}
    jobs = []
    for tid, idx, en, ko, note in CHANGES:
        t = by_id[tid]
        s = next(x for x in t["sentences"] if x["idx"] == idx)
        print(f"{t['num']:02d} {tid} #{idx:02d}: {s['en']!r}\n    → {en!r}  ({note})")
        jobs.append((t, s, en, ko, tid, idx))
    if check:
        return

    for t, s, en, ko, tid, idx in jobs:
        s["en"], s["ko"] = en, ko
        jp = os.path.join(TOPIC_DIR, f"{t['num']:02d}_{tid}.json")
        with open(jp, "w", encoding="utf-8") as f:
            json.dump(t, f, ensure_ascii=False, indent=2)
    with open(os.path.join(DATA, "topics.json"), "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
    with open(os.path.join(DATA, "pilot_data.js"), "w", encoding="utf-8") as f:
        f.write("window.CONV_DATA = ")
        json.dump(data, f, ensure_ascii=False)
        f.write(";\n")

    async def run():
        for t, s, en, ko, tid, idx in jobs:
            path = os.path.join(AUDIO_DIR, tid, f"{idx:02d}.mp3")
            await synth(en, path)
            print(f"  음원: {path}")
    asyncio.run(run())
    print(f"문장 {len(jobs)}개 교체 + 음원 재생성 완료")


if __name__ == "__main__":
    main()
