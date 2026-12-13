#!/usr/bin/env bash
# 책에서 사용하는 기준 커밋으로 NVIDIA 공식 저장소를 ./vendor 아래에 받습니다.
# 사용법: bash scripts/clone_pinned.sh
#
# auto-ontology는 v1.4.0(f6a21107)을 받습니다. 책의 [검증] 배지가 c96048c인 쪽을
# 그 커밋 그대로 재현하려면 AO_COMMIT으로 바꿉니다.
#   AO_COMMIT=c96048c bash scripts/clone_pinned.sh
# auto-ontology-eval은 9장 실측 커밋 e727e4d 그대로입니다(평가 대상 제품은 eval이 따로 고정).
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
VENDOR="$ROOT/vendor"
mkdir -p "$VENDOR"

clone_at() {
  local name="$1" url="$2" commit="$3"
  local dir="$VENDOR/$name"
  if [ ! -d "$dir/.git" ]; then
    git clone --quiet "$url" "$dir"
  fi
  git -C "$dir" fetch --quiet origin
  git -C "$dir" -c advice.detachedHead=false checkout --quiet "$commit"
  echo "$name -> $(git -C "$dir" log -1 --format='%h %cd' --date=short)"
}

AO_V140=f6a21107b6da9522f470114262e692e54c0c796a  # v1.4.0 (2026-12-09)
clone_at auto-ontology      https://github.com/NVIDIA/auto-ontology.git      "${AO_COMMIT:-$AO_V140}"
clone_at auto-ontology-eval https://github.com/NVIDIA/auto-ontology-eval.git e727e4d6e1e198355099de4803590bb3681793a4
