"""A3 / A4a / A4b 평가 결과를 문항 단위로 비교한다.

    python3 compare_runs.py A3=runs_wwi A4a=runs_a4a A4b=runs_a4b

각 디렉터리는 r1, r2, r3 하위에 control/ 과 treatment/ 를 가진 main.py 출력이다.
"""

from __future__ import annotations

import glob
import json
import os
import statistics
import sys

DATASET = "wideworldimporters"
# 업무 정의가 겨냥한 문항 (A3 오답 분석에서 '업무 정의 차이'로 분류한 문항)
TARGETED = {6, 8, 9, 11, 13, 14, 17, 21, 22, 23, 26, 28, 30, 32, 37}
DEF_NAMES = [
    "Quantity sold per stock item", "Customers with backorders", "Order value",
    "Sale transactions per month", "Customer transaction amount including tax",
    "Delivery delay by city", "Customer geography by country", "Stock item search terms",
    "Suppliers per city", "Supplier purchase total", "Cold room temperature readings",
]


def load(path: str) -> dict[int, dict]:
    rows = {}
    for line in open(os.path.join(path, f"{DATASET}.jsonl"), encoding="utf-8"):
        r = json.loads(line)
        rows[r["id"]] = r
    return rows


def usable(r: dict) -> bool:
    return r.get("failure_reason") not in ("gold_execution_error", "gold_execution_timeout")


def surfaced(path: str, qid_to_rollout: dict[int, str]) -> dict[int, bool]:
    """정의 이름이 에이전트에게 보인 검색 결과에 등장했는지 (문항별)."""
    out = {}
    for qid, rid in qid_to_rollout.items():
        f = os.path.join(path, "model_call_capture", f"{rid}.capture.jsonl")
        text = open(f, encoding="utf-8").read() if os.path.exists(f) else ""
        out[qid] = any(f"ANALYSIS {n}" in text or f"ATTRIBUTE {n}" in text for n in DEF_NAMES)
    return out


def summarize(label: str, root: str) -> dict:
    reps = sorted(glob.glob(os.path.join(root, "r*")))
    res = {"label": label, "control": [], "treatment": [], "per_q": {}, "surf": [], "tok": [], "lat": []}
    for rep in reps:
        for arm in ("control", "treatment"):
            rows = load(os.path.join(rep, arm))
            use = {i: r for i, r in rows.items() if usable(r)}
            ok = {i for i, r in use.items() if r["reward"] == 1.0}
            res[arm].append((len(ok), len(use)))
            if arm == "treatment":
                for i in use:
                    res["per_q"].setdefault(i, []).append(i in ok)
                rmap = {i: f"{r['_ng_task_index']}-{r['_ng_rollout_index']}" for i, r in use.items()}
                res["surf"].append(surfaced(os.path.join(rep, arm), rmap))
                for r in use.values():
                    m = (r.get("ng_model_call_capture") or {}).get("metrics") or {}
                    res["tok"].append(r.get("agent_total_tokens") or 0)
                    res["lat"].append((r.get("ng_perf") or {}).get("total_latency_ms") or 0)
    return res


def pct(pairs):
    vals = [100 * a / b for a, b in pairs]
    sd = statistics.stdev(vals) if len(vals) > 1 else 0.0
    return f"{statistics.mean(vals):.1f}% (sd {sd:.2f}) " + " / ".join(f"{a}/{b}" for a, b in pairs)


def main(args: list[str]) -> None:
    runs = [summarize(*a.split("=", 1)) for a in args]
    base = runs[0]
    for r in runs:
        print(f"## {r['label']}")
        print("  control  :", pct(r["control"]))
        print("  treatment:", pct(r["treatment"]))
        tq = {i: v for i, v in r["per_q"].items() if i in TARGETED}
        tgt = [sum(v[k] for v in tq.values()) for k in range(len(next(iter(tq.values()))))]
        print(f"  targeted {len(tq)}q correct per rep: {tgt}")
        if r is not base:
            fixed = sorted(i for i, v in r["per_q"].items() if sum(v) >= 2 and sum(base["per_q"].get(i, [])) < 2)
            broken = sorted(i for i, v in r["per_q"].items() if sum(v) < 2 and sum(base["per_q"].get(i, [])) >= 2)
            print(f"  vs {base['label']} (majority of reps): fixed {fixed}  broken {broken}")
        if r["surf"]:
            per_rep = [sum(s[i] for i in s if i in TARGETED) for s in r["surf"]]
            print(f"  definitions surfaced on targeted questions per rep: {per_rep}")
        print(f"  treatment tokens/q mean {statistics.mean(r['tok']):.0f} median {statistics.median(r['tok']):.0f}; "
              f"latency/q mean {statistics.mean(r['lat'])/1000:.1f}s median {statistics.median(r['lat'])/1000:.1f}s")
        print("  per-question (targeted, 1=correct):",
              {i: "".join("1" if x else "0" for x in v) for i, v in sorted(r["per_q"].items()) if i in TARGETED})


if __name__ == "__main__":
    main(sys.argv[1:])
