#!/usr/bin/env python3
"""파일럿 2개 토픽(주요 30개국, 호텔에서) 문장 60개 + 정답/오답 음성을 edge-tts로 만든다.

pilot_spec.json 이 유일한 원본이다. 문장이 바뀌면 이 스크립트를 다시 돌리면
바뀐 문장만 새로 만들고 나머지는 건너뛴다(force 옵션으로 전부 다시 만들 수 있음).

사용:
  python3 tools/gen_audio.py                 # 없는 파일 + 문장이 바뀐 파일만 생성
  python3 tools/gen_audio.py --force         # 전부 다시 생성
  python3 tools/gen_audio.py --only countries 1,6,10   # 특정 문장만 다시 생성
"""
import argparse
import asyncio
import hashlib
import json
import os
import sys

import edge_tts

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SPEC = os.path.join(ROOT, "pilot_spec.json")
MANIFEST = os.path.join(ROOT, "tools", "audio_manifest.json")

VOICE = "en-US-AriaNeural"
RATE = "-8%"
PITCH = "+0Hz"


def load_manifest():
    if os.path.exists(MANIFEST):
        with open(MANIFEST, encoding="utf-8") as f:
            return json.load(f)
    return {}


def save_manifest(m):
    with open(MANIFEST, "w", encoding="utf-8") as f:
        json.dump(m, f, ensure_ascii=False, indent=1, sort_keys=True)


def text_hash(text):
    return hashlib.sha1((VOICE + RATE + PITCH + text).encode("utf-8")).hexdigest()


async def synth(text, path, sem, retries=4):
    async with sem:
        for attempt in range(1, retries + 1):
            try:
                comm = edge_tts.Communicate(text, VOICE, rate=RATE, pitch=PITCH)
                tmp = path + ".part"
                await comm.save(tmp)
                if os.path.getsize(tmp) < 1200:
                    raise RuntimeError("too small: %d bytes" % os.path.getsize(tmp))
                os.replace(tmp, path)
                return True
            except Exception as e:  # noqa: BLE001
                print(f"  retry {attempt}/{retries} {os.path.basename(path)}: {e}", flush=True)
                await asyncio.sleep(1.5 * attempt)
        return False


async def main_async(args):
    with open(SPEC, encoding="utf-8") as f:
        spec = json.load(f)
    manifest = load_manifest()
    sem = asyncio.Semaphore(4)
    jobs = []

    only = None
    if args.only:
        t, nums = args.only.split(" ", 1)
        only = (t, {int(x) for x in nums.split(",") if x.strip()})

    for topic in spec["pilot_topics"]:
        tid = topic["id"]
        outdir = os.path.join(ROOT, "assets", "audio", tid)
        os.makedirs(outdir, exist_ok=True)
        for s in topic["sentences"]:
            if only and (only[0] != tid or s["idx"] not in only[1]):
                continue
            path = os.path.join(outdir, f"{s['idx']:02d}.mp3")
            key = f"{tid}/{s['idx']:02d}"
            h = text_hash(s["en"])
            if not args.force and os.path.exists(path) and manifest.get(key, {}).get("hash") == h:
                continue
            jobs.append((key, s["en"], path, h))

    # 정답/오답 음성
    sfx = [
        ("sfx_yes", "Yes!", "en-US-JennyNeural", "+8%"),
        ("sfx_no", "Oops! Try again.", "en-US-JennyNeural", "+0%"),
        ("sfx_great", "Great job!", "en-US-JennyNeural", "+8%"),
        ("sfx_finish", "Well done! You finished all thirty sentences.", "en-US-JennyNeural", "+0%"),
    ]
    for key, text, voice, rate in sfx:
        path = os.path.join(ROOT, "assets", "audio", key + ".mp3")
        h = text_hash(text + voice + rate)
        if args.force or not os.path.exists(path) or manifest.get(key, {}).get("hash") != h:
            jobs.append((key, text, path, h, voice, rate))

    if not jobs:
        print("모든 음원이 최신입니다.")
        return 0

    print(f"생성할 음원 {len(jobs)}개")
    results = []
    for job in jobs:
        if len(job) == 4:
            key, text, path, h = job
            results.append((key, text, path, h, await synth(text, path, sem)))
        else:
            key, text, path, h, voice, rate = job
            # sfx는 목소리가 달라 별도 처리
            async with sem:
                ok = False
                for attempt in range(1, 5):
                    try:
                        comm = edge_tts.Communicate(text, voice, rate=rate)
                        tmp = path + ".part"
                        await comm.save(tmp)
                        os.replace(tmp, path)
                        ok = True
                        break
                    except Exception as e:  # noqa: BLE001
                        print(f"  retry {attempt} {key}: {e}", flush=True)
                        await asyncio.sleep(1.5 * attempt)
            results.append((key, text, path, h, ok))

    ok = 0
    for key, text, path, h, success in results:
        if success:
            ok += 1
            manifest[key] = {
                "hash": h,
                "text": text,
                "bytes": os.path.getsize(path),
            }
        else:
            print("실패:", key, text)
    save_manifest(manifest)
    print(f"완료 {ok}/{len(results)}")
    return 0 if ok == len(results) else 1


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--only", help='예: "countries 1,6,10"')
    args = ap.parse_args()
    sys.exit(asyncio.run(main_async(args)))


if __name__ == "__main__":
    main()
