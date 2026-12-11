"""7-1 실습: 의미 관계(semantic FK)의 조인 경로 사용 여부를 모델 내보내기·가져오기로 바꾼다.

    export AUTO_ONTOLOGY_URL=http://localhost:3000
    export AUTO_ONTOLOGY_API_TOKEN=auto_ontology_...    # 관리자 계정의 토큰
    python edit_join_paths.py <카탈로그 DB id> --column lasteditedby --dry-run   # 바꿀 관계만 출력
    python edit_join_paths.py <카탈로그 DB id> --column lasteditedby             # 끄고 가져오기
    python edit_join_paths.py <카탈로그 DB id> --column lasteditedby --on        # 다시 켜기

카탈로그 DB id는 카탈로그 DB에서 조회한다:  SELECT id, name FROM catalog_database;
내보낸 원본은 model_before.yaml, 고친 파일은 model_edited.yaml로 남긴다.
의미 관계를 고치는 API·화면이 없어서(c96048c 기준) 이 방법을 쓴다. PyYAML이 필요하다.
주의: 의미 모델 컴파일(시작 시 + 24시간마다)이 조인 기본값을 다시 골라 이 수정을 되돌린다.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.error
import urllib.request
import uuid

import yaml  # PyYAML

BASE = os.environ.get("AUTO_ONTOLOGY_URL", "http://localhost:3000").rstrip("/")
TOKEN = os.environ.get("AUTO_ONTOLOGY_API_TOKEN", "")


def export_model(db_id: str) -> bytes:
    req = urllib.request.Request(
        BASE + "/api/model/export", method="POST",
        data=json.dumps({"databases": [db_id]}).encode(),
        headers={"x-api-key": TOKEN, "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=600) as r:
        return r.read()


def import_model(body: bytes) -> dict:
    boundary = uuid.uuid4().hex
    data = (f"--{boundary}\r\nContent-Disposition: form-data; name=\"file\"; filename=\"model.yaml\"\r\n"
            f"Content-Type: application/x-yaml\r\n\r\n").encode() + body + f"\r\n--{boundary}--\r\n".encode()
    req = urllib.request.Request(
        BASE + "/api/model/import?replace=false&embed=true", method="POST", data=data,
        headers={"x-api-key": TOKEN, "Content-Type": f"multipart/form-data; boundary={boundary}"},
    )
    try:
        with urllib.request.urlopen(req, timeout=600) as r:
            return json.loads(r.read())
    except urllib.error.HTTPError as e:
        # 409: 다른 id로 같은 이름 항목이 있음, 422: 모델 검증 실패, 503: 다른 가져오기가 진행 중
        sys.exit(f"가져오기 실패 HTTP {e.code}: {e.read().decode('utf-8', 'replace')[:500]}")


def column_names(data_layer) -> dict[str, tuple[str, str]]:
    """data_layer 안의 모든 테이블을 돌며 컬럼 id → (테이블, 컬럼) 표를 만든다."""
    cols: dict[str, tuple[str, str]] = {}

    def walk(o):
        if isinstance(o, dict):
            if "columns" in o and "name" in o:
                for c in o["columns"]:
                    cols[c["id"]] = (o["name"], c["name"])
            for v in o.values():
                walk(v)
        elif isinstance(o, list):
            for v in o:
                walk(v)

    walk(data_layer)
    return cols


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("db_id", help="catalog_database.id")
    ap.add_argument("--column", required=True, help="이 이름의 컬럼에서 나가는 관계를 고른다")
    ap.add_argument("--on", action="store_true", help="끄는 대신 다시 켠다")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    if not TOKEN:
        sys.exit("AUTO_ONTOLOGY_API_TOKEN is not set")

    raw = export_model(a.db_id)
    open("model_before.yaml", "wb").write(raw)
    doc = yaml.safe_load(raw)
    cols = column_names(doc["data_layer"])
    fks = doc["semantic_layer"]["semantic_fks"]
    want = bool(a.on)

    picked = [f for f in fks if cols.get(f["column_id"], ("", ""))[1] == a.column]
    changed = 0
    for f in picked:
        if f.get("use_in_join_paths", True) != want:
            f["use_in_join_paths"] = want
            changed += 1
    on = sum(1 for f in fks if f.get("use_in_join_paths", True))
    print(f"semantic FK {len(fks)} / column {a.column!r}: {len(picked)} / changed: {changed}")
    print(f"after edit: use_in_join_paths true {on}, false {len(fks) - on}")

    body = yaml.safe_dump(doc, allow_unicode=True, sort_keys=False).encode()
    open("model_edited.yaml", "wb").write(body)
    if a.dry_run or changed == 0:
        return
    print("import:", import_model(body).get("summary"))


if __name__ == "__main__":
    main()
