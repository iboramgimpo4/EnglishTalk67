#!/usr/bin/env python3
"""토픽 greetings(첫만남 & 자기소개) 사진 30장 + 아이콘 1장 생성.

- 사진: assets/img/greetings/NN.jpg (1536x1024 JPEG q90 progressive)
- 아이콘: assets/icons/topic_greetings.png (384x384 256색 팔레트 PNG)
공용 파일(index.html, topics.json, pilot_data.js, images.js)은 건드리지 않는다.
"""
import argparse
import json
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SPEC = os.path.join(ROOT, "tools", "prompts", "00_greetings.json")
GEN_DIR = os.path.join(ROOT, "assets", "_gen", "greetings")
IMG_DIR = os.path.join(ROOT, "assets", "img", "greetings")
ICON = os.path.join(ROOT, "assets", "icons", "topic_greetings.png")
TARGET = (1536, 1024)
WORKERS = 6
RETRIES = 3


def run_images(prompt, out_rel):
    ws_rel = os.path.relpath(os.path.join(ROOT, out_rel), "/workspace")
    for attempt in range(1, RETRIES + 1):
        p = subprocess.run(["images", prompt, "--out", ws_rel], cwd="/workspace",
                           capture_output=True, text=True, timeout=280)
        ok = False
        try:
            ok = bool(json.loads(p.stdout.strip().splitlines()[-1]).get("ok"))
        except Exception:  # noqa: BLE001
            ok = False
        path = os.path.join("/workspace", ws_rel)
        if ok and os.path.exists(path) and os.path.getsize(path) > 50_000:
            return path
        print(f"    retry {attempt}/{RETRIES} {os.path.basename(out_rel)}: "
              f"{p.stdout.strip()[:140]} {p.stderr.strip()[:140]}", flush=True)
    return None


def to_jpeg(src, dst, quality=90):
    im = Image.open(src).convert("RGB")
    if im.size != TARGET:
        tw, th = TARGET
        sw, sh = im.size
        scale = max(tw / sw, th / sh)
        im = im.resize((max(tw, int(sw * scale + 0.5)), max(th, int(sh * scale + 0.5))), Image.LANCZOS)
        left = (im.width - tw) // 2
        top = (im.height - th) // 2
        im = im.crop((left, top, left + tw, top + th))
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    im.save(dst, "JPEG", quality=quality, progressive=True, optimize=True)
    kb = os.path.getsize(dst) / 1024
    for q in (85, 80, 75):
        if kb <= 420:
            break
        im.save(dst, "JPEG", quality=q, progressive=True, optimize=True)
        kb = os.path.getsize(dst) / 1024
    if kb < 110:
        im.save(dst, "JPEG", quality=95, progressive=True, optimize=True)
        kb = os.path.getsize(dst) / 1024
    return kb


def to_icon(src, dst):
    im = Image.open(src).convert("RGB")
    s = min(im.size)
    left = (im.width - s) // 2
    top = (im.height - s) // 2
    im = im.crop((left, top, left + s, top + s)).resize((384, 384), Image.LANCZOS)
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    im.quantize(colors=256, method=Image.MEDIANCUT, dither=Image.FLOYDSTEINBERG).save(dst, "PNG", optimize=True)
    return os.path.getsize(dst) / 1024


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", help="문장 번호 예: 1,5,7")
    ap.add_argument("--icon-only", action="store_true")
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args()
    only = {int(x) for x in args.only.split(",")} if args.only else None

    with open(SPEC, encoding="utf-8") as f:
        spec = json.load(f)
    os.makedirs(GEN_DIR, exist_ok=True)

    jobs = []
    if not args.icon_only:
        for s in spec["sentences"]:
            if only and s["idx"] not in only:
                continue
            dst = os.path.join(IMG_DIR, f"{s['idx']:02d}.jpg")
            if os.path.exists(dst) and not args.force:
                continue
            src = os.path.join(GEN_DIR, f"{s['idx']:02d}.png")
            prompt = f"{spec['style']} Scene: {s['img_prompt']}"
            jobs.append((s["idx"], prompt, src, dst))

    def work(job):
        idx, prompt, src, dst = job
        path = src if os.path.exists(src) else run_images(prompt, os.path.relpath(src, ROOT))
        if not path:
            print(f"  FAILED {idx:02d}", flush=True)
            return False
        kb = to_jpeg(path, dst)
        print(f"  ok {idx:02d} {kb:.0f}KB", flush=True)
        return True

    ok = 0
    if jobs:
        print(f"사진 {len(jobs)}장 생성 (workers={WORKERS})", flush=True)
        with ThreadPoolExecutor(max_workers=WORKERS) as ex:
            ok = sum(1 for r in ex.map(work, jobs) if r)
        print(f"사진 완료 {ok}/{len(jobs)}", flush=True)

    iok = 0
    if args.only is None or args.icon_only:
        if args.force or not os.path.exists(ICON):
            print("아이콘 생성", flush=True)
            src = os.path.join(GEN_DIR, "icon.png")
            path = src if os.path.exists(src) else run_images(spec["icon_prompt"], os.path.relpath(src, ROOT))
            if path:
                kb = to_icon(path, ICON)
                iok = 1
                print(f"  ok icon {kb:.0f}KB", flush=True)
            else:
                print("  FAILED icon", flush=True)

    return 0 if (not jobs or ok == len(jobs)) and ((args.only is not None and not args.icon_only) or iok == 1 or os.path.exists(ICON)) else 1


if __name__ == "__main__":
    sys.exit(main())
