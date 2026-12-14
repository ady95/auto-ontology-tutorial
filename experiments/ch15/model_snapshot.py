"""운영 온톨로지 변경 관리: 의미 모델 스냅숏을 떠 두고 두 스냅숏을 비교한다 (15-3).

    export AUTO_ONTOLOGY_URL=http://localhost:3000
    export AUTO_ONTOLOGY_API_TOKEN=auto_ontology_...
    python model_snapshot.py snap <카탈로그 DB id> --out before.json   # 컴파일 전
    (재시작·24시간 컴파일·업그레이드 등)
    python model_snapshot.py snap <카탈로그 DB id> --out after.json
    python model_snapshot.py diff before.json after.json              # 무엇이 남고 무엇이 되돌아갔나
    python model_snapshot.py diff before.json after.json --fail-on-change   # 바뀐 것이 있으면 종료 코드 1

스냅숏은 모델 내보내기(POST /api/model/export)와 개념별 지표 정의 조회로 만든다.
내보낸 YAML에는 인증 표시가 없으므로, 지표 정의의 인증 여부는 API로 따로 읽는다.
PyYAML이 필요하다.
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


def call(method: str, path: str, body: dict | None = None):
    req = urllib.request.Request(
        BASE + path, method=method,
        data=json.dumps(body).encode() if body is not None else None,
        headers={"x-api-key": TOKEN, "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=600) as r:
        return r.read()


def normalize(doc: dict) -> dict:
    """내보낸 모델을 사람이 비교하기 쉬운 이름 기반 사전으로 바꾼다."""
    cols: dict[str, str] = {}      # 컬럼 id → "테이블.컬럼"
    tables: dict[str, str] = {}    # 테이블 id → "스키마.테이블"
    col_desc: dict[str, str] = {}
    for db in doc["data_layer"]["databases"]:
        for s in db.get("schemas", []):
            for t in s.get("tables", []):
                tables[t["id"]] = f"{s['name']}.{t['name']}"
                for c in t.get("columns", []):
                    key = f"{t['name']}.{c['name']}"
                    cols[c["id"]] = key
                    col_desc[key] = c.get("description") or ""
    sem = doc["semantic_layer"]
    terms, attr_desc, attr_term = {}, {}, {}
    for t in sem.get("terms", []):
        terms[t["name"]] = sorted(tables.get(x, x) for x in t.get("represents", []))
        for a in t.get("columns_attributes", []):
            attr_desc[f"{t['name']}.{a['name']}"] = a.get("description") or ""
            attr_term[a["id"]] = t["name"]
    relations = {}
    for f in sem.get("semantic_fks", []):
        key = f"{cols.get(f['column_id'], f['column_id'])} -> {attr_term.get(f['column_attribute_id'], '?')}"
        # 같은 컬럼에서 같은 개념으로 가는 관계가 여럿이면 번호를 붙인다
        k, i = key, 2
        while k in relations:
            k, i = f"{key} #{i}", i + 1
        relations[k] = bool(f.get("use_in_join_paths", True))
    sql_attrs = {}
    for kind, items in (sem.get("sql_attributes") or {}).items():
        for x in items or []:
            sql_attrs[x.get("name", x.get("id"))] = {"kind": kind, "sql": x.get("sql") or x.get("expression") or ""}
    return {"terms": terms, "column_descriptions": col_desc, "attribute_descriptions": attr_desc,
            "relations": relations, "sql_attributes": sql_attrs}


def certified_flags(doc: dict) -> dict[str, bool]:
    """개념마다 지표 정의 목록을 조회해 이름 → 인증 여부를 모은다."""
    flags: dict[str, bool] = {}
    for t in doc["semantic_layer"].get("terms", []):
        try:
            d = json.loads(call("GET", f"/api/terms/{t['id']}/sql-attributes?limit=100") or b"[]")
        except urllib.error.HTTPError:
            continue
        rows = d.get("data", d) if isinstance(d, dict) else d
        for r in rows or []:
            flags[r["name"]] = bool(r.get("certified"))
    return flags


def snap(a) -> None:
    import yaml  # PyYAML
    if not TOKEN:
        sys.exit("AUTO_ONTOLOGY_API_TOKEN is not set")
    doc = yaml.safe_load(call("POST", "/api/model/export", {"databases": [a.db_id]}))
    out = normalize(doc)
    for name, flag in certified_flags(doc).items():
        out["sql_attributes"].setdefault(name, {"kind": "?", "sql": ""})["certified"] = flag
    json.dump(out, open(a.out, "w", encoding="utf-8"), ensure_ascii=False, indent=1, sort_keys=True)
    on = sum(out["relations"].values())
    print(f"{a.out}: 개념 {len(out['terms'])}, 속성 {len(out['attribute_descriptions'])}, "
          f"관계 {len(out['relations'])} (조인 경로 켜짐 {on} / 꺼짐 {len(out['relations']) - on}), "
          f"지표 정의 {len(out['sql_attributes'])} (인증 "
          f"{sum(1 for v in out['sql_attributes'].values() if v.get('certified'))})")


def diff(a) -> None:
    x = json.load(open(a.before, encoding="utf-8"))
    y = json.load(open(a.after, encoding="utf-8"))
    changed_total = 0

    def section(title, before: dict, after: dict, show=lambda k, b, c: f"{k}: {b!r} → {c!r}"):
        nonlocal changed_total
        added = sorted(set(after) - set(before))
        removed = sorted(set(before) - set(after))
        changed = sorted(k for k in set(before) & set(after) if before[k] != after[k])
        changed_total += len(added) + len(removed) + len(changed)
        print(f"\n## {title}: 추가 {len(added)} / 삭제 {len(removed)} / 변경 {len(changed)}")
        for k in changed[: a.limit]:
            print("  ~ " + show(k, before[k], after[k]))
        for k in added[: a.limit]:
            print(f"  + {k}")
        for k in removed[: a.limit]:
            print(f"  - {k}")

    section("개념", x["terms"], y["terms"])
    section("컬럼 설명", x["column_descriptions"], y["column_descriptions"],
            lambda k, b, c: f"{k}: 설명 바뀜 ({len(b)}자 → {len(c)}자)")
    section("속성 설명", x["attribute_descriptions"], y["attribute_descriptions"],
            lambda k, b, c: f"{k}: 설명 바뀜 ({len(b)}자 → {len(c)}자)")
    section("관계 조인 경로 사용", x["relations"], y["relations"],
            lambda k, b, c: f"{k}: {'켜짐' if b else '꺼짐'} → {'켜짐' if c else '꺼짐'}")
    section("지표 정의", x["sql_attributes"], y["sql_attributes"],
            lambda k, b, c: f"{k}: " + ", ".join(
                f"{f} {b.get(f)!r}→{c.get(f)!r}" for f in ("sql", "certified") if b.get(f) != c.get(f)))
    if a.fail_on_change and changed_total:
        sys.exit(1)


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("snap")
    s.add_argument("db_id", help="catalog_database.id")
    s.add_argument("--out", required=True)
    d = sub.add_parser("diff")
    d.add_argument("before")
    d.add_argument("after")
    d.add_argument("--limit", type=int, default=40, help="종류별로 보여 줄 최대 줄 수")
    d.add_argument("--fail-on-change", action="store_true")
    a = p.parse_args()
    snap(a) if a.cmd == "snap" else diff(a)


if __name__ == "__main__":
    main()
