#!/usr/bin/env bash
# 10-1: Ontop 엔드포인트(--dev)에 queries/*.rq를 보내 결과(CSV)와 변환된 SQL을 out/에 저장한다.
#   ONTOP=http://localhost:8080 bash run_queries.sh
set -eu
ONTOP=${ONTOP:-http://localhost:8080}
cd "$(dirname "$0")"; mkdir -p out
for q in queries/*.rq; do
  n=$(basename "$q" .rq)
  s=$(date +%s.%N)
  curl -s -H "Accept: text/csv" --data-urlencode "query@$q" "$ONTOP/sparql" > "out/$n.csv"
  e=$(date +%s.%N)
  curl -s -G --data-urlencode "query@$q" "$ONTOP/ontop/reformulate" > "out/$n.plan.txt"
  printf "%s\t%.2fs\t%s\n" "$n" "$(echo "$e - $s" | bc)" "$(tail -n +2 "out/$n.csv" | head -1)"
done
