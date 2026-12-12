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
print(f"Merged: {active_cnt}/{len(data['topics'])} active topics, {len(imgs)} images")
