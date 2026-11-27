#!/usr/bin/env bash
# 10-2: 8개 질문을 mf query로 실행해 결과(CSV)와 생성 SQL을 out/에 저장한다. (dbt run 뒤에 실행)
set -u
cd "$(dirname "$0")/.."; mkdir -p out
day="{{ TimeDimension('metric_time', 'day') }}"
y2015="$day >= '2015-01-01' AND $day < '2016-01-01'"
run() {  # 이름, mf query 인자...
  n=$1; shift
  s=$(date +%s.%N)
  mf query "$@" --csv "out/$n.csv" > "out/$n.log" 2>&1 || echo "$n FAILED (out/$n.log)"
  e=$(date +%s.%N)
  mf query "$@" --explain > "out/$n.sql.txt" 2>&1
  printf "%s\t%.2fs\t%s\n" "$n" "$(echo "$e - $s" | bc)" "$(sed -n 2p "out/$n.csv" 2>/dev/null)"
}
run q31 --metrics revenue --where "$y2015"
run q32 --metrics revenue --group-by customer__customer_name --where "$y2015" --order -revenue --limit 5
run q33 --metrics new_customers --where "$day >= '2014-01-01' AND $day < '2015-01-01'"
run q35 --metrics revenue --where "$day >= '2016-01-01' AND $day < '2016-04-01'"
run q39 --metrics revenue --group-by customer__customer_type --where "$y2015"
run q40 --metrics revenue --where "$day >= '2016-01-01' AND $day <= '2016-05-31'"
run q41 --metrics revenue --where "{{ TimeDimension('metric_time', 'fiscal_year') }} = 2015"
run q46 --metrics outstanding_receivables
