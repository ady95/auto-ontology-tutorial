"""14-1 실습: MCP 서버에 붙어 도구를 나열하고 호출한다.

    export MCP_URL=http://localhost:3003/mcp
    python mcp_probe.py token.json tools                          # 도구 목록과 입력 스키마
    python mcp_probe.py token.json call search_terms '{"query": "해지율"}'
    python mcp_probe.py token.json ask questions.json --ids 28,33,39 --out ask.jsonl

token.json은 mcp_headless_login.py가 만든 토큰 파일이다 (사람은 MCP 클라이언트가 브라우저 로그인으로 받는다).
"""

from __future__ import annotations

import argparse
import asyncio
import json
import os
import time

from mcp import ClientSession
from mcp.client.streamable_http import streamablehttp_client


def text_of(result) -> str:
    return "\n".join(getattr(c, "text", "") for c in result.content)


async def run(a) -> None:
    token = json.load(open(a.token, encoding="utf-8"))["access_token"]
    headers = {"Authorization": f"Bearer {token}"}
    async with streamablehttp_client(os.environ["MCP_URL"], headers=headers, timeout=60,
                                     sse_read_timeout=900) as (r, w, _):
        async with ClientSession(r, w) as s:
            init = await s.initialize()
            if a.cmd == "tools":
                print("server:", init.serverInfo.name, init.serverInfo.version)
                print("instructions:", (init.instructions or "")[:1500])
                for t in (await s.list_tools()).tools:
                    print(f"\n## {t.name}\n{(t.description or '')[:300]}\n{json.dumps(t.inputSchema, ensure_ascii=False)[:600]}")
            elif a.cmd == "call":
                t0 = time.time()
                res = await s.call_tool(a.args[0], json.loads(a.args[1]) if len(a.args) > 1 else {})
                print(f"[{time.time() - t0:.1f}s, error={res.isError}]")
                print(text_of(res)[:4000])
            elif a.cmd == "ask":
                qs = {q["id"]: q for q in json.load(open(a.args[0], encoding="utf-8"))}
                ids = [int(x) for x in a.ids.split(",")]
                with open(a.out, "a", encoding="utf-8") as f:
                    for qid in ids:
                        args = {"question": qs[qid]["question"]}  # 대상 DB는 지정할 수 없다 (에이전트가 고른다)
                        t0 = time.time()
                        res = await s.call_tool("ask_question", args)
                        row = {"id": qid, "latency_s": round(time.time() - t0, 1), "is_error": res.isError,
                               "structured": res.structuredContent, "text": text_of(res)}
                        f.write(json.dumps(row, ensure_ascii=False, default=str) + "\n")
                        print(qid, row["latency_s"], "error" if res.isError else "ok", flush=True)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("token")
    ap.add_argument("cmd", choices=["tools", "call", "ask"])
    ap.add_argument("args", nargs="*")
    ap.add_argument("--ids", default="")
    ap.add_argument("--out", default="ask.jsonl")
    asyncio.run(run(ap.parse_args()))


if __name__ == "__main__":
    main()
