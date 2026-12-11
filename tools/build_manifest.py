#!/usr/bin/env python3
"""지금 있는 사진 파일 목록을 data/images.js 로 만든다.

앱은 이 목록에 있는 사진만 <img>로 불러온다. 아직 만들어지지 않은 사진은
404 요청을 만들지 않고 자리 표시(이모지)로 보여 준다. 사진이 새로 들어오면
이 스크립트를 다시 돌리면 된다.

사용: python3 tools/build_manifest.py
"""
import json
import os
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FOLDERS = [
    ("assets/img/countries", ".jpg"),
    ("assets/img/hotel", ".jpg"),
    ("assets/icons", ".png"),
]


def main():
    files = []
    for folder, ext in FOLDERS:
        full = os.path.join(ROOT, folder)
        if not os.path.isdir(full):
            continue
        for name in sorted(os.listdir(full)):
            if not name.lower().endswith(ext):
                continue
            if name.startswith("."):
                continue
            path = os.path.join(full, name)
            if os.path.getsize(path) < 500:
                continue
            files.append(folder + "/" + name)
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
