# 15장 실전 도입 플레이북

| 파일 | 내용 |
|---|---|
| `regress_report.py` | 두 실행의 채점 결과(`../ch08/run_controlled.py grade`의 graded.jsonl)를 문항 단위로 비교합니다. 엄격·완화(분석용) 점수, 고쳐진·깨진 문항, 회차 간 변동, 과잉 거부, 비용 (15-2) |
| `model_snapshot.py` | 의미 모델 스냅숏(개념·설명·관계 조인 경로·지표 정의와 인증)을 떠 두고 두 스냅숏을 비교합니다 (15-3) |
| `estimate_cost.py` | 월 질문량·피크 질문량으로 LLM 토큰, 비용, 동시 처리량을 견적합니다. 문항당 값은 9장 공식 평가(WWI)의 실측 평균 (15-5) |

## 견적 계산 (15-5)

파일 위쪽의 `PRICE_IN`·`PRICE_OUT`에 쓰려는 모델의 공개 단가(100만 토큰당)를 넣고 실행합니다.
캐시 할인은 보장되지 않으므로 기본값(`CACHE_SHARE = 0.0`)으로 계산하는 것을 권합니다.

```bash
python estimate_cost.py
```

우리 DB의 스키마가 WWI와 크기가 크게 다르면 `PROFILES`의 스키마만 입력 토큰을 바꿔 넣습니다(덤프 1자당 약 0.22~0.34토큰, 15-5).

## 회귀 평가 (15-2)

```bash
python regress_report.py runs_base runs_new --arm A2                  # 같은 실험군 비교
python regress_report.py runs_base runs_new --arm A2 --fail-on-broken # 깨진 문항이 있으면 종료 코드 1
```

## 변경 관리 (15-3)

```bash
python model_snapshot.py snap <카탈로그 DB id> --out before.json
python model_snapshot.py snap <카탈로그 DB id> --out after.json
python model_snapshot.py diff before.json after.json
```
