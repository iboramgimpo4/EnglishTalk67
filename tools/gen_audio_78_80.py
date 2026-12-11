#!/usr/bin/env python3
"""78~80 토픽 문장 음원 30개씩 생성 (edge-tts, en-US-AriaNeural, rate -8%).

공용 tools/audio_manifest.json 은 건드리지 않는다(다른 작업과 충돌 방지).
문장 원본은 tools/prompts/{nn}_{id}.json. 이미 있고 2KB 넘으면 건너뛴다.
사용: python3 tools/gen_audio_78_80.py baseball basketball swimming
"""
import asyncio
import glob
import json
import os
import sys

import edge_tts

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROMPT_DIR = os.path.join(ROOT, "tools", "prompts")
AUDIO_DIR = os.path.join(ROOT, "assets", "audio")
VOICE = "en-US-AriaNeural"
RATE = "-8%"
PITCH = "+0Hz"


async def synth(text, path, sem, retries=5):
    async with sem:
        for attempt in range(1, retries + 1):
            try:
                comm = edge_tts.Communicate(text, VOICE, rate=RATE, pitch=PITCH)
                tmp = path + ".part"
                await comm.save(tmp)
                if os.path.getsize(tmp) < 2000:
                    raise RuntimeError("too small: %d" % os.path.getsize(tmp))
                os.replace(tmp, path)
                return True
            except Exception as e:  # noqa: BLE001
                print(f"  retry {attempt}/{retries} {os.path.basename(path)}: {e}", flush=True)
                await asyncio.sleep(1.5 * attempt)
        return False


async def main_async(topics):
    sem = asyncio.Semaphore(3)
    results = []
    for tid in topics:
        spec_path = glob.glob(os.path.join(PROMPT_DIR, f"*_{tid}.json"))[0]
        with open(spec_path, encoding="utf-8") as f:
            spec = json.load(f)
        outdir = os.path.join(AUDIO_DIR, tid)
        os.makedirs(outdir, exist_ok=True)
        for s in spec["sentences"]:
            path = os.path.join(outdir, f"{s['idx']:02d}.mp3")
            if os.path.exists(path) and os.path.getsize(path) > 2000:
                continue
            results.append((tid, s["idx"], s["en"], path, await synth(s["en"], path, sem)))

    ok = sum(1 for r in results if r[4])
    for tid, idx, text, path, success in results:
        if not success:
            print("실패:", tid, idx, text)
    print(f"음원 완료 {ok}/{len(results)}")


if __name__ == "__main__":
    asyncio.run(main_async(sys.argv[1:]))
