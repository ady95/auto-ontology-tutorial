"""13-1 실습: 업무 문서에서 업무 정의(개념·규칙)를 추출해 지표 정의 후보 JSON으로 만든다.

    python extract_rules.py docs/ --out extracted_r1.json

LLM에 주는 것
  - docs/ 아래 문서 전부 (파일 이름과 함께)
  - 스키마 덤프 (SCHEMA_DUMP, 12장과 같은 pg_dump)
  - 공통코드 값 (대상 DB의 rntl.tb_cmm_cd를 조회)
  - 연결할 수 있는 개념 이름 (Auto Ontology 카탈로그에서 대상 DB의 Term 조회)
LLM이 돌려주는 것 (정의마다)
  name, term, description, sql, sources(문서·조항), conflict(문서끼리 다르게 정의했는지, 무엇을 골랐고 왜)
추출 뒤 각 SQL을 대상 DB에서 실행해 검증 결과(sql_ok, sql_error)를 덧붙인다.

환경 변수: CONNECTION_STRINGS(대상 DB), CATALOG_DSN, SCHEMA_DUMP, LLM_BASE_URL, LLM_API_KEY, LLM_MODEL
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time

import psycopg
from openai import OpenAI

DATABASE = "krrental"
PROMPT = """You are building a business glossary for a company's database.
Read the company documents below and extract every business term or metric that the company defines
(for example revenue, new customer, receivables, churn). For each one, write the definition and a
PostgreSQL query against the database that implements it.

Rules
- The documents may disagree with each other. When they do, decide which definition the company should use,
  explain why in "conflict", and list the other definitions you saw.
- Use code values from the common code table (rntl.tb_cmm_cd) when a definition mentions a status or type.
- "term" must be one of the concept names listed below (the concept the definition belongs to).
- Write "name" and "description" in Korean. The description should be specific enough that another analyst
  could write the same SQL from it.
- The SQL should compute the metric for an example period (calendar year 2025) or as of the base date stated in
  the documents.

Return only a JSON array inside ```json fences. Each element:
{{"name": "...", "term": "...", "description": "...", "sql": "...",
  "sources": ["<file> <article>", ...],
  "conflict": {{"exists": true|false, "alternatives": ["..."], "chosen_because": "..."}}}}

### Concept names
{terms}

### Common codes (grp_cd, cd, cd_nm)
{codes}

### Database schema
{schema}

### Company documents
{docs}
"""


def env(name: str) -> str:
    if name not in os.environ:
        sys.exit(f"{name} is not set")
    return os.environ[name]


def target_dsn() -> str:
    return re.search(r"postgresql://[^\s,;\"']+", env("CONNECTION_STRINGS")).group(0)


def load_inputs(doc_dir: str) -> dict[str, str]:
    docs = []
    for fn in sorted(os.listdir(doc_dir)):
        if fn.endswith((".md", ".txt")):
            docs.append(f"=== {fn} ===\n" + open(os.path.join(doc_dir, fn), encoding="utf-8").read())
    with psycopg.connect(target_dsn()) as c:
        codes = c.execute("SELECT grp_cd, cd, cd_nm FROM rntl.tb_cmm_cd ORDER BY grp_cd, sort_ord").fetchall()
    with psycopg.connect(env("CATALOG_DSN")) as c:
        terms = [r[0] for r in c.execute(
            "SELECT DISTINCT te.name FROM term te JOIN table__term tt ON tt.term_id = te.id "
            "JOIN catalog_table t ON t.id = tt.table_id JOIN catalog_schema s ON s.id = t.schema_id "
            "JOIN catalog_database d ON d.id = s.database_id WHERE d.name = %s ORDER BY 1", (DATABASE,)).fetchall()]
    return {"docs": "\n\n".join(docs), "codes": "\n".join(f"{g}, {c}, {n}" for g, c, n in codes),
            "terms": "\n".join(terms), "schema": open(env("SCHEMA_DUMP"), encoding="utf-8").read()}


def validate(items: list[dict]) -> None:
    with psycopg.connect(target_dsn()) as conn:
        for it in items:
            try:
                with conn.cursor() as cur:
                    cur.execute("SET statement_timeout = 60000")
                    cur.execute(it["sql"])
                    rows = cur.fetchmany(3)
                it["sql_ok"], it["sql_error"], it["sample"] = True, None, [list(map(str, r)) for r in rows]
            except Exception as e:
                it["sql_ok"], it["sql_error"], it["sample"] = False, str(e).splitlines()[0][:200], None
            finally:
                conn.rollback()


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("doc_dir")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    prompt = PROMPT.format(**load_inputs(a.doc_dir))
    client = OpenAI(base_url=env("LLM_BASE_URL"), api_key=env("LLM_API_KEY"), timeout=600)
    t0 = time.time()
    r = client.chat.completions.create(model=env("LLM_MODEL"), messages=[{"role": "user", "content": prompt}])
    text = r.choices[0].message.content or ""
    m = re.findall(r"```json\s*(.*?)```", text, flags=re.S)
    items = json.loads(m[-1] if m else text)
    validate(items)
    out = {"latency_s": round(time.time() - t0, 1), "usage": r.usage.model_dump() if r.usage else {},
           "prompt_chars": len(prompt), "definitions": items}
    with open(a.out, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    ok = sum(1 for it in items if it["sql_ok"])
    print(f"{len(items)} definitions, SQL ok {ok}, {out['latency_s']}s, conflicts "
          f"{sum(1 for it in items if (it.get('conflict') or {}).get('exists'))} → {a.out}")


if __name__ == "__main__":
    main()
