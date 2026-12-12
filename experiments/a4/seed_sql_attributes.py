"""A4b 실험: 업무 정의를 SqlAttribute(지표 정의)로 온톨로지에 추가한다.

auto-ontology-eval 저장소 루트에서 실행한다(그 저장소의 .env와 가상환경 사용).

    uv run python seed_sql_attributes.py wwi_business_definitions.json

정의마다 "term" 필드에 적힌 Term(자동 생성된 테이블 개념)에 연결한다.
SQL은 카탈로그에 대해 검증한 뒤 저장되고, 저장과 동시에 임베딩된다.
이미 같은 이름이 있으면 건너뛴다.
"""

from __future__ import annotations

import json
import sys

try:  # 평가 저장소 7777b82 이후 패키지 이름
    from auto_ontology_eval.env import load_env
except ImportError:  # e727e4d(이 책 9장 실측) 패키지 이름
    from ontology_sql_eval.env import load_env

load_env()

from sqlalchemy import select  # noqa: E402

from auto_ontology.dal import schema as s  # noqa: E402
from auto_ontology.dal.session import store  # noqa: E402
from auto_ontology.server.sql_attributes.service import (  # noqa: E402
    SqlAttributeNameConflict,
    create_sql_attribute,
)


def term_ids_by_name() -> dict[str, str]:
    rows = store().query_read(select(s.term.c.id, s.term.c.name))
    return {r["name"]: r["id"] for r in rows}


def main(path: str) -> None:
    items = json.load(open(path, encoding="utf-8"))
    terms = term_ids_by_name()
    for item in items:
        term_id = terms.get(item["term"])
        if term_id is None:
            print(f"skip (no term {item['term']!r}): {item['name']}")
            continue
        try:
            row = create_sql_attribute(
                name=item["name"],
                description=item["description"],
                expression=item["sql"],
                term_id=term_id,
            )
        except SqlAttributeNameConflict:
            print(f"skip (exists): {item['name']}")
            continue
        print(f"created: {item['name']} -> {row['term_name']}  db={row['database_name']}")


if __name__ == "__main__":
    main(sys.argv[1])
