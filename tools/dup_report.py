#!/usr/bin/env python3
"""90토픽 문장 중복 보고서 (2026-12-12).

구두점·대소문자·공백을 뺀 문장이 두 곳 이상에 나오면 묶어서 보여 준다.
사용: python3 tools/dup_report.py [--dump]
      --dump  이면 토픽별 30문장 전체를 tools/_sentences_dump.txt 로도 저장.
"""
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOPICS_JSON = os.path.join(ROOT, "data", "topics.json")


def norm(s):
    s = s.lower()
    s = re.sub(r"[^a-z0-9' ]", " ", s)
    s = s.replace("'", "")
    return re.sub(r"\s+", " ", s).strip()


def main():
    with open(TOPICS_JSON, encoding="utf-8") as f:
        data = json.load(f)
    topics = data["topics"]
    groups = {}
    total = 0
    for t in topics:
        for s in t["sentences"]:
            total += 1
            groups.setdefault(norm(s["en"]), []).append((t["num"], t["id"], s["idx"], s["en"]))
    dups = {k: v for k, v in groups.items() if len(v) > 1}
    print(f"토픽 {len(topics)}개 / 문장 {total}개 / 서로 다른 문장 {len(groups)}개 / 중복 묶음 {len(dups)}개")
    extra = sum(len(v) - 1 for v in dups.values())
    print(f"중복으로 겹치는 문장 수(한 곳만 남길 때 지워지는 수): {extra}")
    for k in sorted(dups, key=lambda x: -len(dups[x])):
        print(f"\n[{k}]")
        for num, tid, idx, en in dups[k]:
            print(f"   {num:02d} {tid} #{idx:02d}  {en}")
    if "--dump" in sys.argv:
        out = os.path.join(ROOT, "tools", "_sentences_dump.txt")
        with open(out, "w", encoding="utf-8") as f:
            for t in topics:
                f.write(f"\n=== {t['num']:02d} {t['id']} | {t['title_ko']} | {t['title_en']} | {t['category']}\n")
                for s in t["sentences"]:
                    f.write(f"  {s['idx']:02d}  {s['en']}  //  {s['ko']}\n")
        print(f"\n덤프: {out}")


if __name__ == "__main__":
    main()
