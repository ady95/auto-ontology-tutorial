"""질문셋 회귀 평가: 두 실행의 채점 결과(graded.jsonl)를 문항 단위로 비교한다 (15-2).

    # 8장 실행기로 기준선과 변경 후를 각각 생성·채점한 뒤
    python regress_report.py runs_base runs_new --arm A2
    # 실험군이 다르면 각각 지정 (예: 정의 문서 A1 → 온톨로지 A2)
    python regress_report.py runs_base runs_new --base-arm A1 --new-arm A2
    # 깨진 문항이 있으면 종료 코드 1 (CI·예약 작업용)
    python regress_report.py runs_base runs_new --arm A2 --fail-on-broken

채점 결과는 ../ch08/run_controlled.py grade 가 만드는 graded.jsonl 이다.
엄격 = 공식 평가와 같은 BIRD 규칙(컬럼 구성까지 일치). 완화 = 9-3의 분석용 채점(출력 컬럼 무시).
두 점수는 항상 이름을 붙여 따로 보고한다.
"""
from __future__ import annotations

import argparse
import json
import os
import statistics
import sys
from collections import defaultdict

METRICS = (("strict", "엄격"), ("relaxed", "완화(분석용)"))


def load(path: str, arm: str) -> dict:
    """{(id): {"reps": {rep: row}, "category": str}} 형태로 읽는다."""
    if os.path.isdir(path):
        path = os.path.join(path, "graded.jsonl")
    out: dict = defaultdict(lambda: {"reps": {}, "category": None})
    for line in open(path, encoding="utf-8"):
        r = json.loads(line)
        if r["arm"] != arm:
            continue
        out[r["id"]]["reps"][r["rep"]] = r
        out[r["id"]]["category"] = r["category"]
    if not out:
        sys.exit(f"{path}: 실험군 {arm} 기록이 없습니다")
    return out


def majority(rows: dict, key: str) -> bool:
    vals = [bool(r[key]) for r in rows.values()]
    return sum(vals) * 2 > len(vals)


def unstable(rows: dict, key: str) -> bool:
    return len({bool(r[key]) for r in rows.values()}) > 1


def per_rep(data: dict, key: str) -> list[int]:
    reps = sorted({rep for q in data.values() for rep in q["reps"]})
    return [sum(bool(q["reps"][rep][key]) for q in data.values() if rep in q["reps"]) for rep in reps]


def mean_of(data: dict, field: str) -> float | None:
    vals = [r[field] for q in data.values() for r in q["reps"].values() if r.get(field) is not None]
    return statistics.mean(vals) if vals else None


def report(base: dict, new: dict, names: tuple[str, str]) -> int:
    common = sorted(set(base) & set(new))
    if len(common) != len(base) or len(common) != len(new):
        print(f"주의: 문항 수가 다릅니다 (기준선 {len(base)}, 변경 후 {len(new)}, 공통 {len(common)})")
    total_broken = 0
    for key, label in METRICS:
        b_reps, n_reps = per_rep(base, key), per_rep(new, key)
        fixed = [q for q in common if not majority(base[q]["reps"], key) and majority(new[q]["reps"], key)]
        broken = [q for q in common if majority(base[q]["reps"], key) and not majority(new[q]["reps"], key)]
        if key == "strict":
            total_broken = len(broken)
        print(f"\n## {label} 점수 ({len(common)}문항, 회차별)")
        print(f"  {names[0]:<8} {'/'.join(map(str, b_reps))}")
        print(f"  {names[1]:<8} {'/'.join(map(str, n_reps))}")
        print(f"  고쳐진 문항 (다수결) {len(fixed)}: {fixed}")
        print(f"  깨진 문항   (다수결) {len(broken)}: {broken}")

        cats = defaultdict(lambda: [0, 0, 0])
        for q in common:
            c = cats[base[q]["category"]]
            c[0] += 1
            c[1] += majority(base[q]["reps"], key)
            c[2] += majority(new[q]["reps"], key)
        print("  유형별 (다수결 정답 수): " + ", ".join(
            f"{cat} {b}→{n}/{t}" for cat, (t, b, n) in sorted(cats.items())))

    print("\n## 회차 간 결과가 갈린 문항 (엄격)")
    print(f"  {names[0]:<8} {[q for q in common if unstable(base[q]['reps'], 'strict')]}")
    print(f"  {names[1]:<8} {[q for q in common if unstable(new[q]['reps'], 'strict')]}")

    def over_refusal(data):
        return sum(1 for q in data.values() for r in q["reps"].values()
                   if r["refused"] and r["category"] != "unanswerable")

    print("\n## 과잉 거부 (답할 수 있는 문항에서 거부, 회차 합계)")
    print(f"  {names[0]} {over_refusal(base)} → {names[1]} {over_refusal(new)}")

    print("\n## 비용 (문항당 평균)")
    for field, unit in (("tokens", "토큰"), ("latency_s", "초")):
        b, n = mean_of(base, field), mean_of(new, field)
        if b is not None and n is not None:
            print(f"  {unit}: {b:,.1f} → {n:,.1f}")
    return total_broken


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("base", help="기준선 실행 폴더 또는 graded.jsonl")
    p.add_argument("new", help="변경 후 실행 폴더 또는 graded.jsonl")
    p.add_argument("--arm", help="두 실행에 같은 실험군을 쓸 때")
    p.add_argument("--base-arm")
    p.add_argument("--new-arm")
    p.add_argument("--fail-on-broken", action="store_true", help="엄격 기준 깨진 문항이 있으면 종료 코드 1")
    a = p.parse_args()
    base_arm, new_arm = a.base_arm or a.arm, a.new_arm or a.arm
    if not base_arm or not new_arm:
        p.error("--arm 또는 --base-arm/--new-arm 을 지정하세요")
    print(f"기준선 {a.base} [{base_arm}]  →  변경 후 {a.new} [{new_arm}]")
    broken = report(load(a.base, base_arm), load(a.new, new_arm), ("기준선", "변경 후"))
    if a.fail_on_broken and broken:
        sys.exit(1)


if __name__ == "__main__":
    main()
