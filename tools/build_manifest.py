#!/usr/bin/env python3
"""지금 있는 사진 파일 목록을 data/images.js 로 만든다.

앱은 이 목록에 있는 사진만 <img>로 불러온다. 아직 만들어지지 않은 사진은
404 요청을 만들지 않고 자리 표시(이모지)로 보여 준다. 사진이 새로 들어오면
이 스크립트를 다시 돌리면 된다.

중요: 목록은 assets/img/ 아래 **모든 토픽 폴더**(현재 90개)와 assets/icons 를
모두 훑는다. 특정 폴더만 보게 두면 2,790장짜리 목록이 몇십 장으로 줄어들어
앱에서 사진이 사라진다(2026-12-12 이전 사고). 폴더를 새로 추가해도 그대로 잡힌다.

사용: python3 tools/build_manifest.py
"""
import json
import os
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IMG_ROOT = os.path.join(ROOT, "assets", "img")
ICON_DIR = os.path.join(ROOT, "assets", "icons")


def collect(folder, ext):
    """folder(ROOT 기준 상대경로)의 파일을 정렬해 돌려준다. 500바이트 미만은 뺀다."""
    full = os.path.join(ROOT, folder)
    if not os.path.isdir(full):
        return []
    out = []
    for name in sorted(os.listdir(full)):
        if not name.lower().endswith(ext) or name.startswith("."):
            continue
        path = os.path.join(full, name)
        if os.path.getsize(path) < 500:
            continue
        out.append(folder + "/" + name)
    return out


def main():
    files = []
    # 토픽 사진: assets/img/<토픽 id>/*.jpg (지금 90개 폴더 × 30장)
    if os.path.isdir(IMG_ROOT):
        for d in sorted(os.listdir(IMG_ROOT)):
            full = os.path.join(IMG_ROOT, d)
            if os.path.isdir(full) and not d.startswith("."):
                files.extend(collect("assets/img/" + d, ".jpg"))
    # 토픽 아이콘: assets/icons/*.png
    files.extend(collect("assets/icons", ".png"))

    data = {
        "generatedAt": time.strftime("%Y-%m-%d %H:%M:%S"),
        "files": files,
    }
    out = os.path.join(ROOT, "data", "images.js")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w", encoding="utf-8") as f:
        f.write("/* 자동 생성: tools/build_manifest.py — 지금 있는 사진 목록 */\n")
        f.write("window.CONV_IMAGES = " + json.dumps(data, ensure_ascii=False, separators=(",", ":")) + ";\n")
    print(f"사진 {len(files)}장 → data/images.js")

    missing = []
    for i in range(1, 31):
        for t in ("countries", "hotel"):
            p = f"assets/img/{t}/{i:02d}.jpg"
            if p not in files:
                missing.append(p)
    if missing:
        print(f"아직 없는 사진 {len(missing)}장: " + ", ".join(x.split("/")[-2] + "/" + x.split("/")[-1] for x in missing[:10]) + (" …" if len(missing) > 10 else ""))


if __name__ == "__main__":
    main()
