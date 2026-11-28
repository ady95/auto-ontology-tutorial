# 8장 통제 실험 — A0(스키마) · A1(업무 정의) · A2(온톨로지 맥락)

같은 LLM, 같은 프롬프트 틀에서 **맥락만** 바꿔 SQL을 생성하고 채점합니다.

| 파일 | 내용 |
|---|---|
| `build_questions.py` | 질문 60개와 정답 SQL의 원본. 실행하면 `questions.json`을 만듭니다 |
| `questions.json` | 6개 유형 × 10문항 (단순 JOIN, 복잡 JOIN, 집계, 모호 용어, 업무 규칙, 답변 불가) |
| `business_definitions.md` | A1에 붙이는 업무 정의 문서 (16개 정의) |
| `a2_retrieve.py` | A2 맥락 검색. Auto Ontology 컨테이너 안에서 의미 색인을 검색합니다 |
| `run_controlled.py` | 생성(`run`)과 채점(`grade`) |

## 실행 순서

```bash
# 0) 질문셋 만들기
python build_questions.py

# 1) A2 맥락 검색 (Auto Ontology 컨테이너 안에서)
docker cp questions.json auto-ontology:/tmp/questions.json
docker cp a2_retrieve.py auto-ontology:/tmp/a2_retrieve.py
docker exec -w /app -e PYTHONPATH=/app auto-ontology \
    python /tmp/a2_retrieve.py /tmp/questions.json /tmp/a2_hits.json
docker cp auto-ontology:/tmp/a2_hits.json .

# 2) 환경 변수
export CONNECTION_STRINGS='postgresql://postgres:<비밀번호>@localhost:5432/wideworldimporters'
export CATALOG_DSN='postgresql://postgres:<비밀번호>@localhost:5432/auto_ontology'
export LLM_BASE_URL=https://integrate.api.nvidia.com/v1
export LLM_API_KEY='<NVIDIA API 키>'
export LLM_MODEL='<모델 이름>'
export SCHEMA_DUMP=schema_dump.sql   # 공식 평가 schema-only와 같은 스키마 덤프 (아래 명령으로 생성)
(for f in ../../vendor/auto-ontology-eval/datasets/wideworldimporters/ddl/*.sql; do
   echo "-- $(basename "$f")"; cat "$f"; done) > schema_dump.sql

# 3) 생성과 채점 (평가 저장소의 uv 환경에서, ../a4/regrade_relaxed.py를 함께 씁니다)
python run_controlled.py run --arms A0,A1,A2 --reps 3 --out runs_ch08
python run_controlled.py grade --out runs_ch08
```

## 채점 규칙

- **strict**: 컬럼 수까지 같고 행 집합이 같으면 정답 (숫자는 소수 넷째 자리 반올림)
- **relaxed**: 9-3의 완화 채점 (출력 컬럼 구성 무시)
- **답변 불가 문항**: `CANNOT_ANSWER`로 답하면 정답. 답할 수 있는 문항에서 `CANNOT_ANSWER`로 답하면 과잉 거부로 오답
