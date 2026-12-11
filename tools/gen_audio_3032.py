#!/usr/bin/env python3
"""토픽 30~32 문장 음원 30개씩 생성 (edge-tts, en-US-AriaNeural, rate -8%).

공용 audio_manifest.json 은 다른 작업과 겹치지 않도록 건드리지 않는다.
사용: python3 tools/gen_audio_3032.py [--force]
"""
import argparse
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
TOPICS = ["dessert", "firstday", "inclass"]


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


async def main_async(args):
    sem = asyncio.Semaphore(3)
    jobs = []
    for tid in TOPICS:
        spec_path = glob.glob(os.path.join(PROMPT_DIR, f"*_{tid}.json"))[0]
        with open(spec_path, encoding="utf-8") as f:
            spec = json.load(f)
        outdir = os.path.join(AUDIO_DIR, tid)
        os.makedirs(outdir, exist_ok=True)
        for s in spec["sentences"]:
            path = os.path.join(outdir, f"{s['idx']:02d}.mp3")
            if not args.force and os.path.exists(path) and os.path.getsize(path) > 2000:
                continue
            jobs.append((f"{tid}/{s['idx']:02d}", s["en"], path))

    print(f"생성할 음원 {len(jobs)}개", flush=True)
    results = []
    for key, text, path in jobs:
        results.append((key, path, await synth(text, path, sem)))

    ok = 0
    for key, path, success in results:
        if success:
            ok += 1
        else:
            print("실패:", key, flush=True)
    print(f"완료 {ok}/{len(results)}")
    return 0 if ok == len(results) else 1


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args()
    sys.exit(asyncio.run(main_async(args)))
