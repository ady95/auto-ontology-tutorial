# A4 실험: 업무 정의 추가

자동 생성된 온톨로지(A3)에 WideWorldImporters 업무 정의 11개를 추가하고, 공식 평가(auto-ontology-eval)로 다시 측정한다.

| 파일 | 용도 |
|---|---|
| `wwi_business_definitions.json` | 업무 정의 11개 (이름, 연결할 Term, 설명, 기준 SQL) |
| `seed_custom_analyses.py` | A4a: 정의를 CustomAnalysis(사용자 정의 분석)로 추가 |
| `seed_sql_attributes.py` | A4b: 정의를 SqlAttribute(지표 정의)로 해당 Term에 연결 |
| `compare_runs.py` | 실험별 공식 점수, 겨냥 문항 정답 수, 정의 노출 여부 집계 |
| `regrade_relaxed.py` | 출력 컬럼 구성을 무시한 완화 채점 (분석용, 공식 점수 아님) |

## 실행 순서

auto-ontology-eval 저장소 루트에 이 폴더를 `a4/`로 복사한 뒤 실행한다.

```bash
# A4a 또는 A4b 중 하나를 카탈로그 DB에 추가
uv run python a4/seed_custom_analyses.py a4/wwi_business_definitions.json
uv run python a4/seed_sql_attributes.py  a4/wwi_business_definitions.json

# 평가 (3회 반복 권장)
uv run python main.py --database-name wideworldimporters --skip-ingest --skip-semantic \
  --eval-workers 2 --run-dir runs_a4b/r1

# 집계
python3 a4/compare_runs.py A3=runs_wwi A4b=runs_a4b
uv run python a4/regrade_relaxed.py A3=runs_wwi A4b=runs_a4b
```

## 주의

- 정의는 A3의 오답을 분석해서 만들었다. 따라서 결과는 "용어집을 잘 넣었을 때 어디까지 오르는가"를 보는 상한값이다.
- A4a와 A4b는 서로 다른 카탈로그 DB 복사본에서 측정한다. 같은 DB에 둘 다 넣으면 효과를 구분할 수 없다.
- ReAct 에이전트는 검색 범위(`kinds`)를 스스로 고르고 `analysis`를 자주 뺀다. 그래서 CustomAnalysis로 넣은 정의는 에이전트에게 잘 보이지 않는다.

## 평가 저장소 최신판(291cc5e)에서 확인한 점

책 9-5에서 auto-ontology-eval 291cc5e(평가 대상 Auto Ontology 8a336ad5)로 다시 측정하며 확인한 내용이다.

- 카탈로그 DB는 `.env`의 `POSTGRES_DATABASE`로 바꾼다. 셸 환경 변수로 넘기면 평가가 띄우는 서버들에 전달되지 않아 다른 카탈로그로 실행된다.
- 실험군이 의도한 카탈로그를 읽었는지 기록으로 확인한다. A4b라면 `runs_a4b/r1/treatment/model_call_capture/`에 지표 정의 표시 `ATTRIBUTE <이름>`이 나와야 한다.
- 파일 디스크립터 한도가 1024이면 집계 단계에서 멈출 수 있다. 실행 전에 한도를 올린다.

```bash
ulimit -n 65536
```

- 생성 로그에 "placeholder Term(s) stored" 경고가 있으면 다시 컴파일해도 그대로 남는다. 카탈로그 DB를 새로 만들고 동시 요청을 줄여(`SEMANTIC_LLM_MAX_INFLIGHT=1`) 처음부터 생성한다.
- `--reuse-control`과 A3 회차의 `control/` 폴더 복사로 대조군을 다시 쓸 수 있다.
