"""A4 실험: 업무 정의를 CustomAnalysis로 온톨로지에 추가한다.

auto-ontology-eval 저장소 루트에서 실행한다(그 저장소의 .env와 가상환경 사용).

    uv run python seed_custom_analyses.py wwi_business_definitions.json

정의 하나마다 SQL을 카탈로그에 대해 검증한 뒤 저장하고, 마지막에 한 번에 임베딩한다.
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

from auto_ontology.dal.custom_analyses import (  # noqa: E402
    CustomAnalysisNameConflict,
    embed_custom_analyses,
    fetch_database_name_for_analysis,
)
from auto_ontology.server.custom_analyses.service import (  # noqa: E402
    create_custom_analysis,
)
from auto_ontology.utils import get_embed_params  # noqa: E402
from auto_ontology.vdb import get_semantic_vdb  # noqa: E402


def main(path: str) -> None:
    items = json.load(open(path, encoding="utf-8"))
    created = []
    for item in items:
        try:
            row = create_custom_analysis(
                item["name"], item["description"], item["sql"], embed=False
            )
        except CustomAnalysisNameConflict:
            print(f"skip (exists): {item['name']}")
            continue
        db = fetch_database_name_for_analysis(row["id"])
        print(f"created: {item['name']}  db={db}")
        created.append((row["id"], db))

    vdb = get_semantic_vdb()
    params = get_embed_params()
    for analysis_id, db in created:
        embed_custom_analyses(params, vdb, analysis_id=analysis_id, database_name=db)
    print(f"embedded {len(created)} analyses")


if __name__ == "__main__":
    main(sys.argv[1])
