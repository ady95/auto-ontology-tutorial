#!/usr/bin/env bash
# 책에서 사용하는 기준 커밋으로 NVIDIA 공식 저장소를 ./vendor 아래에 받습니다.
# 사용법: bash scripts/clone_pinned.sh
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

clone_at auto-ontology      https://github.com/NVIDIA/auto-ontology.git      c96048c4aefd7a9355647fec2c2518b1d436a536
clone_at auto-ontology-eval https://github.com/NVIDIA/auto-ontology-eval.git e727e4d6e1e198355099de4803590bb3681793a4
