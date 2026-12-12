"""5장 첫 자연어 질의: questions.json의 질문을 Auto Ontology에 보내고 기준 SQL 결과와 비교한다.

    export AUTO_ONTOLOGY_API_TOKEN=...
    export AUTO_ONTOLOGY_URL=http://localhost:3000
    python3 run_questions.py --dsn postgresql://postgres:<비밀번호>@localhost:5432/chinook \
        --out answers.jsonl

8장 질문 파일(정답 SQL이 "sql" 키)도 그대로 받는다. 업무 정의가 걸린 문항만 보내려면 --with-definitions (7-3):

    python3 run_questions.py --dsn postgresql://postgres:<비밀번호>@localhost:5432/wideworldimporters \
        --db wideworldimporters --questions ../ch08/questions.json --with-definitions --out cert_on.jsonl

비교 규칙 (참고용, 최종 판정은 사람이 SQL과 결과를 보고 한다)
  strict : 컬럼 수까지 같고, 행 집합이 같다
  values : 기준 결과의 각 컬럼 값 목록이 예측 결과의 어떤 컬럼과 같다 (추가 컬럼 허용)
숫자는 소수 둘째 자리에서 반올림해 비교한다. psycopg(3)가 필요하다.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from collections import Counter
from decimal import Decimal

import psycopg

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "scripts"))
from ask import ask  # noqa: E402


def norm(v):
    if isinstance(v, (int, float, Decimal)) and not isinstance(v, bool):
        return round(float(v), 2)
    if isinstance(v, str):
        try:
            return round(float(v), 2)
        except ValueError:
            return v.strip()
    return v


def pred_rows(ans: dict) -> list[tuple]:
    rows = ans.get("sql_response_from_db")
    if isinstance(rows, list) and len(rows) == 1 and isinstance(rows[0], str):
        rows = json.loads(rows[0])
    if not isinstance(rows, list):
        return []
    return [tuple(norm(x) for x in (r.values() if isinstance(r, dict) else r)) for r in rows]


def compare(gold: list[tuple], pred: list[tuple]) -> dict:
    strict = bool(gold) and len(gold[0]) == (len(pred[0]) if pred else -1) and Counter(gold) == Counter(pred)
    if not gold or not pred or len(gold) != len(pred):
        return {"strict": strict or (not gold and not pred), "values": not gold and not pred}
    pcols = [Counter(r[j] for r in pred) for j in range(len(pred[0]))]
    values = all(any(Counter(r[i] for r in gold) == pc for pc in pcols) for i in range(len(gold[0])))
    return {"strict": strict, "values": values}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dsn", required=True)
    ap.add_argument("--db", default="chinook")
    ap.add_argument("--questions", default=os.path.join(os.path.dirname(__file__), "questions.json"))
    ap.add_argument("--out", default="answers.jsonl")
    ap.add_argument("--url", default=os.environ.get("AUTO_ONTOLOGY_URL", "http://localhost:3000"))
    ap.add_argument("--with-definitions", action="store_true",
                    help="definitions 목록이 있는 문항만 보낸다 (8장 질문 파일, 7-3 인증 비교)")
    args = ap.parse_args()
    token = os.environ["AUTO_ONTOLOGY_API_TOKEN"]

    qs = json.load(open(args.questions, encoding="utf-8"))
    if args.with_definitions:
        qs = [q for q in qs if q.get("definitions")]
    with psycopg.connect(args.dsn) as conn, open(args.out, "w", encoding="utf-8") as out:
        for q in qs:
            with conn.cursor() as cur:
                cur.execute(q.get("gold") or q["sql"])
                gold = [tuple(norm(x) for x in r) for r in cur.fetchall()]
            try:
                ans = ask(args.url, token, q["question"], args.db)
                err = None
            except Exception as exc:  # noqa: BLE001
                ans, err = {}, str(exc)
            pred = pred_rows(ans)
            cmp = compare(gold, pred)
            rec = {**q, "sql": ans.get("sql_code"), "response": ans.get("response"),
                   "steps": ans.get("_steps"), "elapsed_s": ans.get("_elapsed_s"), "error": err,
                   "gold_rows": gold[:20], "pred_rows": pred[:20], **cmp}
            out.write(json.dumps(rec, ensure_ascii=False, default=str) + "\n")
            out.flush()
            print(f"Q{q['id']:>2} strict={cmp['strict']!s:5} values={cmp['values']!s:5} "
                  f"{ans.get('_elapsed_s', '-')}s  {q['question']}")


if __name__ == "__main__":
    main()
