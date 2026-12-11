#!/usr/bin/env python3
"""토픽 03~05 사진 30장 + 아이콘 1장 생성.

prompts/{nn}_{id}.json 의 img_prompt 를 style 과 합쳐 images CLI 로 생성하고,
assets/_gen/{id}/ 에 PNG 로 받은 뒤 1536x1024 JPEG(quality 90, progressive)로
재인코딩해 assets/img/{id}/NN.jpg 에 저장한다. 아이콘은 1024x1024 PNG.

사용:
  python3 tools/gen_topic_images.py airport
  python3 tools/gen_topic_images.py airport customs directions
  python3 tools/gen_topic_images.py airport --only 1,5,7
  python3 tools/gen_topic_images.py airport --icon-only
"""
import argparse
import glob
import json
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROMPT_DIR = os.path.join(ROOT, "tools", "prompts")
GEN_DIR = os.path.join(ROOT, "assets", "_gen")
IMG_DIR = os.path.join(ROOT, "assets", "img")
ICON_DIR = os.path.join(ROOT, "assets", "icons")
TARGET = (1536, 1024)
WORKERS = 5
RETRIES = 3


def find_spec(topic_id):
    hits = glob.glob(os.path.join(PROMPT_DIR, f"*_{topic_id}.json"))
    if not hits:
        raise SystemExit(f"no prompt spec for {topic_id}")
    with open(hits[0], encoding="utf-8") as f:
        return json.load(f)


def run_images(prompt, out_rel):
    """images CLI. out path is relative to the workspace root (/workspace)."""
    ws_rel = os.path.relpath(os.path.join(ROOT, out_rel), "/workspace")
    for attempt in range(1, RETRIES + 1):
        p = subprocess.run(
            ["images", prompt, "--out", ws_rel],
            cwd="/workspace", capture_output=True, text=True, timeout=240,
        )
        ok = False
        try:
            res = json.loads(p.stdout.strip().splitlines()[-1])
            ok = bool(res.get("ok"))
        except Exception:  # noqa: BLE001
            ok = False
        path = os.path.join("/workspace", ws_rel)
        if ok and os.path.exists(path) and os.path.getsize(path) > 50_000:
            return path
        print(f"    retry {attempt}/{RETRIES} {os.path.basename(out_rel)}: {p.stdout.strip()[:160]} {p.stderr.strip()[:160]}", flush=True)
    return None


def to_jpeg(src, dst, quality=90):
    im = Image.open(src).convert("RGB")
    if im.size != TARGET:
        # cover-resize then center crop to keep aspect 3:2 without stretching
        tw, th = TARGET
        sw, sh = im.size
        scale = max(tw / sw, th / sh)
        im = im.resize((max(tw, int(sw * scale + 0.5)), max(th, int(sh * scale + 0.5))), Image.LANCZOS)
        left = (im.width - tw) // 2
        top = (im.height - th) // 2
        im = im.crop((left, top, left + tw, top + th))
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    im.save(dst, "JPEG", quality=quality, progressive=True, optimize=True)
    # 150~400KB 목표로 품질 미세 조정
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
    im = im.crop((left, top, left + s, top + s)).resize((1024, 1024), Image.LANCZOS)
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    im.save(dst, "PNG", optimize=True)
    return os.path.getsize(dst) / 1024


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("topics", nargs="+")
    ap.add_argument("--only", help="문장 번호 예: 1,5,7")
    ap.add_argument("--icon-only", action="store_true")
    ap.add_argument("--force", action="store_true", help="이미 있는 JPEG도 다시 만든다")
    args = ap.parse_args()
    only = {int(x) for x in args.only.split(",")} if args.only else None

    jobs = []
    icons = []
    for tid in args.topics:
        spec = find_spec(tid)
        gen = os.path.join(GEN_DIR, tid)
        os.makedirs(gen, exist_ok=True)
        outdir = os.path.join(IMG_DIR, tid)
        if not args.icon_only:
            for s in spec["sentences"]:
                if only and s["idx"] not in only:
                    continue
                dst = os.path.join(outdir, f"{s['idx']:02d}.jpg")
                if os.path.exists(dst) and not args.force:
                    continue
                prompt = f"{spec['style']}. Scene: {s['img_prompt']}"
                src = os.path.join(gen, f"{s['idx']:02d}.png")
                jobs.append((tid, s["idx"], prompt, src, dst))
        if args.only is None:
            icon_dst = os.path.join(ICON_DIR, f"topic_{spec['num']:02d}.png")
            if not os.path.exists(icon_dst) or args.force:
                icons.append((tid, spec["icon_prompt"], os.path.join(gen, "icon.png"), icon_dst))

    def work(job):
        tid, idx, prompt, src, dst = job
        path = run_images(prompt, os.path.relpath(src, ROOT)) if not os.path.exists(src) else src
        if not path:
            print(f"  FAILED {tid} {idx:02d}", flush=True)
            return False
        kb = to_jpeg(path, dst)
        print(f"  ok {tid} {idx:02d} {kb:.0f}KB", flush=True)
        return True

    ok = 0
    if jobs:
        print(f"사진 {len(jobs)}장 생성 (workers={WORKERS})")
        with ThreadPoolExecutor(max_workers=WORKERS) as ex:
            ok = sum(1 for r in ex.map(work, jobs) if r)
        print(f"사진 완료 {ok}/{len(jobs)}")

    iok = 0
    if icons:
        print(f"아이콘 {len(icons)}장 생성")
        for tid, prompt, src, dst in icons:
            path = run_images(prompt, os.path.relpath(src, ROOT))
            if not path:
                print(f"  FAILED icon {tid}", flush=True)
                continue
            kb = to_icon(path, dst)
            iok += 1
            print(f"  ok icon {tid} {kb:.0f}KB", flush=True)
        print(f"아이콘 완료 {iok}/{len(icons)}")

    return 0 if (not jobs or ok == len(jobs)) and (not icons or iok == len(icons)) else 1


if __name__ == "__main__":
    sys.exit(main())
