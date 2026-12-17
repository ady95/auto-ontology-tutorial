# NVIDIA Auto Ontology 따라하기 — 예제 코드

위키독스 도서 「NVIDIA Auto Ontology 따라하기 — 기존 온톨로지 기술과의 비교부터 실제 기업 DB 기반 AI 데이터 분석·정확도 검증까지」의 예제 코드 저장소입니다.

<p align="center">
  <a href="https://wikidocs.net/book/22315"><img src="assets/book-cover-system-architecture.png" alt="NVIDIA Auto Ontology 따라하기 표지" width="300"></a>
</p>

**책 구매**

- YES24: 준비중
- 교보문고: 준비중
- 위키독스: https://wikidocs.net/book/22315

## 기준 버전

실습은 아래 커밋에 고정해 진행합니다. 다른 커밋에서는 설정 항목과 결과가 달라질 수 있습니다.

| 저장소 | 커밋 | 날짜 |
|---|---|---|
| [NVIDIA/auto-ontology](https://github.com/NVIDIA/auto-ontology) | `f6a21107b6da9522f470114262e692e54c0c796a` (v1.4.0) | 2026-12-09 |
| [NVIDIA/auto-ontology-eval](https://github.com/NVIDIA/auto-ontology-eval) | `e727e4d6e1e198355099de4803590bb3681793a4` | 2026-11-18 |

책은 처음 c96048c(2026-11-23)로 실측했고, 4~7장의 주요 실습은 v1.4.0으로 다시 쟀습니다. 쪽마다 맨 위 배지에 어느 버전으로 잰 결과인지 적혀 있습니다. c96048c로 잰 쪽을 그대로 재현하려면 `AO_COMMIT=c96048c bash scripts/clone_pinned.sh`로 받으세요.

## 준비물

- Docker, Docker Compose
- [uv](https://docs.astral.sh/uv/) (Python을 자동으로 받아 씁니다. 9장 공식 평가 저장소는 Python 3.13이 필요합니다)
- NVIDIA API 키 (https://build.nvidia.com 에서 발급, `nvapi-`로 시작)
- NVIDIA GPU는 필요하지 않습니다

내 컴퓨터에 Docker를 설치하지 않고 브라우저에서 실습하려면 GitHub Codespaces를 쓸 수 있습니다. [.devcontainer/README.md](.devcontainer/README.md)를 참고하세요.

## 빠른 시작

```bash
# 1. 기준 커밋으로 공식 저장소 받기 (./vendor 아래에 클론)
bash scripts/clone_pinned.sh

# 2. 설정 파일 만들기 — NVIDIA API 키와 비밀번호를 채웁니다
cp env/auto-ontology.env.example vendor/auto-ontology/.env
```

이후 단계는 책의 4장(개발환경 구축)부터 따라 합니다.

## 폴더 구성

| 폴더 | 내용 | 관련 장 |
|---|---|---|
| `scripts/` | 공식 저장소 클론(`clone_pinned.sh`), Chinook 적재(`load_chinook.sh`), 질문 보내기(`ask.py`) | 4·5장 |
| `env/` | 설정 파일 예시 (실제 키는 넣지 않습니다) | 4장 |
| `experiments/ch05/` | Chinook 첫 자연어 질의 10문항과 기준 SQL, 일괄 실행·비교 스크립트 | 5장 |
| `experiments/ch07/` | 관계 사용 여부 수정(모델 내보내기·가져오기), 업무 정의 16개의 지표 정의(SqlAttribute) 추가·인증 스크립트 | 7장 |
| `experiments/ch08/` | 통제 실험(A0 스키마·A1 업무 정의·A2 온톨로지 맥락) 질문 60개·정답 SQL·업무 정의·실행·채점 스크립트 | 8장 |
| `experiments/ch10/` | Ontop 매핑·SPARQL, dbt MetricFlow 지표 선언, 정답 대조와 변경 시나리오(매출 = 세금 포함) | 10장 |
| `experiments/ch12/` | 가상 렌탈 회사 DB 생성기(약어 컬럼·한글 주석·FK 미선언·공통코드), 한국어 업무 질문 50개, 업무 정의 16개 | 12장 |
| `experiments/ch13/` | 가상 업무 문서 3종(정의 충돌 6건), 문서에서 정의 추출, 추출 정의를 지표 정의로 결합(B3)·전문가 수정(B3E) | 13장 |
| `experiments/ch14/` | MCP 서버 연결(헤드리스 OAuth, 도구 호출, 응답 채점), 에이전트 SQL 쓰기 차단 시험 | 14장 |
| `experiments/ch15/` | 질문셋 회귀 평가 보고서, 의미 모델 스냅숏 비교, 운영 비용 견적 스크립트 | 15장 |
| `experiments/a4/` | 업무 정의 추가 실험(A4) 자료 | 7·9장 |
| `vendor/` | 공식 저장소 클론 위치 (git 추적 제외) | — |

## 주의

- `.env` 파일과 API 키는 절대 커밋하지 마세요. `.gitignore`에 등록돼 있습니다.
- 실제 기업 데이터로 실습할 때는 비식별화, 읽기 전용 계정, 외부 LLM 전송 범위를 먼저 점검하세요.

## 라이선스

이 저장소의 코드와 자료는 [MIT 라이선스](LICENSE)로 배포합니다. `vendor/`에 받는 NVIDIA 공식 저장소(auto-ontology, auto-ontology-eval)와 그 안의 WWI 데이터는 이 저장소에 포함되지 않으며, 각 저장소의 라이선스를 따릅니다.
