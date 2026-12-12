#!/usr/bin/env python3
"""앞·뒤 대화 맞히기(reply 게임) 문항 데이터 만들기.

`tools/qa_pairs_src.json`  {토픽 id: [[앞 문장 번호, 뒤 문장 번호, "after"|"before"], ...]}
→ `data/topics/{nn}_{id}.json` 의 `qa_pairs` 에 저장한다.

- ask "after"  : anchor 문장을 보여 주고 "이 다음에 나올 문장은?" → answer
- ask "before" : anchor 문장을 보여 주고 "이 앞의 문장은?"      → answer
문장 번호는 그 토픽 문장의 idx(1~30)다.

짝은 "질문→대답, 요청→응답, 인사→화답, 상황→바로 다음 행동"처럼 학생이 봐도
100% 납득할 수 있는 것만 토픽당 3~8쌍 둔다(예전처럼 8쌍을 억지로 채우지 않는다).
`countries`처럼 30문장이 대화가 아니라 나라 소개인 토픽은 짝이 없다(0쌍).

사용:  python3 tools/build_qa_pairs.py [--check]
   --check 를 주면 파일을 쓰지 않고 검사만 한다.
"""
import glob
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "tools", "qa_pairs_src.json")
MIN_PAIRS, MAX_PAIRS = 3, 8
# 대화가 아니라 소개 문장 30개라 앞·뒤 짝을 만들 수 없는 토픽
ALLOW_EMPTY = {"countries"}

problems = []


def bad(msg):
    problems.append(msg)


def main():
    check_only = "--check" in sys.argv
    with open(SRC, encoding="utf-8") as f:
        src = json.load(f)

    files = {}
    for p in sorted(glob.glob(os.path.join(ROOT, "data", "topics", "*.json"))):
        with open(p, encoding="utf-8") as f:
            t = json.load(f)
        files[t["id"]] = (p, t)

    # 1) 모든 토픽에 8쌍 이상, 규칙에 맞는지
    if set(src) != set(files):
        for missing in sorted(set(files) - set(src)):
            bad(f"{missing}: qa_pairs 원본 없음")
        for extra in sorted(set(src) - set(files)):
            bad(f"{extra}: 없는 토픽 id")

    built = {}
    for tid, (path, t) in files.items():
        raw = src.get(tid)
        if not raw:
            if tid not in ALLOW_EMPTY:
                bad(f"{tid}: qa_pairs 없음 (3쌍 이상이어야 함)")
            built[tid] = []   # 대화가 없는 토픽은 빈 목록으로 맞춘다
            continue
        if not (MIN_PAIRS <= len(raw) <= MAX_PAIRS):
            bad(f"{tid}: {len(raw)}쌍 ({MIN_PAIRS}~{MAX_PAIRS}쌍이어야 함)")
        sent_idx = {s["idx"] for s in t["sentences"]}
        seen = set()
        pairs = []
        for row in raw:
            if len(row) not in (2, 3):
                bad(f"{tid}: 잘못된 항목 {row}")
                continue
            a, b = int(row[0]), int(row[1])
            ask = str(row[2]) if len(row) == 3 else "after"
            if ask not in ("after", "before"):
                bad(f"{tid}: ask 값이 after/before 가 아님 ({ask})")
            if a not in sent_idx or b not in sent_idx:
                bad(f"{tid}: 없는 문장 번호 {a}→{b}")
            if a == b:
                bad(f"{tid}: 같은 문장끼리 짝 {a}")
            key = tuple(sorted((a, b)))
            if key in seen:
                bad(f"{tid}: 중복된 짝 {a}↔{b}")
            seen.add(key)
            pairs.append({"ask": ask, "anchor": a, "answer": b})
        built[tid] = pairs

    if problems:
        print(f"문제 {len(problems)}건")
        for m in problems[:60]:
            print(" -", m)
        return 1

    if not check_only:
        for tid, pairs in built.items():
            path, t = files[tid]
            t["qa_pairs"] = pairs
            with open(path, "w", encoding="utf-8") as f:
                json.dump(t, f, ensure_ascii=False, indent=1)

    total = sum(len(v) for v in built.values())
    with_pairs = sum(1 for v in built.values() if v)
    print(f"qa_pairs: 토픽 {len(built)}개 중 {with_pairs}개 / {total}쌍 "
          f"({total / max(with_pairs, 1):.1f}쌍씩) — 문제 없음"
          + (" (검사만)" if check_only else " → 개별 JSON 에 저장"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
