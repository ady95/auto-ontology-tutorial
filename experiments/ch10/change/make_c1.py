"""10-3 변경 시나리오 C1: "매출은 세금 포함 금액(sales.invoicelines.extendedprice)이다"로 회사 정의가 바뀐다.

8장 questions.json에서 매출 질문 6개(31, 32, 35, 39, 40, 41)의 정답 SQL만 바꿔 questions_c1.json을 만든다.
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
REVENUE_QS = {31, 32, 35, 39, 40, 41}
qs = json.load(open(os.path.join(HERE, "..", "..", "ch08", "questions.json"), encoding="utf-8"))
for q in qs:
    if q["id"] in REVENUE_QS:
        assert "il.quantity * il.unitprice" in q["sql"], q["id"]
        q["sql"] = q["sql"].replace("il.quantity * il.unitprice", "il.extendedprice")
json.dump(qs, open(os.path.join(HERE, "questions_c1.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("wrote questions_c1.json")
