"""10-3 변경 시나리오 C1: "매출은 세금 포함 금액(sales.invoicelines.extendedprice)이다"로 회사 정의가 바뀐다.

8장 questions.json에서 매출 질문 7개의 정답 SQL만 바꿔 questions_c1.json을 만든다.
- 31, 32, 35, 39, 40, 41: 10-3의 8문항 비교에 들어가는 매출 질문
- 48(올해 냉장 제품 매출): 10-3 비교에는 없지만 60문항 전체를 채점하는 15-2 회귀 평가에 필요하다.
  처음에는 빠져 있었고, 15-2 회귀 보고서가 "새 정의대로 답했는데 오답"으로 잡아내 추가했다.
평균 주문 금액(36)·총이익률(38)은 각자의 지표 정의가 매출식을 따로 적고 있어 바꾸지 않는다.
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
REVENUE_QS = {31, 32, 35, 39, 40, 41, 48}
qs = json.load(open(os.path.join(HERE, "..", "..", "ch08", "questions.json"), encoding="utf-8"))
for q in qs:
    if q["id"] in REVENUE_QS:
        assert "il.quantity * il.unitprice" in q["sql"], q["id"]
        q["sql"] = q["sql"].replace("il.quantity * il.unitprice", "il.extendedprice")
json.dump(qs, open(os.path.join(HERE, "questions_c1.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("wrote questions_c1.json")
