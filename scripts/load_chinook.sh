#!/usr/bin/env bash
# Chinook 샘플 DB(PostgreSQL판, v1.4.5)를 Auto Ontology의 postgres 컨테이너에 적재한다.
#
#   bash scripts/load_chinook.sh vendor/auto-ontology
#
# 인자: auto-ontology 클론 폴더 (.env가 있는 곳). 기존 chinook DB는 지우고 다시 만든다.
set -euo pipefail

AO_DIR="${1:-vendor/auto-ontology}"
VERSION="v1.4.5"
URL="https://raw.githubusercontent.com/lerocha/chinook-database/${VERSION}/ChinookDatabase/DataSources/Chinook_PostgreSql.sql"
SQL="$(mktemp -d)/Chinook_PostgreSql.sql"

PG_USER="$(grep -E '^POSTGRES_USER=' "$AO_DIR/.env" | cut -d= -f2-)"

echo "[1/3] Chinook ${VERSION} 내려받기"
curl -sSfL -o "$SQL" "$URL"

echo "[2/3] postgres 컨테이너에 적재 (chinook DB 재생성)"
docker exec -i postgres psql -U "$PG_USER" -d postgres -v ON_ERROR_STOP=1 -q < "$SQL"

echo "[3/3] 확인: 테이블별 행 수"
docker exec postgres psql -U "$PG_USER" -d chinook -c \
  "SELECT relname AS table_name, n_live_tup AS rows FROM pg_stat_user_tables ORDER BY relname;"

cat <<'EOF'

다음 단계: .env의 CONNECTION_STRINGS에 chinook을 추가하고 서비스를 다시 띄운다.
  CONNECTION_STRINGS=postgresql://<사용자>:<비밀번호>@postgres:5432/chinook
  (여러 DB는 쉼표로 구분)
  docker compose up -d
EOF
