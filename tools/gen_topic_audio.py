#!/usr/bin/env python3
"""토픽 03~05 문장 음원 30개씩 생성 (edge-tts, en-US-AriaNeural, rate -8%).

문장은 tools/prompts/{nn}_{id}.json 이 원본. 이미 있고 해시가 같으면 건너뛴다.
사용: python3 tools/gen_topic_audio.py airport customs directions [--force]
"""
import argparse
import asyncio
import glob
import hashlib
import json
import os
import sys

import edge_tts

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROMPT_DIR = os.path.join(ROOT, "tools", "prompts")
AUDIO_DIR = os.path.join(ROOT, "assets", "audio")
MANIFEST = os.path.join(ROOT, "tools", "audio_manifest.json")
VOICE = "en-US-AriaNeural"
RATE = "-8%"
PITCH = "+0Hz"


def text_hash(text):
    return hashlib.sha1((VOICE + RATE + PITCH + text).encode("utf-8")).hexdigest()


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
    with open(MANIFEST, encoding="utf-8") as f:
        manifest = json.load(f)
    sem = asyncio.Semaphore(3)
    jobs = []
    for tid in args.topics:
        spec_path = glob.glob(os.path.join(PROMPT_DIR, f"*_{tid}.json"))[0]
        with open(spec_path, encoding="utf-8") as f:
            spec = json.load(f)
        outdir = os.path.join(AUDIO_DIR, tid)
        os.makedirs(outdir, exist_ok=True)
        for s in spec["sentences"]:
            path = os.path.join(outdir, f"{s['idx']:02d}.mp3")
            key = f"{tid}/{s['idx']:02d}"
            h = text_hash(s["en"])
            if not args.force and os.path.exists(path) and manifest.get(key, {}).get("hash") == h:
                continue
            jobs.append((key, s["en"], path, h))

    print(f"생성할 음원 {len(jobs)}개")
    results = []
    for key, text, path, h in jobs:
        results.append((key, text, path, h, await synth(text, path, sem)))

    ok = 0
    for key, text, path, h, success in results:
        if success:
            ok += 1
            manifest[key] = {"hash": h, "text": text, "bytes": os.path.getsize(path)}
        else:
            print("실패:", key, text)
    with open(MANIFEST, "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=1, sort_keys=True)
    print(f"완료 {ok}/{len(results)}")
    return 0 if ok == len(results) else 1


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("topics", nargs="+")
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args()
    sys.exit(asyncio.run(main_async(args)))
