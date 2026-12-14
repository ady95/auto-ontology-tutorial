"""13-2·13-3 실습: 추출한 정의를 온톨로지에 넣을 형식으로 바꾸고, 전문가 수정을 적용한다.

    python expert_review.py runs_extract/extracted_r1.json
      → b3_definitions.json   추출 그대로 (B3). 단 추출 때 SQL 실행 검증에 실패한 정의는 뺀다
                              (모델 가져오기가 SQL을 파싱해 구문 오류가 하나라도 있으면 전체를 거부하므로)
      → b3e_definitions.json  아래 FIXES를 적용한 것 (B3E, 전문가 수정)

두 파일은 7장의 seed_definitions.py 입력 형식(name, table, description, sql)이다.
추출 때 LLM은 그 시점의 개념 이름(예: "Customer (krrental.rntl.tb_cust)")을 골랐다. 개념 이름은 생성할 때마다,
버전마다 달라지므로(v1.4.0에서는 Customer, Branch Office) 개념이 대표하는 테이블로 바꿔 넣는다 (--db 필요).
FIXES는 전문가가 추출 결과를 DB에 대조하며 찾은 문제와 고친 내용이다 (13-3).
"""

from __future__ import annotations

import json
import os
import sys

FIXES = [
    {   # 문제 1: SQL 구문 오류 (집계 함수 괄호 누락) — 실행 검증에서 발견
        "name": "연체 고객",
        "sql_replace": [("sum r.rcpt_amt", "sum(r.rcpt_amt)")],
    },
    {   # 문제 2: 문서와 DB의 불일치 — 문서는 "만료 계약은 만료일"이라 했고 LLM은 만료일 컬럼이 없다고 보고
        # 만료 계약을 분모에서 뺐다. DB를 조회하면 만료 계약 554건 모두 해지일자 컬럼에 만료일이 기록되어 있다.
        "name": "기간 해지율",
        "sql_replace": [("cntr_st_cd NOT IN ('90', '40')", "cntr_st_cd <> '90'"),
                        ("approximate_start_valid_contracts", "start_valid_contracts"),
                        ("approximate_churn_rate", "churn_rate")],
        "description": "기간 중 해지 건수(계약상태 해지, 해지일자 기준)를 기간 시작일의 유효 계약 수로 나눈 비율이다. "
                       "시작일의 유효 계약은 시작일 전에 설치되었고 취소가 아니며 해지일자가 없거나 시작일 이후인 계약이다. "
                       "만료 계약은 해지일자 컬럼에 만료일이 기록되어 있으므로 같은 조건으로 판단한다. 예시는 2025년.",
    },
    {   # 문제 3: 규칙 누락 — 업무규정 제13조 ④ (매출의 고객은 계약 고객)
        "name": "매출",
        "description_append": " 고객별 매출은 계약 고객(계약의 고객번호) 기준으로 집계한다. "
                              "청구의 고객번호는 납부 고객이라 명의변경이 있으면 계약 고객과 다르다.",
    },
]


# 추출 결과의 개념 이름 → 그 개념이 대표하는 krrental 테이블
TERM_TABLE = {
    "Bill": "rntl.tb_bill", "Branch": "rntl.tb_brnc", "Consultation": "rntl.tb_cnsl",
    "Contract": "rntl.tb_cntr", "Customer (krrental.rntl.tb_cust)": "rntl.tb_cust", "Customer": "rntl.tb_cust",
    "Employee": "rntl.tb_emp", "Product": "rntl.tb_prod", "Receipt": "rntl.tb_rcpt", "Visit": "rntl.tb_vst",
}


def to_seed(items: list[dict]) -> list[dict]:
    out = []
    for it in items:
        where = {"table": TERM_TABLE[it["term"]]} if it["term"] in TERM_TABLE else {"term": it["term"]}
        out.append({"name": it["name"], **where, "description": it["description"], "sql": it["sql"]})
    return out


def main(path: str) -> None:
    items = json.load(open(path, encoding="utf-8"))["definitions"]
    json.dump(to_seed([it for it in items if it["sql_ok"]]), open("b3_definitions.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    by_name = {it["name"]: it for it in items}
    for fx in FIXES:
        it = by_name.get(fx["name"])
        for a, b in fx.get("sql_replace", []):
            if it is None or a not in it["sql"]:
                # 이전 실행의 B3E가 남아 있으면 이번 입력의 결과로 오인하기 쉬우므로 지운다.
                stale = os.path.exists("b3e_definitions.json")
                if stale:
                    os.remove("b3e_definitions.json")
                raise SystemExit(
                    f"수정 대상을 찾지 못했습니다: {fx['name']} / {a!r}\n"
                    "FIXES는 runs_extract/extracted_r1.json(이 책의 1회차)에 맞춰 적혀 있습니다. "
                    "다른 추출 결과는 13-3의 절차로 검증해 FIXES를 고쳐 쓰세요. "
                    "b3_definitions.json은 이번 입력으로 만들어졌고, b3e_definitions.json은 만들지 않았습니다."
                    + (" 이전 실행에서 남은 b3e_definitions.json은 섞이지 않도록 지웠습니다." if stale else "")
                )
            it["sql"] = it["sql"].replace(a, b)
        if "description" in fx:
            it["description"] = fx["description"]
        it["description"] += fx.get("description_append", "")
    json.dump(to_seed(items), open("b3e_definitions.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"{len(items)} definitions, {len(FIXES)} fixes → b3_definitions.json, b3e_definitions.json")


if __name__ == "__main__":
    main(sys.argv[1])
