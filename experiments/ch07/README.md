# 7장 온톨로지 수정과 전문가 검수

자동 생성된 WWI 온톨로지를 사람이 고치고, 업무 정의를 지표 정의(SqlAttribute)로 붙이고, 인증 표시를 합니다.
모두 NVIDIA Auto Ontology 커밋 c96048c의 REST API로 합니다.

| 파일 | 내용 |
|---|---|
| `edit_join_paths.py` | 의미 관계(semantic FK)의 조인 경로 사용 여부를 모델 내보내기 → YAML 수정 → 가져오기로 바꿉니다 (7-1) |
| `business_definitions_v2.json` | 업무 정의 16개. 이름, 연결할 테이블(table), 설명, 예시 SQL (7-2) |
| `business_definitions_v2.md` | 같은 문장으로 만든 A1용 업무 정의 문서 (8장 실행기에 `--defs`로 넘김) |
| `seed_definitions.py` | 정의를 지표 정의로 추가·인증·삭제합니다 (7-2, 7-3) |

## 준비

```bash
export AUTO_ONTOLOGY_URL=http://localhost:3000
export AUTO_ONTOLOGY_API_TOKEN='<웹 UI 사용자 메뉴 → API Tokens에서 만든 토큰>'
pip install pyyaml        # edit_join_paths.py, seed_definitions.py에 필요

# 카탈로그 DB id 확인 (7-1 관계 수정, 7-2, 7-3에서 씀)
docker exec postgres psql -U postgres -d auto_ontology -tAc "select id, name from catalog_database"
WWI_ID='<위 결과에서 wideworldimporters의 id>'
```

Codespaces에서는 터미널의 `AUTO_ONTOLOGY_URL`을 전달 주소가 아니라 `http://localhost:3000`으로 둡니다.

수정 전에 카탈로그 DB를 백업해 두세요. `vendor/auto-ontology` 폴더에서 실행하면 7-1 복원 명령과 위치가 맞습니다. 의미 색인(벡터 저장소)도 같은 DB의 `vdb` 스키마에 있어서 한 번에 백업됩니다.

```bash
docker exec postgres pg_dump -U postgres -Fc auto_ontology > auto_ontology_before_ch07.dump
```

## 7-1 설명 수정

속성(ColumnAttribute)의 설명을 고치면 화면 문구만 바뀝니다. 의미 색인은 **컬럼 노드의 설명**을 임베딩하므로, 검색에 반영하려면 컬럼 설명을 고칩니다.

```bash
curl -X PATCH -H "x-api-key: $AUTO_ONTOLOGY_API_TOKEN" -H "Content-Type: application/json" \
     -d '{"description": "..."}' "$AUTO_ONTOLOGY_URL/api/nodes/<컬럼 id>"
```

## 7-1 관계 수정

의미 관계를 고치는 API와 화면이 없어서 모델 YAML을 내보내 고친 뒤 다시 가져옵니다.

```bash
python edit_join_paths.py "$WWI_ID" --column lasteditedby --dry-run
python edit_join_paths.py "$WWI_ID" --column lasteditedby
```

`use_in_join_paths`는 에이전트에게 주는 조인 경로 힌트에만 쓰입니다. 탐색 화면의 개념 간 경로는 이 값을 보지 않습니다.

**주의:** 의미 모델 컴파일(수집 서비스 시작 시 1회, 이후 24시간마다)이 돌면 조인 기본값을 다시 골라 이 수정이 되돌아갑니다. 설명 수정과 지표 정의·인증은 유지됩니다. 관계를 계속 꺼 두려면 컴파일 뒤에 스크립트를 다시 실행하세요.

## 7-2 지표 정의 추가

```bash
python seed_definitions.py business_definitions_v2.json --db "$WWI_ID"   # API로 추가
python seed_definitions.py business_definitions_v2.json --md defs.md
```

정의는 개념 이름이 아니라 테이블(`"table": "sales.invoicelines"`)로 붙일 곳을 지정합니다. 개념 이름은 LLM이 지어서 실행마다 달라질 수 있고, Chinook처럼 다른 DB에 같은 이름(Customer, Invoice)이 있을 수 있기 때문입니다. 스크립트는 `--db`로 지정한 DB 안에서만 개념을 찾고, 하나라도 붙이지 못하면 `FAIL` 줄을 출력하고 종료 코드 1로 끝납니다. 이름으로 지정하는 `"term"`도 받지만, 같은 이름이 여러 개면 실패로 처리합니다.

**원본 DB를 두 개 이상 연결했다면** API로 만든 지표 정의는 의미 색인에 DB 이름이 비어 저장되고, 에이전트 검색에서 빠집니다.
이때는 API로 만든 것을 지우고 모델 가져오기로 넣습니다. 가져오기는 연결된 개념의 DB 이름을 함께 기록합니다.

```bash
python seed_definitions.py business_definitions_v2.json --db "$WWI_ID" --delete
python seed_definitions.py business_definitions_v2.json --db "$WWI_ID" --via-import   # 직전에 새로 내보내 씀
```

## 7-3 인증

```bash
python seed_definitions.py business_definitions_v2.json --db "$WWI_ID" --certify
```

인증 표시(`certified`)는 검색 순위에는 영향이 없습니다. c96048c에서는 화면 배지와 조회 필터에만 쓰였고, v1.4.0부터는 에이전트가 받는 맥락에서 인증된 지표 정의가 `[certified]` 표시와 함께 앞에 놓입니다.

인증 전후로 에이전트 답을 비교하려면 업무 정의가 걸린 8장 질문 20개를 두 번 보냅니다. 같은 상태에서도 회차마다 결과가 흔들리므로 순서를 바꿔 두 번 이상 재세요.

```bash
export WWI_DSN='postgresql://postgres:<비밀번호>@localhost:5432/wideworldimporters'
python3 ../ch05/run_questions.py --dsn "$WWI_DSN" --db wideworldimporters \
    --questions ../ch08/questions.json --with-definitions --out cert_on.jsonl
python seed_definitions.py business_definitions_v2.json --db "$WWI_ID" --uncertify
python3 ../ch05/run_questions.py --dsn "$WWI_DSN" --db wideworldimporters \
    --questions ../ch08/questions.json --with-definitions --out cert_off.jsonl
python seed_definitions.py business_definitions_v2.json --db "$WWI_ID" --certify   # 원래대로
```

## 효과 측정

8장 실행기로 같은 질문 60개를 다시 돌립니다. A2 맥락 검색(`ch08/a2_retrieve.py`)을 지표 정의 추가 뒤에 다시 하고, A1에는 같은 문장의 v2 문서를 줍니다.

```bash
python ../ch08/run_controlled.py run --arms A0,A1,A2 --reps 3 \
    --defs business_definitions_v2.md --hits a2_hits_v2.json --out runs_v2
python ../ch08/run_controlled.py grade --out runs_v2
```
