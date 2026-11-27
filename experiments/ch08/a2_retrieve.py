"""A2 맥락 검색: 질문마다 Auto Ontology 의미 색인을 벡터 검색해 상위 항목을 저장한다.

Auto Ontology 컨테이너 안에서 실행한다 (제품 코드와 설정을 그대로 쓰기 위해).

    docker cp questions.json auto-ontology:/tmp/questions.json
    docker cp a2_retrieve.py auto-ontology:/tmp/a2_retrieve.py
    docker exec -w /app -e PYTHONPATH=/app auto-ontology \
        python /tmp/a2_retrieve.py /tmp/questions.json /tmp/a2_hits.json [대상 DB, 기본 wideworldimporters]
    docker cp auto-ontology:/tmp/a2_hits.json .

에이전트 루프나 LLM 필터 없이, 제품의 search_semantic_index로 라벨별 상위 k개만 가져온다.
검색은 결정적이므로 한 번만 돌리고 세 번의 반복 실행이 같은 맥락을 쓴다.
"""

from __future__ import annotations

import json
import sys

from auto_ontology.catalog.constants import Labels
from auto_ontology.retrieval.data_access.semantic_search import search_semantic_index
from auto_ontology.semantic.constants import LABEL_COLUMN_ATTRIBUTE, LABEL_SQL_ATTRIBUTE, LABEL_TERM
from auto_ontology.utils.retriever import get_semantic_objects_retriever

DATABASE = "wideworldimporters"
PER_LABEL_K = {LABEL_TERM: 3, LABEL_COLUMN_ATTRIBUTE: 10, LABEL_SQL_ATTRIBUTE: 5, Labels.CUSTOM_ANALYSIS: 3}


def main(src: str, dst: str, database: str = DATABASE) -> None:
    retriever = get_semantic_objects_retriever()
    out = {}
    for q in json.load(open(src, encoding="utf-8")):
        hits = search_semantic_index(
            retriever,
            q["question"],
            label_filter=list(PER_LABEL_K),
            per_label_k=PER_LABEL_K,
            database_name=database,
        )
        out[str(q["id"])] = [
            {k: h.get(k) for k in ("label", "id", "name", "text", "score", "schema_name")} for h in hits
        ]
    with open(dst, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1, default=str)
    print(f"{len(out)} questions → {dst}")


if __name__ == "__main__":
    main(*sys.argv[1:4])
