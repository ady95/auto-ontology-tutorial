"""8장 통제 실험: 같은 LLM·같은 프롬프트 틀에서 맥락만 바꿔 SQL을 생성하고 채점한다.

    # 1) 생성 (실험군 × 반복)
    python run_controlled.py run --arms A0,A1,A2 --reps 3 --out runs_ch08
    # 2) 채점
    python run_controlled.py grade --out runs_ch08
    # 다른 질문셋 (12장): --questions ../ch12/questions.json

실험군
  A0 : 질문 + 스키마 덤프 (공식 평가 schema-only와 같은 사용자 프롬프트)
  A1 : A0 + business_definitions.md (사람이 쓴 업무 정의 문서)
  A2 : A0 + Auto Ontology 의미 색인 검색 결과 (a2_hits.json, 개념·속성 → 물리 컬럼)

환경 변수 / .env
  CONNECTION_STRINGS   대상 DB(wideworldimporters) 연결 문자열
  CATALOG_DSN          Auto Ontology 카탈로그 DB 연결 문자열 (A2 속성 → 컬럼 매핑용)
  LLM_BASE_URL, LLM_API_KEY, LLM_MODEL   OpenAI 호환 엔드포인트
                       (NVIDIA API: https://integrate.api.nvidia.com/v1)
  SCHEMA_DUMP          스키마 덤프 파일 (공식 평가 데이터셋의 SQL 덤프)

채점
  strict   : 컬럼 수·순서까지 같고 행 집합이 같음 (숫자 소수 4자리 반올림)
  relaxed  : 9-3의 완화 채점 (출력 컬럼 구성 무시)
  refusal  : 답변 불가 문항은 CANNOT_ANSWER로 답하면 정답. 답할 수 있는 문항에서
             CANNOT_ANSWER로 답하면 과잉 거부로 오답
"""

from __future__ import annotations

import argparse
import json
import os
import re
import statistics
import sys
import time
from concurrent.futures import ThreadPoolExecutor

import psycopg
from openai import OpenAI

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "a4"))
from regrade_relaxed import norm, relaxed_match  # noqa: E402

SYSTEM = (
    'Please reason step by step, and put your final answer within the tags "```sql" and "```".\n'
    "Return exactly the requested output fields and NO others.\n"
    "If the question cannot be answered from this database, do not write SQL. "
    "Instead reply with the single word CANNOT_ANSWER followed by a one-line reason."
)
USER = (
    "### Question\n{question}\n\nWrite a single postgres query that answers the question.\n\n"
    "The following is a SQL dump that describes the database and the tables in it.\n\n{schema}"
)
A1_HEADER = "\n\nThe following are the company's business definitions. Apply them when the question uses these terms.\n\n"
A2_HEADER = "\n\nThe following is semantic context retrieved from the company ontology for this question.\n\n"
CATEGORIES = ["simple_join", "complex_join", "aggregation", "ambiguous_term", "business_rule", "unanswerable"]


def env(name: str, default: str | None = None) -> str:
    if name in os.environ:
        return os.environ[name]
    if os.path.exists(".env"):
        for line in open(".env", encoding="utf-8"):
            if line.startswith(name + "="):
                return line.split("=", 1)[1].strip().strip('"')
    if default is None:
        raise SystemExit(f"{name} is not set")
    return default


def target_dsn() -> str:
    m = re.search(r"postgresql://[^\s,;\"']+", env("CONNECTION_STRINGS"))
    return m.group(0)


# ---------------------------------------------------------------- A2 맥락
def a2_contexts(hits_path: str) -> dict[str, str]:
    hits = json.load(open(hits_path, encoding="utf-8"))
    conn = psycopg.connect(env("CATALOG_DSN"))
    with conn.cursor() as cur:
        cur.execute(
            "SELECT a.id, s.name || '.' || t.name || '.' || a.source_column "
            "FROM column_attribute a JOIN catalog_table t ON t.id = a.table_id "
            "JOIN catalog_schema s ON s.id = t.schema_id"
        )
        attr_col = dict(cur.fetchall())
        cur.execute(
            "SELECT tt.term_id, string_agg(s.name || '.' || t.name, ', ' ORDER BY s.name, t.name) "
            "FROM table__term tt JOIN catalog_table t ON t.id = tt.table_id "
            "JOIN catalog_schema s ON s.id = t.schema_id GROUP BY tt.term_id"
        )
        term_tables = dict(cur.fetchall())
    out = {}
    for qid, rows in hits.items():
        terms = [r for r in rows if r["label"] == "Term"]
        attrs = [r for r in rows if r["label"] == "ColumnAttribute"]
        others = [r for r in rows if r["label"] not in ("Term", "ColumnAttribute")]
        lines = ["Concepts:"]
        lines += [f"- {r['text'].removeprefix('Term: ')} Tables: {term_tables.get(r['id'], '?')}" for r in terms]
        lines.append("\nAttributes (attribute -> physical column):")
        lines += [f"- {r['text'].removeprefix('ColumnAttribute: ')} Column: {attr_col.get(r['id'], '?')}" for r in attrs]
        if others:
            lines.append("\nDefinitions and analyses:")
            lines += [f"- {r['text']}" for r in others]
        out[qid] = "\n".join(lines)
    return out


# ---------------------------------------------------------------- 생성
def extract_sql(text: str) -> str | None:
    blocks = re.findall(r"```sql\s*(.*?)```", text or "", flags=re.S | re.I)
    return blocks[-1].strip() if blocks else None


def is_refusal(text: str) -> bool:
    return extract_sql(text) is None and "CANNOT_ANSWER" in (text or "")


def run(args) -> None:
    questions = json.load(open(args.questions, encoding="utf-8"))
    schema = open(env("SCHEMA_DUMP"), encoding="utf-8").read()
    defs = open(args.defs, encoding="utf-8").read()
    a2 = a2_contexts(args.hits) if "A2" in args.arms else {}
    client = OpenAI(base_url=env("LLM_BASE_URL"), api_key=env("LLM_API_KEY"), timeout=300)
    model = env("LLM_MODEL")

    def prompt(arm: str, q: dict) -> str:
        p = USER.format(question=q["question"], schema=schema)
        if arm == "A1":
            p += A1_HEADER + defs
        elif arm == "A2":
            p += A2_HEADER + a2[str(q["id"])]
        return p

    def one(arm: str, q: dict) -> dict:
        t0 = time.time()
        for attempt in range(4):
            try:
                r = client.chat.completions.create(
                    model=model,
                    messages=[{"role": "system", "content": SYSTEM}, {"role": "user", "content": prompt(arm, q)}],
                )
                text = r.choices[0].message.content or ""
                usage = r.usage.model_dump() if r.usage else {}
                return {"id": q["id"], "arm": arm, "response": text, "sql": extract_sql(text),
                        "latency_s": round(time.time() - t0, 2), "usage": usage, "error": None}
            except Exception as e:  # 일시 오류는 재시도
                err = repr(e)[:300]
                time.sleep(5 * (attempt + 1))
        return {"id": q["id"], "arm": arm, "response": "", "sql": None,
                "latency_s": round(time.time() - t0, 2), "usage": {}, "error": err}

    for rep in range(1, args.reps + 1):
        for arm in args.arms:
            path = os.path.join(args.out, f"r{rep}", f"{arm}.jsonl")
            if os.path.exists(path):
                print("skip (exists)", path)
                continue
            os.makedirs(os.path.dirname(path), exist_ok=True)
            t0 = time.time()
            with ThreadPoolExecutor(args.workers) as ex:
                rows = list(ex.map(lambda q: one(arm, q), questions))
            with open(path, "w", encoding="utf-8") as f:
                for row in rows:
                    f.write(json.dumps(row, ensure_ascii=False) + "\n")
            errs = sum(1 for r in rows if r["error"])
            print(f"r{rep} {arm}: {len(rows)} done in {time.time() - t0:.0f}s, errors {errs}", flush=True)


# ---------------------------------------------------------------- 채점
def execute(conn, sql: str | None):
    if not sql:
        return None
    try:
        with conn.cursor() as cur:
            cur.execute("SET statement_timeout = 60000")
            cur.execute(sql)
            return cur.fetchall()
    except Exception:
        return None
    finally:
        conn.rollback()


def strict_match(gold, pred) -> bool:
    if gold is None or pred is None:
        return False
    g = {tuple(norm(x) for x in r) for r in gold}
    p = {tuple(norm(x) for x in r) for r in pred}
    gw = len(gold[0]) if gold else 0
    pw = len(pred[0]) if pred else 0
    return g == p and (gw == pw or not gold)


def grade(args) -> None:
    questions = {q["id"]: q for q in json.load(open(args.questions, encoding="utf-8"))}
    conn = psycopg.connect(target_dsn())
    gold = {qid: execute(conn, q["sql"]) for qid, q in questions.items()}
    graded = []
    for rep_dir in sorted(d for d in os.listdir(args.out) if d.startswith("r")):
        for fn in sorted(os.listdir(os.path.join(args.out, rep_dir))):
            if not fn.endswith(".jsonl") or fn.startswith("graded"):
                continue
            for line in open(os.path.join(args.out, rep_dir, fn), encoding="utf-8"):
                r = json.loads(line)
                q = questions[r["id"]]
                refused = is_refusal(r["response"])
                if q["sql"] is None:
                    s = x = refused
                    executed = None
                else:
                    pred = None if refused else execute(conn, r["sql"])
                    executed = None if refused else pred is not None
                    s, x = strict_match(gold[q["id"]], pred), relaxed_match(gold[q["id"]], pred)
                graded.append({"rep": rep_dir, "arm": r["arm"], "id": r["id"], "category": q["category"],
                               "strict": bool(s), "relaxed": bool(x), "refused": refused, "executed": executed,
                               "latency_s": r["latency_s"], "tokens": (r["usage"] or {}).get("total_tokens"),
                               "error": r["error"]})
    with open(os.path.join(args.out, "graded.jsonl"), "w", encoding="utf-8") as f:
        for g in graded:
            f.write(json.dumps(g, ensure_ascii=False) + "\n")
    summarize(graded)


def summarize(graded: list[dict]) -> None:
    arms = sorted({g["arm"] for g in graded})
    reps = sorted({g["rep"] for g in graded})

    def score(arm, rep, key, cat=None):
        rows = [g for g in graded if g["arm"] == arm and g["rep"] == rep and (cat is None or g["category"] == cat)]
        return sum(g[key] for g in rows), len(rows)

    for key in ("strict", "relaxed"):
        print(f"\n## {key} (per rep)")
        print("arm  " + "  ".join(f"{c[:12]:>12}" for c in ["ALL"] + CATEGORIES))
        for arm in arms:
            cells = []
            for cat in [None] + CATEGORIES:
                vals = [score(arm, rep, key, cat) for rep in reps]
                cells.append("/".join(str(v[0]) for v in vals) + f" of {vals[0][1]}")
            print(f"{arm:4} " + "  ".join(f"{c:>12}" for c in cells))
        for arm in arms:
            pct = [100 * a / b for a, b in (score(arm, rep, key) for rep in reps)]
            sd = statistics.stdev(pct) if len(pct) > 1 else 0.0
            print(f"  {arm} {key} mean {statistics.mean(pct):.1f}% sd {sd:.2f}")
    print("\n## refusal / execution")
    for arm in arms:
        rows = [g for g in graded if g["arm"] == arm]
        over = sum(1 for g in rows if g["category"] != "unanswerable" and g["refused"])
        ok_ref = sum(1 for g in rows if g["category"] == "unanswerable" and g["refused"])
        exe_fail = sum(1 for g in rows if g["executed"] is False)
        lat = [g["latency_s"] for g in rows]
        tok = [g["tokens"] for g in rows if g["tokens"]]
        print(f"  {arm}: correct refusals {ok_ref}/{sum(1 for g in rows if g['category'] == 'unanswerable')}, "
              f"over-refusals {over}, SQL exec failures {exe_fail}, errors {sum(1 for g in rows if g['error'])}, "
              f"latency mean {statistics.mean(lat):.1f}s, tokens mean {statistics.mean(tok) if tok else 0:.0f}")
    print("\n## per-question flips vs A0 (majority of reps, strict)")
    def maj(arm, qid):
        v = [g["strict"] for g in graded if g["arm"] == arm and g["id"] == qid]
        return sum(v) * 2 > len(v)
    qids = sorted({g["id"] for g in graded})
    for arm in arms:
        if arm == "A0":
            continue
        fixed = [q for q in qids if maj(arm, q) and not maj("A0", q)]
        broken = [q for q in qids if not maj(arm, q) and maj("A0", q)]
        print(f"  {arm}: fixed {fixed}  broken {broken}")


def main() -> None:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run")
    r.add_argument("--arms", default="A0,A1,A2", type=lambda s: s.split(","))
    r.add_argument("--reps", type=int, default=3)
    r.add_argument("--workers", type=int, default=4)
    r.add_argument("--hits", default=os.path.join(HERE, "a2_hits.json"))
    r.add_argument("--defs", default=os.path.join(HERE, "business_definitions.md"))
    r.add_argument("--out", default="runs_ch08")
    r.add_argument("--questions", default=os.path.join(HERE, "questions.json"))
    g = sub.add_parser("grade")
    g.add_argument("--out", default="runs_ch08")
    g.add_argument("--questions", default=os.path.join(HERE, "questions.json"))
    a = ap.parse_args()
    run(a) if a.cmd == "run" else grade(a)


if __name__ == "__main__":
    main()
