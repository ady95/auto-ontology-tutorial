# 13장 기업 문서와 DB 기반 온톨로지 통합

12장의 렌탈 회사 DB(krrental)에 업무 문서 세 가지를 결합합니다. 문서에서 업무 정의를 추출해(13-1) 온톨로지의 지표 정의로 넣고(13-2, B3), 전문가가 검증·수정한 뒤 다시 잽니다(13-3, B3E).

| 파일 | 내용 |
|---|---|
| `docs/` | 가상 문서 3종: 렌탈사업 업무규정(우선순위 조항 포함), 영업실적 관리지침, 고객센터 응대 매뉴얼. 정의 충돌 6건 |
| `extract_rules.py` | 문서 + 스키마 덤프 + 공통코드 + 개념 이름을 LLM에 주고 정의·SQL·출처·충돌을 JSON으로 받습니다. SQL은 DB에서 실행해 검증합니다 |
| `runs_extract/` | 실측 추출 결과 3회분 (extracted_r1~r3.json) |
| `expert_review.py` | 추출 결과 → 지표 정의 입력 형식. B3(실행 실패 정의 제외)와 B3E(전문가 수정 3건 적용) 두 파일을 만듭니다 |

## 1) 추출 (13-1)

```bash
export CONNECTION_STRINGS='postgresql://postgres:<비밀번호>@localhost:5432/krrental'
export CATALOG_DSN='postgresql://postgres:<비밀번호>@localhost:5432/auto_ontology'
export SCHEMA_DUMP=../ch12/schema_dump.sql
export LLM_BASE_URL=https://integrate.api.nvidia.com/v1 LLM_API_KEY='<NVIDIA API 키>' LLM_MODEL='<모델 이름>'
python extract_rules.py docs/ --out my_extracted.json   # 보관된 runs_extract/ 파일을 덮어쓰지 않도록 새 이름으로
```

## 2) 온톨로지에 넣기 (13-2, 13-3)

```bash
python expert_review.py runs_extract/extracted_r1.json     # b3_definitions.json, b3e_definitions.json
# 직접 추출한 my_extracted.json을 넣으면 B3만 만들어집니다. B3E의 수정(FIXES)은 보관된 1회차에 맞춘 것이라
# 13-3의 검증 절차로 고칠 곳을 찾아 FIXES를 고쳐 써야 합니다.

export AUTO_ONTOLOGY_URL=http://localhost:3000 AUTO_ONTOLOGY_API_TOKEN='<API 토큰>'
curl -s -X POST -H "x-api-key: $AUTO_ONTOLOGY_API_TOKEN" -H "Content-Type: application/json" \
     -d '{"databases": ["<krrental의 카탈로그 DB id>"]}' $AUTO_ONTOLOGY_URL/api/model/export -o model_krrental.yaml
python ../ch07/seed_definitions.py b3_definitions.json --via-import model_krrental.yaml    # B3

# B3E로 바꾸기: 지우고 다시 가져오기 (가져오기는 이미 있는 정의를 갱신하지 않음)
python ../ch07/seed_definitions.py b3_definitions.json --db "<krrental의 카탈로그 DB id>" --delete
python ../ch07/seed_definitions.py b3e_definitions.json --via-import model_krrental.yaml
```

모델 가져오기는 SQL을 파싱해 구문 오류가 하나라도 있으면 전체를 거부합니다. 그래서 B3에서는 추출 때 실행에 실패한 정의를 뺍니다.

## 3) 평가

넣을 때마다 12장 README의 A2 검색을 다시 하고, 8장 실행기로 A2만 돌립니다. 문서 원문 비교는 A1에 문서를 그대로 붙입니다.

```bash
cat docs/*.md > docs_all.md
python ../ch08/run_controlled.py run --arms A1 --reps 3 --questions ../ch12/questions.json --defs docs_all.md --out runs_raw
python ../ch08/run_controlled.py run --arms A2 --reps 3 --questions ../ch12/questions.json --hits a2_hits_b3.json --out runs_b3
python ../ch08/run_controlled.py run --arms A2 --reps 3 --questions ../ch12/questions.json --hits a2_hits_b3e.json --out runs_b3e
```
