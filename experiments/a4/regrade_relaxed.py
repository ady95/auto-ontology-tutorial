"""출력 컬럼 구성을 무시한 완화 채점 (공식 점수와 별도의 분석용).

    uv run --no-sync python regrade_relaxed.py A3=runs_wwi A4a=runs_a4a [A4b=runs_a4b]

- strict  : 공식 BIRD 규칙 set(gold) == set(pred). 공식 점수 재현 확인용
- relaxed : 컬럼 수가 적은 쪽의 각 컬럼을 많은 쪽의 서로 다른 컬럼에 대응시켜,
            그 컬럼들로 사영한 행 집합이 같으면 정답. 지표 컬럼 누락·id 추가를 허용
            숫자는 소수 4자리 반올림. 날짜 형식 차이 등은 허용하지 않음
"""

from __future__ import annotations

import datetime
import decimal
import glob
import itertools
import json
import os
import re
import sys

import psycopg

DATASET = "wideworldimporters"
TARGETED = {6, 8, 9, 11, 13, 14, 17, 21, 22, 23, 26, 28, 30, 32, 37}
GOLD_DEFECT = {1, 7, 24, 36, 41}
MAX_PERMS = 50000


def dsn_from_env() -> str:
    for line in open(".env", encoding="utf-8"):
        if line.startswith("CONNECTION_STRINGS="):
            m = re.search(r"postgresql://[^\s,;\"']+", line)
            if m:
                return m.group(0)
    raise SystemExit("CONNECTION_STRINGS not found")


def run(conn, sql: str):
    if not sql or not sql.strip():
        return None
    try:
        with conn.cursor() as cur:
            cur.execute("SET statement_timeout = 60000")
            cur.execute(sql)
            return cur.fetchall()
    except Exception:
        conn.rollback()
        return None
    finally:
        conn.rollback()


def norm(v):
    if isinstance(v, (float, decimal.Decimal)):
        return round(float(v), 4)
    if isinstance(v, (datetime.date, datetime.datetime, datetime.time)):
        return v.isoformat()
    return v


def relaxed_match(gold, pred) -> bool:
    if gold is None or pred is None:
        return False
    if not gold and not pred:
        return True
    if not gold or not pred:
        return False
    g = [tuple(norm(x) for x in r) for r in gold]
    p = [tuple(norm(x) for x in r) for r in pred]
    small, large = (g, p) if len(g[0]) <= len(p[0]) else (p, g)
    k, n = len(small[0]), len(large[0])
    target = set(small)
    # 사영 집합이 같으려면 각 컬럼의 값 집합도 같아야 한다 → 후보 컬럼을 먼저 좁힌다
    small_vals = [set(r[j] for r in small) for j in range(k)]
    large_vals = [set(r[c] for r in large) for c in range(n)]
    cands = [[c for c in range(n) if large_vals[c] == small_vals[j]] for j in range(k)]
    if any(not c for c in cands):
        return False
    for i, cols in enumerate(itertools.product(*cands)):
        if i > MAX_PERMS:
            break
        if len(set(cols)) < k:
            continue
        if {tuple(r[c] for c in cols) for r in large} == target:
            return True
    return False


def strict_match(gold, pred) -> bool:
    if gold is None or pred is None:
        return False
    try:
        return set(gold) == set(pred)
    except TypeError:
        return sorted(map(repr, gold)) == sorted(map(repr, pred))


def main(args):
    conn = psycopg.connect(dsn_from_env())
    gold_cache: dict[int, object] = {}
    results = {}
    for spec in args:
        label, root = spec.split("=", 1)
        for rep in sorted(glob.glob(os.path.join(root, "r*"))):
            for arm in ("control", "treatment"):
                path = os.path.join(rep, arm, f"{DATASET}.jsonl")
                for line in open(path, encoding="utf-8"):
                    r = json.loads(line)
                    if r.get("failure_reason") in ("gold_execution_error", "gold_execution_timeout"):
                        continue
                    qid = r["id"]
                    if qid not in gold_cache:
                        gold_cache[qid] = run(conn, r["gt_sql"])
                    pred = run(conn, r.get("extracted_sql") or "")
                    key = (label, arm, os.path.basename(rep))
                    results.setdefault(key, {})[qid] = (
                        r["reward"] == 1.0,
                        strict_match(gold_cache[qid], pred),
                        relaxed_match(gold_cache[qid], pred),
                    )
    out = {}
    for (label, arm, rep), qs in sorted(results.items()):
        n = len(qs)
        off = sum(v[0] for v in qs.values())
        st = sum(v[1] for v in qs.values())
        rx = sum(v[2] for v in qs.values())
        tg = sum(v[2] for q, v in qs.items() if q in TARGETED)
        nd = sum(v[2] for q, v in qs.items() if q not in GOLD_DEFECT)
        nn = sum(1 for q in qs if q not in GOLD_DEFECT)
        print(f"{label:4} {arm:9} {rep}: official {off}/{n}  strict(re) {st}/{n}  "
              f"relaxed {rx}/{n}  relaxed-targeted {tg}/{len(TARGETED)}  relaxed-excl-defect {nd}/{nn}")
        out[f"{label}/{arm}/{rep}"] = {str(q): list(v) for q, v in qs.items()}
    json.dump(out, open("a4/regrade_relaxed.json", "w"), indent=1)


if __name__ == "__main__":
    main(sys.argv[1:])
