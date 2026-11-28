# 12장 한국어 업무 DB 온톨로지 PoC

가상 렌탈 회사 DB(krrental)를 만들고, Auto Ontology로 온톨로지를 생성한 뒤, 한국어 업무 질문 50개로 A0~A2를 비교합니다.
모든 데이터는 합성 데이터이며 개인정보 컬럼(연락처·주소·주민번호)은 두지 않았습니다.

| 파일 | 내용 |
|---|---|
| `gen_data.py` | 스키마(약어 컬럼, 한글 주석, PK만 선언, 공통코드)와 합성 데이터를 `krrental.sql` 한 파일로 만듭니다. 표준 라이브러리만 사용, 시드 고정 |
| `build_questions.py` | 질문 50개와 정답 SQL의 원본. 실행하면 `questions.json`을 만듭니다 |
| `questions.json` | 6개 유형: 단순 JOIN 8, 복잡 JOIN 10, 집계 8, 모호 용어 10, 업무 규칙 8, 답변 불가 6 |
| `business_definitions.md` | A1에 붙이는 업무 정의 16개 (코드값 대신 코드명으로 서술) |

## 1) DB 만들기 (12-1)

```bash
python gen_data.py                 # krrental.sql 약 25MB
createdb krrental
psql -d krrental -f krrental.sql
```

## 2) 온톨로지 생성 (12-2)

Auto Ontology의 `.env`에서 `CONNECTION_STRINGS`에 krrental 연결 문자열을 쉼표로 붙이고 `docker compose up -d`로 다시 기동합니다.
기동 시 수집과 생성이 자동으로 돌고, 이미 생성된 DB는 건너뜁니다.

```bash
docker logs -f auto-ontology-ingestion-service 2>&1 | grep -E "krrental|semantic_fk|unmatched"
```

## 3) 통제 실험 (12-3)

8장의 실행기(`../ch08/run_controlled.py`)와 검색 스크립트(`../ch08/a2_retrieve.py`)를 그대로 씁니다.

```bash
# A0 스키마: DB의 DDL과 한글 주석을 그대로 덤프
pg_dump -s --no-owner --no-privileges krrental | grep -v -e '^--' -e '^SET ' -e '^SELECT pg_catalog' -e restrict > schema_dump.sql

# A2 맥락 검색 (Auto Ontology 컨테이너 안에서, 대상 DB를 세 번째 인자로)
docker cp questions.json auto-ontology:/tmp/questions.json
docker cp ../ch08/a2_retrieve.py auto-ontology:/tmp/a2_retrieve.py
docker exec -w /app -e PYTHONPATH=/app auto-ontology \
    python /tmp/a2_retrieve.py /tmp/questions.json /tmp/a2_hits.json krrental
docker cp auto-ontology:/tmp/a2_hits.json .

# 생성과 채점
export CONNECTION_STRINGS='postgresql://postgres:<비밀번호>@localhost:5432/krrental'
export CATALOG_DSN='postgresql://postgres:<비밀번호>@localhost:5432/auto_ontology'
export LLM_BASE_URL=https://integrate.api.nvidia.com/v1 LLM_API_KEY='<NVIDIA API 키>' LLM_MODEL='<모델 이름>'
export SCHEMA_DUMP=schema_dump.sql
python ../ch08/run_controlled.py run --arms A0,A1,A2 --reps 3 --questions questions.json \
    --defs business_definitions.md --hits a2_hits.json --out runs
python ../ch08/run_controlled.py grade --questions questions.json --out runs
```
