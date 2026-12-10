# 10장 기존 시맨틱 계층 기술과 비교 — Ontop · dbt MetricFlow

8장 질문 중 매출·신규 고객·미수금을 묻는 8개(31, 32, 33, 35, 39, 40, 41, 46)를 Ontop과 dbt MetricFlow로 풀고,
8장 정답 SQL의 결과와 비교합니다. 10-3의 변경 시나리오(매출 = 세금 포함)도 여기서 재현합니다.

| 경로 | 내용 |
|---|---|
| `ontop/wwi.ttl`, `ontop/wwi.obda` | 온톨로지(클래스 4, 속성 10)와 매핑 5개 |
| `ontop/queries/*.rq` | SPARQL 8개 |
| `ontop/run_queries.sh` | 엔드포인트에 질의를 보내 결과 CSV와 변환 SQL을 `out/`에 저장 |
| `metricflow/` | dbt 프로젝트: 모델 SQL 5개, 의미 모델·지표·시간 축 YAML, `queries/run_queries.sh` |
| `compare.py` | 도구가 낸 CSV를 정답 SQL 결과와 비교 (`pip install "psycopg[binary]"`) |
| `change/make_c1.py` | 변경 시나리오 C1 정답셋 `questions_c1.json` 생성 |
| `change/revenue_c1.json` | Auto Ontology에 넣을 C1 매출 정의 |

## Ontop (10-1)

```bash
cd ontop
docker pull ontop/ontop:5.3.0
mkdir -p jdbc && curl -sSL -o jdbc/postgresql-42.7.4.jar \
    https://repo1.maven.org/maven2/org/postgresql/postgresql/42.7.4/postgresql-42.7.4.jar
cp wwi.properties.example wwi.properties          # 비밀번호 입력
docker run -d --name ontop-wwi --network host -v $PWD:/w -v $PWD/jdbc:/opt/ontop/jdbc \
    ontop/ontop:5.3.0 ontop endpoint -m /w/wwi.obda -t /w/wwi.ttl -p /w/wwi.properties --port 8080 --dev
ONTOP=http://localhost:8080 bash run_queries.sh
cd .. && WWI_DSN='postgresql://postgres:<비밀번호>@localhost:5432/wideworldimporters' python compare.py ontop/out
```

`--dev`를 빼면 SPARQL→SQL 변환을 보여 주는 `/ontop/reformulate`가 404를 돌려줍니다.

## dbt MetricFlow (10-2)

```bash
cd metricflow
python3 -m venv .venv-mf && . .venv-mf/bin/activate
pip install "dbt-metricflow[dbt-postgres]"
export DBT_PROFILES_DIR=$PWD WWI_PASSWORD='<비밀번호>'     # 포트가 다르면 WWI_PORT
dbt run
bash queries/run_queries.sh
cd .. && python compare.py metricflow/out
```

`dbt run`은 원본 DB에 `mf` 스키마를 만듭니다. 끝나면 `DROP SCHEMA mf CASCADE;`로 지우세요.

## 변경 시나리오 C1 (10-3)

```bash
python change/make_c1.py
# Ontop: wwi.obda의 invoice-line 매핑에서  quantity * unitprice  →  extendedprice, 엔드포인트 재기동
# MetricFlow: fct_invoice_lines.sql에 il.extendedprice 컬럼 추가, revenue 측정값 expr → extendedprice, dbt run
python compare.py ontop/out change/questions_c1.json
```

Auto Ontology에서는 API로 고치지 말고(원본 DB가 둘 이상이면 정의가 검색에서 빠짐) 삭제 후 가져오기로 넣습니다. `WWI_ID`는 7장 README의 "준비"에서 조회한 카탈로그 DB id입니다.

```bash
python ../ch07/seed_definitions.py change/revenue_c1.json --db "$WWI_ID" --delete
python ../ch07/edit_join_paths.py "$WWI_ID" --column lasteditedby --dry-run    # model_before.yaml 내보내기
python ../ch07/seed_definitions.py change/revenue_c1.json --via-import model_before.yaml
```
