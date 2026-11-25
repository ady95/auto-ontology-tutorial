"""Auto Ontology에 자연어 질문을 보내고 답변·SQL·결과 행을 출력한다.

    export AUTO_ONTOLOGY_API_TOKEN=...      # 웹 UI 사용자 메뉴 → API Tokens 에서 발급
    python3 ask.py --db chinook "장르별 트랙 수를 많은 순으로 보여줘"
    python3 ask.py --db chinook --json out.json "..."   # 전체 응답을 파일로 저장

표준 라이브러리만 사용한다. 응답은 SSE(server-sent events) 스트림이며
`result` 이벤트에 최종 답(answer)이 담긴다.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
import urllib.request


def ask(base_url: str, token: str, question: str, target_db: str | None) -> dict:
    body = {"question": question}
    if target_db:
        body["target_db"] = target_db
    req = urllib.request.Request(
        base_url.rstrip("/") + "/api/chat/completions",
        data=json.dumps(body).encode(),
        headers={"x-api-key": token, "Content-Type": "application/json"},
        method="POST",
    )
    steps: list[str] = []
    result: dict = {}
    started = time.monotonic()
    with urllib.request.urlopen(req, timeout=900) as resp:
        for raw in resp:
            line = raw.decode("utf-8").strip()
            if not line.startswith("data:"):
                continue
            payload = line[len("data:"):].strip()
            if payload == "[DONE]":
                break
            event = json.loads(payload)
            kind = event.get("type")
            if kind == "step" and event.get("phase") == "start":
                steps.append(event.get("node", "?"))
            elif kind == "result":
                result = event["answer"]
            elif kind == "error":
                raise RuntimeError(event.get("message"))
    result["_steps"] = steps
    result["_elapsed_s"] = round(time.monotonic() - started, 1)
    return result


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("question")
    ap.add_argument("--db", help="대상 원본 DB 이름 (여러 DB를 연결했을 때)")
    ap.add_argument("--url", default=os.environ.get("AUTO_ONTOLOGY_URL", "http://localhost:3000"))
    ap.add_argument("--json", help="전체 응답을 저장할 파일")
    args = ap.parse_args()

    token = os.environ.get("AUTO_ONTOLOGY_API_TOKEN")
    if not token:
        sys.exit("AUTO_ONTOLOGY_API_TOKEN 환경변수를 설정하세요.")

    ans = ask(args.url, token, args.question, args.db)
    print("## 질문:", args.question)
    print("## 단계:", " → ".join(ans["_steps"]))
    print(f"## 소요: {ans['_elapsed_s']}초")
    print("## SQL:\n" + (ans.get("sql_code") or "(없음)"))
    rows = ans.get("sql_response_from_db")
    # 결과 행은 JSON 문자열 한 개를 담은 리스트로 오는 경우가 있다
    if isinstance(rows, list) and len(rows) == 1 and isinstance(rows[0], str):
        try:
            rows = json.loads(rows[0])
        except json.JSONDecodeError:
            pass
    if isinstance(rows, list):
        print(f"## 결과 행: {len(rows)}개 (앞 10개)")
        for r in rows[:10]:
            print("  ", r)
    print("## 답변:\n" + str(ans.get("response") or ""))
    if args.json:
        with open(args.json, "w", encoding="utf-8") as f:
            json.dump({"question": args.question, **ans}, f, ensure_ascii=False, indent=1, default=str)


if __name__ == "__main__":
    main()
