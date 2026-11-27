"""10장: 도구가 낸 답(CSV)을 8장 정답 SQL의 실행 결과와 비교한다.

    python compare.py ontop/out                         # q31.csv, q32.csv ... 를 읽음
    python compare.py ontop/out change/questions_c1.json  # 변경 시나리오 C1의 정답으로 비교
    CATALOG 없이 원본 DB만 필요:  WWI_DSN=postgresql://postgres:<비밀번호>@localhost:5432/wideworldimporters

비교 규칙: 행 집합이 같으면 정답. 숫자는 소수 2자리로 반올림, 컬럼 이름과 순서는 무시하고 값만 본다.
"""

from __future__ import annotations

import csv
import json
import os
import sys
from decimal import Decimal, InvalidOperation

import psycopg

HERE = os.path.dirname(os.path.abspath(__file__))
QIDS = [31, 32, 33, 35, 39, 40, 41, 46]


def norm(v) -> str:
    if v is None or v == "":
        return ""
    try:
        return str(Decimal(str(v)).quantize(Decimal("0.01")))
    except (InvalidOperation, ValueError):
        return str(v).strip()


def rows_key(rows) -> list[tuple[str, ...]]:
    return sorted(tuple(sorted(norm(x) for x in r)) for r in rows)


def main() -> None:
    out = sys.argv[1]
    qfile = sys.argv[2] if len(sys.argv) > 2 else os.path.join(HERE, "..", "ch08", "questions.json")
    qs = {q["id"]: q for q in json.load(open(qfile, encoding="utf-8"))}
    ok = 0
    with psycopg.connect(os.environ["WWI_DSN"]) as conn:
        for qid in QIDS:
            path = os.path.join(out, f"q{qid}.csv")
            if not os.path.exists(path):
                print(f"Q{qid}: (답 없음)")
                continue
            with conn.cursor() as cur:
                cur.execute(qs[qid]["sql"])
                gold = cur.fetchall()
            pred = list(csv.reader(open(path, encoding="utf-8")))[1:]
            same = rows_key(gold) == rows_key(pred)
            ok += same
            print(f"Q{qid}: {'OK' if same else 'DIFF'}  gold={rows_key(gold)[:2]}  pred={rows_key(pred)[:2]}")
    print(f"correct {ok}/{len(QIDS)}")


if __name__ == "__main__":
    main()
