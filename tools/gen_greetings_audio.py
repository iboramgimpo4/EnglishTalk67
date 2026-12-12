#!/usr/bin/env python3
"""greetings 토픽 문장 음원 30개 + 토픽 제목 음원 1개 (edge-tts, en-US-AriaNeural, -8%).

- assets/audio/greetings/NN.mp3
- assets/audio/topics/greetings.mp3
공용 매니페스트(tools/audio_manifest.json)는 건드리지 않고 tmp/ 에 따로 기록한다.
"""
import asyncio
import hashlib
import json
import os
import sys

import edge_tts

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SPEC = os.path.join(ROOT, "tools", "prompts", "00_greetings.json")
AUDIO_DIR = os.path.join(ROOT, "assets", "audio", "greetings")
TITLE_PATH = os.path.join(ROOT, "assets", "audio", "topics", "greetings.mp3")
MANIFEST = os.path.join(ROOT, "tmp", "audio_manifest_greetings.json")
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


async def main_async():
    with open(SPEC, encoding="utf-8") as f:
        spec = json.load(f)
    manifest = json.load(open(MANIFEST, encoding="utf-8")) if os.path.exists(MANIFEST) else {}
    os.makedirs(AUDIO_DIR, exist_ok=True)
    os.makedirs(os.path.dirname(TITLE_PATH), exist_ok=True)
    sem = asyncio.Semaphore(4)

    jobs = []
    for s in spec["sentences"]:
        path = os.path.join(AUDIO_DIR, f"{s['idx']:02d}.mp3")
        key = f"greetings/{s['idx']:02d}"
        h = text_hash(s["en"])
        if os.path.exists(path) and manifest.get(key, {}).get("hash") == h and os.path.getsize(path) > 2000:
            continue
        jobs.append((key, s["en"], path, h))
    # 토픽 제목 음원
    key = "topics/greetings"
    h = text_hash(spec["title_en"])
    if not (os.path.exists(TITLE_PATH) and manifest.get(key, {}).get("hash") == h and os.path.getsize(TITLE_PATH) > 2000):
        jobs.append((key, spec["title_en"], TITLE_PATH, h))

    print(f"생성할 음원 {len(jobs)}개", flush=True)
    results = []
    for key, text, path, h in jobs:
        results.append((key, text, path, h, await synth(text, path, sem)))

    ok = 0
    for key, text, path, h, success in results:
        if success:
            ok += 1
            manifest[key] = {"hash": h, "text": text, "bytes": os.path.getsize(path)}
        else:
            print("실패:", key, text, flush=True)
    with open(MANIFEST, "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=1, sort_keys=True)
    print(f"완료 {ok}/{len(results)}", flush=True)
    return 0 if ok == len(results) else 1


if __name__ == "__main__":
    sys.exit(asyncio.run(main_async()))
