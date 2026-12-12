"""7-2 실습: 업무 정의를 지표 정의(SqlAttribute)로 Auto Ontology에 추가한다.

    pip install pyyaml
    export AUTO_ONTOLOGY_URL=http://localhost:3000
    export AUTO_ONTOLOGY_API_TOKEN=auto_ontology_...    # 웹 UI 사용자 메뉴 → API Tokens
    python seed_definitions.py business_definitions_v2.json --db <카탈로그 DB id>            # API로 추가
    python seed_definitions.py business_definitions_v2.json --db <카탈로그 DB id> --certify  # 인증 표시
    python seed_definitions.py business_definitions_v2.json --db <카탈로그 DB id> --uncertify  # 인증 해제
    python seed_definitions.py business_definitions_v2.json --db <카탈로그 DB id> --delete   # 삭제
    python seed_definitions.py business_definitions_v2.json --db <카탈로그 DB id> --via-import  # 가져오기로 추가
    python seed_definitions.py business_definitions_v2.json --md defs.md   # 같은 문장으로 A1용 문서 생성

정의를 붙일 개념은 둘 중 하나로 지정한다.
- "table": "sales.invoicelines" — 그 테이블을 나타내는 개념. 개념 이름은 LLM이 지어 실행마다 달라질 수
  있으므로 이쪽을 권한다.
- "term": "Invoice Line" — 개념 이름. 같은 이름의 개념이 여러 DB에 있을 수 있다.

개념은 --db로 지정한 DB(또는 --via-import 파일의 DB) 안에서만 찾는다. --db 없이 이름으로 찾다가
같은 이름이 여러 개면 고르지 않고 실패로 처리한다. 하나라도 못 붙이면 종료 코드 1로 끝난다.
SQL은 서버가 카탈로그에 대해 검증한 뒤 저장하고, 저장과 동시에 의미 색인에 임베딩된다.

--via-import는 가져오기 직전에 --db의 모델을 새로 내보내 거기에 정의를 덧붙인다. 예전에 내보낸 파일을
쓰면(--via-import 파일) 그 뒤에 바꾼 관계 설정(7-1의 use_in_join_paths 등)이 파일 시점으로 되돌아간다.
같은 이름이 이미 있으면 건너뛴다(실패가 아님).
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
import urllib.error
import urllib.request
import uuid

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


def export_model(db_id: str) -> dict:
    import yaml  # PyYAML

    req = urllib.request.Request(
        BASE + "/api/model/export", method="POST",
        data=json.dumps({"databases": [db_id]}).encode(),
        headers={"x-api-key": TOKEN, "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=600) as r:
        return yaml.safe_load(r.read())


class TermIndex:
    """정의의 "table" 또는 "term"을 개념 id로 바꾼다. 못 찾으면 (None, 이유)를 돌려준다."""

    def __init__(self, model: dict | None):
        self.by_table: dict[str, str] = {}
        self.by_name: dict[str, list[str]] = {}
        if model is None:  # --db 없이: 전체 개념을 이름으로만 찾는다
            _, d = call("GET", "/api/terms?limit=500")
            for t in d.get("terms", []):
                self.by_name.setdefault(t["name"], []).append(t["id"])
            self.scoped = False
            return
        self.scoped = True
        tables: dict[str, str] = {}  # 테이블 id → "스키마.테이블"
        for db in model["data_layer"]["databases"]:
            for s in db.get("schemas", []):
                for t in s.get("tables", []):
                    tables[t["id"]] = f"{s['name']}.{t['name']}"
        for t in model["semantic_layer"]["terms"]:
            self.by_name.setdefault(t["name"], []).append(t["id"])
            for table_id in t.get("represents", []):
                if table_id in tables:
                    self.by_table[tables[table_id]] = t["id"]

    def resolve(self, it: dict) -> tuple[str | None, str]:
        if it.get("table"):
            if not self.scoped:
                return None, "\"table\"로 지정한 정의는 --db 또는 --via-import가 필요합니다"
            tid = self.by_table.get(it["table"])
            return (tid, it["table"]) if tid else (None, f"테이블 {it['table']!r}의 개념이 없습니다")
        ids = self.by_name.get(it["term"], [])
        if len(ids) == 1:
            return ids[0], it["term"]
        if not ids:
            return None, f"개념 {it['term']!r}이 없습니다"
        return None, f"개념 {it['term']!r}이 {len(ids)}개입니다 (여러 DB에 같은 이름) — --db로 DB를 지정하세요"


def existing_sql_attributes(term_id: str) -> dict[str, dict]:
    _, d = call("GET", f"/api/terms/{term_id}/sql-attributes?limit=100")
    rows = d.get("data", d) if isinstance(d, dict) else d
    return {r["name"]: r for r in rows}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("definitions")
    ap.add_argument("--db", metavar="DB_ID", help="정의를 붙일 원본 DB의 카탈로그 id (catalog_database.id)")
    ap.add_argument("--md", help="A1용 업무 정의 문서를 같은 문장으로 생성")
    ap.add_argument("--certify", action="store_true", help="추가한 지표 정의를 인증 표시")
    ap.add_argument("--uncertify", action="store_true", help="지표 정의의 인증 표시를 해제 (7-3 비교 실험)")
    ap.add_argument("--delete", action="store_true", help="같은 이름의 지표 정의를 삭제")
    ap.add_argument("--via-import", metavar="EXPORTED_YAML", nargs="?", const="",
                    help="API 대신 모델 가져오기로 추가 (커넥터가 여러 개일 때의 우회, 7-2 참고). "
                         "파일을 주지 않으면 --db의 모델을 지금 내보내 쓴다(권장)")
    a = ap.parse_args()
    items = json.load(open(a.definitions, encoding="utf-8"))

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
    if a.via_import is not None:
        if a.via_import:
            import yaml  # PyYAML

            print(f"주의: {a.via_import}를 가져오면 그 파일 이후에 바꾼 관계 설정이 되돌아갑니다")
            model = yaml.safe_load(open(a.via_import, encoding="utf-8"))
        elif a.db:
            model = export_model(a.db)
        else:
            sys.exit("--via-import에는 --db <카탈로그 DB id> 또는 내보낸 YAML 파일이 필요합니다")
        failed = import_definitions(items, model)
    else:
        failed = apply_via_api(items, a)
    if failed:
        print(f"\n실패 {failed}건 — 위의 FAIL 줄을 확인하세요")
        sys.exit(1)


def apply_via_api(items: list[dict], a: argparse.Namespace) -> int:
    index = TermIndex(export_model(a.db) if a.db else None)
    failed = 0
    for it in items:
        tid, where = index.resolve(it)
        if tid is None:
            print(f"FAIL {it['name']}: {where}")
            failed += 1
            continue
        have = existing_sql_attributes(tid)
        if a.delete:
            if it["name"] in have:
                code, _ = call("DELETE", f"/api/sql-attributes/{have[it['name']]['id']}")
                print(f"delete {code}: {it['name']}")
                failed += code >= 300
            continue
        if a.certify or a.uncertify:
            row = have.get(it["name"])
            if row is None:
                print(f"FAIL {it['name']}: 인증을 바꿀 지표 정의가 없습니다")
                failed += 1
                continue
            code, _ = call("PATCH", f"/api/sql-attributes/{row['id']}", {"certified": bool(a.certify)})
            print(f"{'certify' if a.certify else 'uncertify'} {code}: {it['name']}")
            failed += code >= 300
            continue
        if it["name"] in have:
            print(f"skip (exists): {it['name']}")
            continue
        code, d = call("POST", "/api/sql-attributes", {
            "name": it["name"], "description": it["description"],
            "expression": it["sql"], "term_id": tid,
        })
        print(f"create {code}: {it['name']} -> {where}" + ("" if code < 300 else f"  {str(d)[:200]}"))
        failed += code >= 300
    return failed


def import_definitions(items: list[dict], doc: dict) -> int:
    """내보낸 모델 YAML에 지표 정의를 덧붙여 replace=false로 가져온다.

    가져오기는 지표 정의가 연결된 개념의 DB 이름을 찾아 색인에 함께 기록한다.
    (API로 만들면 커넥터가 여러 개일 때 DB 이름이 비어 에이전트 검색에서 빠진다.)
    """
    import yaml  # PyYAML

    index = TermIndex(doc)
    manual = doc["semantic_layer"].setdefault("sql_attributes", {}).setdefault("manual", [])
    have = {m["name"] for m in manual}
    failed = added = 0
    for it in items:
        if it["name"] in have:
            print(f"skip (exists): {it['name']}")
            continue
        tid, where = index.resolve(it)
        if tid is None:
            print(f"FAIL {it['name']}: {where}")
            failed += 1
            continue
        manual.append({"id": str(uuid.uuid4()), "name": it["name"], "description": it["description"],
                       "sql": it["sql"], "sql_column_is": [], "term_id": tid})
        print(f"add: {it['name']} -> {where}")
        added += 1
    if failed:  # 일부만 넣으면 다시 실행할 때 헷갈리므로 아무것도 가져오지 않는다
        print("가져오기를 하지 않았습니다")
        return failed
    if not added:
        return 0
    body = yaml.safe_dump(doc, allow_unicode=True, sort_keys=False).encode()
    boundary = uuid.uuid4().hex
    data = (f"--{boundary}\r\nContent-Disposition: form-data; name=\"file\"; filename=\"model.yaml\"\r\n"
            f"Content-Type: application/x-yaml\r\n\r\n").encode() + body + f"\r\n--{boundary}--\r\n".encode()
    req = urllib.request.Request(BASE + "/api/model/import?replace=false&embed=true", method="POST", data=data,
                                 headers={"x-api-key": TOKEN,
                                          "Content-Type": f"multipart/form-data; boundary={boundary}"})
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=600) as r:
                summary = json.loads(r.read())["summary"]
            break
        except urllib.error.HTTPError as e:
            body = e.read().decode("utf-8", "replace")
            if e.code == 503 and attempt < 2:  # 다른 가져오기가 진행 중
                print("가져오기가 진행 중이라 5초 뒤 다시 시도합니다")
                time.sleep(5)
                continue
            print(f"FAIL 가져오기 HTTP {e.code}: {body[:500]}")
            if e.code == 409:
                print("같은 이름의 지표 정의가 이미 있습니다(다른 DB 포함). --delete로 지우거나 이름을 바꾸세요")
            return 1
    print("created:", summary["created"], "embeddings:", summary.get("embeddings"))
    return 0


if __name__ == "__main__":
    main()
