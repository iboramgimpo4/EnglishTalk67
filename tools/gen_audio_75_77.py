#!/usr/bin/env python3
"""토픽 75~77 문장 음원 90개 생성 (edge-tts, en-US-AriaNeural, rate -8%).

공용 tools/audio_manifest.json 은 건드리지 않는다(다른 병렬 작업과 충돌 방지).
이미 있고 2KB 넘는 파일은 건너뛴다.
사용: python3 tools/gen_audio_75_77.py [--force]
"""
import asyncio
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
FILES = ["75_airquality.json", "76_sportsgame.json", "77_soccer.json"]


async def synth(text, path, sem, retries=6):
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


async def main_async(force):
    sem = asyncio.Semaphore(3)
    jobs = []
    for name in FILES:
        with open(os.path.join(PROMPT_DIR, name), encoding="utf-8") as f:
            spec = json.load(f)
        tid = spec["id"]
        outdir = os.path.join(AUDIO_DIR, tid)
        os.makedirs(outdir, exist_ok=True)
        for s in spec["sentences"]:
            path = os.path.join(outdir, f"{s['idx']:02d}.mp3")
            if not force and os.path.exists(path) and os.path.getsize(path) > 2000:
                continue
            jobs.append((f"{tid}/{s['idx']:02d}", s["en"], path))

    print(f"생성할 음원 {len(jobs)}개")
    results = []
    for key, text, path in jobs:
        results.append((key, text, path, await synth(text, path, sem)))
    ok = sum(1 for r in results if r[3])
    for key, text, path, good in results:
        if not good:
            print("실패:", key, text)
        else:
            print(f"  ok {key} {os.path.getsize(path)/1024:.0f}KB", flush=True)
    print(f"완료 {ok}/{len(results)}")
    return 0 if ok == len(results) else 1


if __name__ == "__main__":
    sys.exit(asyncio.run(main_async("--force" in sys.argv)))
