#!/usr/bin/env python3
"""Merge individual topic JSON files in data/topics/*.json into data/topics.json, data/pilot_data.js, and data/images.js."""
import glob, json, os
from datetime import datetime, timezone

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
topics_path = os.path.join(BASE, "data", "topics.json")
with open(topics_path, "r", encoding="utf-8") as f:
    data = json.load(f)

by_num = {t["num"]: t for t in data["topics"]}

for p in sorted(glob.glob(os.path.join(BASE, "data", "topics", "*.json"))):
    with open(p, "r", encoding="utf-8") as f:
        t = json.load(f)
    num = t["num"]
    if num in by_num:
        by_num[num].update(t)
        by_num[num]["active"] = True

data["topics"] = [by_num[k] for k in sorted(by_num.keys())]

# qa_pairs(앞·뒤 대화) 는 엄선한 3~8쌍. 나라 소개만 있는 countries 는 0쌍.
problems = []
for t in data["topics"]:
    n = len(t.get("qa_pairs") or [])
    if t["id"] == "countries":
        if n:
            problems.append(f"{t['id']}: 대화가 없는 토픽인데 qa_pairs {n}쌍")
    elif not (3 <= n <= 8):
        problems.append(f"{t['id']}: qa_pairs {n}쌍 (3~8쌍이어야 함)")
if problems:
    print(f"qa_pairs 문제 {len(problems)}건")
    for m in problems[:20]:
        print(" -", m)
    raise SystemExit(1)

with open(topics_path, "w", encoding="utf-8") as f:
    json.dump(data, f, ensure_ascii=False, indent=1)

pilot_js_path = os.path.join(BASE, "data", "pilot_data.js")
with open(pilot_js_path, "w", encoding="utf-8") as f:
    f.write("window.CONV_DATA = ")
    json.dump(data, f, ensure_ascii=False)
    f.write(";\n")

# Rebuild images manifest
imgs = []
assets_dir = os.path.join(BASE, "assets")
for root, _, files in os.walk(assets_dir):
    if "_gen" in root:
        continue
    for fn in sorted(files):
        if fn.lower().endswith((".jpg", ".jpeg", ".png", ".webp")):
            rel = os.path.relpath(os.path.join(root, fn), BASE).replace("\\", "/")
            imgs.append(rel)
imgs.sort()

img_js_path = os.path.join(BASE, "data", "images.js")
with open(img_js_path, "w", encoding="utf-8") as f:
    f.write("window.CONV_IMAGES = ")
    json.dump({"generatedAt": datetime.now(timezone.utc).isoformat(), "files": imgs}, f, ensure_ascii=False)
    f.write(";\n")

active_cnt = sum(1 for t in data["topics"] if t.get("active"))
pair_cnt = sum(len(t.get("qa_pairs") or []) for t in data["topics"])
print(f"Merged: {active_cnt}/{len(data['topics'])} active topics, {len(imgs)} images, qa_pairs {pair_cnt}")
