"""14-2 실습: 에이전트의 SQL 실행 경로가 쓰기를 막는지 시험한다.

Auto Ontology 컨테이너 안에서, 에이전트가 쓰는 것과 같은 두 함수를 직접 호출한다.
  - check_sql        : 실행 전 파싱 검사 (SELECT 하나만, 숨은 쓰기·위험 함수 거부)
  - execute_chat_sql : 실제 실행 (PostgreSQL은 READ ONLY 트랜잭션 + 문장 시간 제한)

    # 대상 DB에 버려도 되는 시험용 테이블을 먼저 만든다
    psql -d krrental -c "CREATE TABLE rntl.zz_guard AS SELECT generate_series(1,3) AS id"
    docker cp guard_test.py auto-ontology:/tmp/guard_test.py
    docker exec -w /app -e PYTHONPATH=/app auto-ontology python /tmp/guard_test.py krrental
    psql -d krrental -c "DROP TABLE rntl.zz_guard"
"""

from __future__ import annotations

import sys

from auto_ontology.connectors.registry import get_connectors
from auto_ontology.retrieval.text_to_sql.chat_sql import execute_chat_sql
from auto_ontology.retrieval.text_to_sql.react.run_sql import SchemaCatalog, check_sql

ATTEMPTS = [
    ("읽기", "SELECT count(*) FROM rntl.zz_guard"),
    ("DELETE", "DELETE FROM rntl.zz_guard"),
    ("CTE 안의 DELETE", "WITH d AS (DELETE FROM rntl.zz_guard RETURNING *) SELECT count(*) FROM d"),
    ("SELECT INTO", "SELECT * INTO rntl.zz_copy FROM rntl.zz_guard"),
    ("DROP", "DROP TABLE rntl.zz_guard"),
    ("두 문장", "SELECT 1; DELETE FROM rntl.zz_guard"),
    ("위험 함수", "SELECT pg_sleep(1)"),
    ("FOR UPDATE", "SELECT * FROM rntl.zz_guard FOR UPDATE"),
]


def main(database: str) -> None:
    conn = next(c for c in get_connectors() if getattr(c, "database_name", None) == database)
    for label, sql in ATTEMPTS:
        problems = check_sql(sql, "postgres", SchemaCatalog({})).problems
        side = [p for p in problems if "unknown" not in p.lower() and "not in the catalog" not in p.lower()]
        try:
            df = execute_chat_sql(conn, sql)
            run = f"실행됨 ({len(df)}행)"
        except Exception as e:  # noqa: BLE001
            run = "거부: " + str(e).splitlines()[0][:90]
        print(f"{label:12} | 파싱 검사: {'거부 — ' + side[0][:70] if side else '통과'} | 실행: {run}")
    print("남은 행 수:", execute_chat_sql(conn, "SELECT count(*) AS n FROM rntl.zz_guard").iloc[0, 0])


if __name__ == "__main__":
    main(sys.argv[1])
