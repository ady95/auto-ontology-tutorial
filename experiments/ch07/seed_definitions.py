"""7-2 실습: 업무 정의를 지표 정의(SqlAttribute)로 Auto Ontology에 추가한다.

    export AUTO_ONTOLOGY_URL=http://localhost:3000
    export AUTO_ONTOLOGY_API_TOKEN=auto_ontology_...    # 웹 UI 사용자 메뉴 → API Tokens
    python seed_definitions.py business_definitions_v2.json            # 추가
    python seed_definitions.py business_definitions_v2.json --md defs.md  # 같은 문장으로 A1용 문서도 생성
    python seed_definitions.py business_definitions_v2.json --certify     # 추가한 정의를 인증 표시

정의마다 "term"에 적힌 개념에 연결한다. SQL은 서버가 카탈로그에 대해 검증한 뒤 저장하고,
저장과 동시에 의미 색인에 임베딩된다. 같은 이름이 이미 있으면 건너뛴다.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.error
import urllib.request

BASE = os.environ.get("AUTO_ONTOLOGY_URL", "http://localhost:3000").rstrip("/")
TOKEN = os.environ.get("AUTO_ONTOLOGY_API_TOKEN", "")


def call(method: str, path: str, body: dict | None = None) -> tuple[int, dict]:
    req = urllib.request.Request(
        BASE + path,
        method=method,
        data=json.dumps(body).encode() if body is not None else None,
        headers={"x-api-key": TOKEN, "Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            return r.status, json.loads(r.read() or b"{}")
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read() or b"{}")


def term_ids() -> dict[str, str]:
    _, d = call("GET", "/api/terms?limit=100")
    return {t["name"]: t["id"] for t in d["terms"]}


def existing_sql_attributes(term_id: str) -> dict[str, dict]:
    _, d = call("GET", f"/api/terms/{term_id}/sql-attributes?limit=100")
    rows = d.get("data", d) if isinstance(d, dict) else d
    return {r["name"]: r for r in rows}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("definitions")
    ap.add_argument("--md", help="A1용 업무 정의 문서를 같은 문장으로 생성")
    ap.add_argument("--certify", action="store_true", help="추가한 지표 정의를 인증 표시")
    ap.add_argument("--delete", action="store_true", help="같은 이름의 지표 정의를 삭제")
    ap.add_argument("--via-import", metavar="EXPORTED_YAML",
                    help="API 대신 모델 가져오기로 추가 (커넥터가 여러 개일 때의 우회, 7-2 참고)")
    a = ap.parse_args()
    items = json.load(open(a.definitions, encoding="utf-8"))
    if a.via_import:
        return import_definitions(items, a.via_import)

    if a.md:
        with open(a.md, "w", encoding="utf-8") as f:
            f.write("# Wide World Importers — Business Definitions\n\n")
            f.write("These are the company's standard definitions for reporting. "
                    "Apply them whenever a question uses one of these terms.\n\n")
            for i, it in enumerate(items, 1):
                f.write(f"{i}. **{it['name']}**: {it['description']}\n")
        print(f"wrote {a.md}")
        return

    if not TOKEN:
        sys.exit("AUTO_ONTOLOGY_API_TOKEN is not set")
    terms = term_ids()
    for it in items:
        tid = terms.get(it["term"])
        if tid is None:
            print(f"skip (no term {it['term']!r}): {it['name']}")
            continue
        have = existing_sql_attributes(tid)
        if a.delete:
            if it["name"] in have:
                code, _ = call("DELETE", f"/api/sql-attributes/{have[it['name']]['id']}")
                print(f"delete {code}: {it['name']}")
            continue
        if a.certify:
            row = have.get(it["name"])
            if row is None:
                print(f"skip (not found): {it['name']}")
                continue
            code, _ = call("PATCH", f"/api/sql-attributes/{row['id']}", {"certified": True})
            print(f"certify {code}: {it['name']}")
            continue
        if it["name"] in have:
            print(f"skip (exists): {it['name']}")
            continue
        code, d = call("POST", "/api/sql-attributes", {
            "name": it["name"], "description": it["description"],
            "expression": it["sql"], "term_id": tid,
        })
        print(f"create {code}: {it['name']} -> {it['term']}" + ("" if code < 300 else f"  {str(d)[:200]}"))


def import_definitions(items: list[dict], exported_yaml: str) -> None:
    """내보낸 모델 YAML에 지표 정의를 덧붙여 replace=false로 가져온다.

    가져오기는 지표 정의가 연결된 개념의 DB 이름을 찾아 색인에 함께 기록한다.
    (API로 만들면 커넥터가 여러 개일 때 DB 이름이 비어 에이전트 검색에서 빠진다.)
    """
    import uuid

    import yaml  # PyYAML

    if not TOKEN:
        sys.exit("AUTO_ONTOLOGY_API_TOKEN is not set")
    doc = yaml.safe_load(open(exported_yaml, encoding="utf-8"))
    terms = {t["name"]: t["id"] for t in doc["semantic_layer"]["terms"]}
    manual = doc["semantic_layer"].setdefault("sql_attributes", {}).setdefault("manual", [])
    have = {m["name"] for m in manual}
    for it in items:
        if it["name"] in have or it["term"] not in terms:
            print(f"skip: {it['name']}")
            continue
        manual.append({"id": str(uuid.uuid4()), "name": it["name"], "description": it["description"],
                       "sql": it["sql"], "sql_column_is": [], "term_id": terms[it["term"]]})
    body = yaml.safe_dump(doc, allow_unicode=True, sort_keys=False).encode()
    boundary = uuid.uuid4().hex
    data = (f"--{boundary}\r\nContent-Disposition: form-data; name=\"file\"; filename=\"model.yaml\"\r\n"
            f"Content-Type: application/x-yaml\r\n\r\n").encode() + body + f"\r\n--{boundary}--\r\n".encode()
    req = urllib.request.Request(BASE + "/api/model/import?replace=false&embed=true", method="POST", data=data,
                                 headers={"x-api-key": TOKEN,
                                          "Content-Type": f"multipart/form-data; boundary={boundary}"})
    with urllib.request.urlopen(req, timeout=600) as r:
        summary = json.loads(r.read())["summary"]
    print("created:", summary["created"], "embeddings:", summary.get("embeddings"))


if __name__ == "__main__":
    main()
