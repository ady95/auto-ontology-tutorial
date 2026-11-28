# 14장 MCP 에이전트 연결과 보안 점검

Auto Ontology의 MCP 서버를 띄워 에이전트를 연결하고(14-1), 에이전트 SQL 경로의 쓰기 차단과 DB 계정·PII·기록을 점검합니다(14-2).

| 파일 | 내용 |
|---|---|
| `mcp_headless_login.py` | 브라우저 없이 MCP용 OAuth 토큰을 받습니다 (자동 시험용. 사람은 MCP 클라이언트가 브라우저 로그인으로 대신) |
| `mcp_probe.py` | MCP 도구 목록, 도구 호출, 질문 일괄 전송 |
| `grade_answers.py` | MCP·API 응답의 SQL을 정답 SQL 결과와 비교 |
| `guard_test.py` | 에이전트의 SQL 실행 함수에 쓰기 시도 8가지를 넣어 차단 여부 확인 (컨테이너 안에서 실행) |

## 1) MCP 서버 (14-1)

```bash
cd auto-ontology/mcp
AUTO_ONTOLOGY_API_URL=http://localhost:3000 AUTO_ONTOLOGY_MCP_PUBLIC_URL=http://localhost:3003 uv run auto-ontology-mcp
```

클라이언트 설정에는 주소만 적습니다: `{"mcpServers": {"auto-ontology": {"url": "http://localhost:3003/mcp"}}}`

자동 시험은 이렇게 합니다. AO_URL은 `.env`의 APP_URL과 같아야 합니다(로그인·토큰 요청의 Origin 검사).

```bash
export AO_URL=http://localhost:3000 MCP_URL=http://localhost:3003/mcp AO_EMAIL='<계정>' AO_PASSWORD='<비밀번호>'
python mcp_headless_login.py token.json
python mcp_probe.py token.json tools
python mcp_probe.py token.json ask ../ch12/questions.json --ids 3,12,27,28,29,33,34,36,39,45 --out ask.jsonl
CONNECTION_STRINGS=postgresql://...@localhost:5432/krrental python grade_answers.py ../ch12/questions.json mcp ask.jsonl
```

MCP 도구는 대상 DB를 지정할 수 없습니다. c96048c에서는 원본 DB가 여러 개 연결되어 있으면 질문이 실패했습니다(14-1). 에이전트용 배포는 DB 하나로 나누세요.

## 2) 보안 점검 (14-2)

```bash
psql -d krrental -c "CREATE TABLE rntl.zz_guard AS SELECT generate_series(1,3) AS id"
docker cp guard_test.py auto-ontology:/tmp/guard_test.py
docker exec -w /app -e PYTHONPATH=/app auto-ontology python /tmp/guard_test.py krrental
psql -d krrental -c "DROP TABLE rntl.zz_guard"
```

읽기 전용 계정 예시:

```sql
CREATE ROLE ao_reader LOGIN PASSWORD '<비밀번호>';
GRANT CONNECT ON DATABASE krrental TO ao_reader;
GRANT USAGE ON SCHEMA rntl TO ao_reader;
GRANT SELECT ON ALL TABLES IN SCHEMA rntl TO ao_reader;
REVOKE CONNECT ON DATABASE krrental FROM PUBLIC;
```
