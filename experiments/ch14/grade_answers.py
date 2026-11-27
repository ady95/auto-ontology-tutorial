"""14-1 실습: 에이전트 응답(MCP ask_question 또는 /api/chat/completions)의 SQL을 정답과 비교한다.

    python grade_answers.py questions.json mcp ask_r1.jsonl
    python grade_answers.py questions.json api 'api_pinned_*.json'

응답의 SQL을 대상 DB(CONNECTION_STRINGS의 첫 연결)에서 실행해 정답 SQL 결과와 엄격 비교한다
(8장 run_controlled.py와 같은 규칙: 컬럼 수와 행 집합이 같으면 정답, 숫자는 소수 넷째 자리 반올림).
답변 불가 문항(sql = null)은 SQL 없이 답하면 정답이다.
"""

from __future__ import annotations

import glob
import json
import os
import re
import sys
from decimal import Decimal

import psycopg


def norm(v):
    if isinstance(v, (float, Decimal)):
        return round(float(v), 4)
    return v


def run(conn, sql):
    if not sql:
        return None
    try:
        with conn.cursor() as cur:
            cur.execute("SET statement_timeout = 60000")
            cur.execute(sql)
            return cur.fetchall()
    except Exception:
        return None
    finally:
        conn.rollback()


def match(gold, pred) -> bool:
    if gold is None or pred is None:
        return False
    if gold and pred and len(gold[0]) != len(pred[0]):
        return False
    return {tuple(map(norm, r)) for r in gold} == {tuple(map(norm, r)) for r in pred}


def load(kind: str, pattern: str) -> list[tuple[int, str, float]]:
    out = []
    if kind == "mcp":
        for line in open(pattern, encoding="utf-8"):
            r = json.loads(line)
            out.append((r["id"], (r.get("structured") or {}).get("sql") or "", r["latency_s"]))
    else:
        for path in sorted(glob.glob(pattern)):
            qid = int(re.search(r"_(\d+)\.json$", path).group(1))
            d = json.load(open(path, encoding="utf-8")) if os.path.getsize(path) else {}
            out.append((qid, d.get("sql_code") or "", d.get("_elapsed_s") or 0.0))
    return out


def main(qpath: str, kind: str, pattern: str) -> None:
    qs = {q["id"]: q for q in json.load(open(qpath, encoding="utf-8"))}
    dsn = re.search(r"postgresql://[^\s,;\"']+", os.environ["CONNECTION_STRINGS"]).group(0)
    conn = psycopg.connect(dsn)
    ok = 0
    rows = load(kind, pattern)
    for qid, sql, sec in sorted(rows):
        q = qs[qid]
        if q["sql"] is None:
            good = not sql.strip()
        else:
            good = match(run(conn, q["sql"]), run(conn, sql))
        ok += good
        print(f"{qid:3} {q['category'][:12]:12} {'OK ' if good else 'NG '} {sec:6.1f}s  {' '.join(sql.split())[:90]}")
    print(f"correct {ok}/{len(rows)}")


if __name__ == "__main__":
    main(*sys.argv[1:4])
