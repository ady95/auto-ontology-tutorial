-- 날짜 축. 회계연도(11월 시작, 끝나는 해 이름)를 사용자 정의 단위로 붙인다
select d::date as date_day,
       (case when extract(month from d) >= 11 then extract(year from d) + 1
             else extract(year from d) end)::int as fiscal_year
from generate_series('2012-01-01'::date, '2017-12-31'::date, interval '1 day') d
