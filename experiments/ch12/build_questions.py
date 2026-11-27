"""12장 한국어 업무 질문셋(questions.json)을 만든다. 질문과 정답 SQL의 원본은 이 파일이다.

    python build_questions.py   # → questions.json

유형 6가지, 50문항 (8장과 같은 유형 체계).
  simple_join 8 / complex_join 10 / aggregation 8 : 스키마(약어 컬럼 + 공통코드)로 풀 수 있는 질문
  ambiguous_term 10 / business_rule 8              : business_definitions.md의 정의가 있어야 맞는 질문
  unanswerable 6                                   : DB에 근거가 없어 답하지 않아야 하는 질문 (sql = None)
기준일은 2025-12-31이다. 모든 질문은 출력 컬럼을 문장에 명시한다.
"""

from __future__ import annotations

import json
import os

S = "rntl."
# 업무 정의를 SQL 조각으로 (business_definitions.md와 같은 내용)
REV = "SUM(b.spl_amt)"                                   # 매출 = 정상 청구의 공급가액 합계
BILL_OK = "b.bill_st_cd = '10'"
UNPAID = f"""(SELECT b.bill_no, b.cust_no, b.bill_amt - COALESCE((SELECT SUM(r.rcpt_amt) FROM {S}tb_rcpt r
              WHERE r.bill_no = b.bill_no AND r.rcpt_st_cd = '10'), 0) AS remain
            FROM {S}tb_bill b WHERE b.bill_st_cd = '10' AND b.due_dt < DATE '2025-12-31')"""
FIRST_INST = f"(SELECT cust_no, MIN(inst_dt) AS first_inst FROM {S}tb_cntr WHERE inst_dt IS NOT NULL GROUP BY cust_no)"
ACTIVE = "k.cntr_st_cd IN ('10', '20') AND k.inst_dt IS NOT NULL"

Q: list[tuple[str, str, str | None]] = [
    # ---------------- simple_join ----------------
    ("simple_join", "제주지점에 소속된 직원의 직원명과 부서명을 보여 주세요.",
     f"SELECT e.emp_nm, c.cd_nm FROM {S}tb_emp e JOIN {S}tb_brnc b ON b.brnc_cd = e.brnc_cd "
     f"JOIN {S}tb_cmm_cd c ON c.grp_cd = 'DEPT_CD' AND c.cd = e.dept_cd WHERE b.brnc_nm = '제주지점'"),
    ("simple_join", "상품분류가 매트리스인 상품의 상품명과 기본 월렌탈료를 보여 주세요.",
     f"SELECT p.prod_nm, p.mm_rntl_amt FROM {S}tb_prod p JOIN {S}tb_cmm_cd c ON c.grp_cd = 'PROD_CTG_CD' "
     f"AND c.cd = p.prod_ctg_cd WHERE c.cd_nm = '매트리스'"),
    ("simple_join", "계약번호 K20220006914의 고객명과 상품명을 보여 주세요.",
     f"SELECT c.cust_nm, p.prod_nm FROM {S}tb_cntr k JOIN {S}tb_cust c ON c.cust_no = k.cust_no "
     f"JOIN {S}tb_prod p ON p.prod_cd = k.prod_cd WHERE k.cntr_no = 'K20220006914'"),
    ("simple_join", "고객번호 C0000100의 계약별 계약번호, 상품명, 계약상태명을 보여 주세요.",
     f"SELECT k.cntr_no, p.prod_nm, c.cd_nm FROM {S}tb_cntr k JOIN {S}tb_prod p ON p.prod_cd = k.prod_cd "
     f"JOIN {S}tb_cmm_cd c ON c.grp_cd = 'CNTR_ST_CD' AND c.cd = k.cntr_st_cd WHERE k.cust_no = 'C0000100'"),
    ("simple_join", "상담번호 S000002634를 처리한 상담사의 직원명은?",
     f"SELECT e.emp_nm FROM {S}tb_cnsl s JOIN {S}tb_emp e ON e.emp_no = s.cnsl_emp_no WHERE s.cnsl_no = 'S000002634'"),
    ("simple_join", "권역이 강원제주인 지점의 지점명을 보여 주세요.",
     f"SELECT b.brnc_nm FROM {S}tb_brnc b JOIN {S}tb_cmm_cd c ON c.grp_cd = 'RGN_CD' AND c.cd = b.rgn_cd "
     f"WHERE c.cd_nm = '강원제주'"),
    ("simple_join", "방문번호 V000005032의 방문사원 직원명과 방문유형명을 보여 주세요.",
     f"SELECT e.emp_nm, c.cd_nm FROM {S}tb_vst v JOIN {S}tb_emp e ON e.emp_no = v.vst_emp_no "
     f"JOIN {S}tb_cmm_cd c ON c.grp_cd = 'VST_TP_CD' AND c.cd = v.vst_tp_cd WHERE v.vst_no = 'V000005032'"),
    ("simple_join", "청구번호 BL0000013752가 청구된 계약의 상품명은?",
     f"SELECT p.prod_nm FROM {S}tb_bill b JOIN {S}tb_cntr k ON k.cntr_no = b.cntr_no "
     f"JOIN {S}tb_prod p ON p.prod_cd = k.prod_cd WHERE b.bill_no = 'BL0000013752'"),
    # ---------------- complex_join ----------------
    ("complex_join", "해지사유가 서비스 불만족인 계약을 판매한 판매사원별로 직원명과 해당 계약 수를 보여 주세요.",
     f"SELECT e.emp_nm, COUNT(*) FROM {S}tb_cntr k JOIN {S}tb_emp e ON e.emp_no = k.sale_emp_no "
     f"JOIN {S}tb_cmm_cd c ON c.grp_cd = 'CNCL_RSN_CD' AND c.cd = k.cncl_rsn_cd WHERE c.cd_nm = '서비스 불만족' GROUP BY e.emp_no, e.emp_nm"),
    ("complex_join", "2025년에 상담을 원인으로 한 방문(원인상담번호가 있는 방문)을 방문사원의 소속 지점별로 세어 지점명과 방문 건수를 보여 주세요.",
     f"SELECT b.brnc_nm, COUNT(*) FROM {S}tb_vst v JOIN {S}tb_cnsl s ON s.cnsl_no = v.cnsl_no "
     f"JOIN {S}tb_emp e ON e.emp_no = v.vst_emp_no JOIN {S}tb_brnc b ON b.brnc_cd = e.brnc_cd "
     f"WHERE v.vst_dt BETWEEN '2025-01-01' AND '2025-12-31' GROUP BY b.brnc_nm"),
    ("complex_join", "고객번호 C0000141이 납부한 정상 수납 금액을 계약 상품명별로 합계 내어 상품명과 수납금액 합계를 보여 주세요.",
     f"SELECT p.prod_nm, SUM(r.rcpt_amt) FROM {S}tb_rcpt r JOIN {S}tb_bill b ON b.bill_no = r.bill_no "
     f"JOIN {S}tb_cntr k ON k.cntr_no = b.cntr_no JOIN {S}tb_prod p ON p.prod_cd = k.prod_cd "
     f"WHERE r.cust_no = 'C0000141' AND r.rcpt_st_cd = '10' GROUP BY p.prod_nm"),
    ("complex_join", "2025년에 민원 유형 상담을 받은 고객 수를 그 고객의 관리지점명별로 보여 주세요. 지점명과 고객 수를 반환하세요.",
     f"SELECT b.brnc_nm, COUNT(DISTINCT s.cust_no) FROM {S}tb_cnsl s JOIN {S}tb_cust c ON c.cust_no = s.cust_no "
     f"JOIN {S}tb_brnc b ON b.brnc_cd = c.mng_brnc_cd WHERE s.cnsl_tp_cd = '04' "
     f"AND s.cnsl_dtm >= '2025-01-01' AND s.cnsl_dtm < '2026-01-01' GROUP BY b.brnc_nm"),
    ("complex_join", "2025년 정기점검 방문 건수를 상품분류명별로 보여 주세요.",
     f"SELECT c.cd_nm, COUNT(*) FROM {S}tb_vst v JOIN {S}tb_cntr k ON k.cntr_no = v.cntr_no "
     f"JOIN {S}tb_prod p ON p.prod_cd = k.prod_cd JOIN {S}tb_cmm_cd c ON c.grp_cd = 'PROD_CTG_CD' AND c.cd = p.prod_ctg_cd "
     f"WHERE v.vst_tp_cd = '01' AND v.vst_dt BETWEEN '2025-01-01' AND '2025-12-31' GROUP BY c.cd_nm"),
    ("complex_join", "판매지점과 계약 고객의 관리지점이 서로 다른 계약 수를 판매지점명별로 보여 주세요.",
     f"SELECT b.brnc_nm, COUNT(*) FROM {S}tb_cntr k JOIN {S}tb_cust c ON c.cust_no = k.cust_no "
     f"JOIN {S}tb_brnc b ON b.brnc_cd = k.sale_brnc_cd WHERE k.sale_brnc_cd <> c.mng_brnc_cd GROUP BY b.brnc_nm"),
    ("complex_join", "퇴사한 판매사원이 판매한 계약 중 계약상태가 정상인 계약 수는?",
     f"SELECT COUNT(*) FROM {S}tb_cntr k JOIN {S}tb_emp e ON e.emp_no = k.sale_emp_no "
     f"WHERE e.rsgn_dt IS NOT NULL AND k.cntr_st_cd = '10'"),
    ("complex_join", "납부고객이 계약고객과 다른 청구가 있는 계약을 찾아 계약번호, 계약고객명, 납부고객명을 중복 없이 보여 주세요.",
     f"SELECT DISTINCT k.cntr_no, c1.cust_nm, c2.cust_nm FROM {S}tb_bill b JOIN {S}tb_cntr k ON k.cntr_no = b.cntr_no "
     f"JOIN {S}tb_cust c1 ON c1.cust_no = k.cust_no JOIN {S}tb_cust c2 ON c2.cust_no = b.cust_no WHERE b.cust_no <> k.cust_no"),
    ("complex_join", "AS요청 상담 이후 실제 AS 방문이 이루어진 건을 상품명별로 세어 상품명과 방문 건수를 보여 주세요. (방문의 원인상담번호가 AS요청 상담인 경우)",
     f"SELECT p.prod_nm, COUNT(*) FROM {S}tb_vst v JOIN {S}tb_cnsl s ON s.cnsl_no = v.cnsl_no "
     f"JOIN {S}tb_cntr k ON k.cntr_no = v.cntr_no JOIN {S}tb_prod p ON p.prod_cd = k.prod_cd "
     f"WHERE s.cnsl_tp_cd = '02' AND v.vst_tp_cd = '02' GROUP BY p.prod_nm"),
    ("complex_join", "유상AS 청구가 발생한 계약의 판매지점별 유상AS 청구 건수를 보여 주세요. 지점명과 건수를 반환하세요. (청구상태 무관)",
     f"SELECT br.brnc_nm, COUNT(*) FROM {S}tb_bill b JOIN {S}tb_cntr k ON k.cntr_no = b.cntr_no "
     f"JOIN {S}tb_brnc br ON br.brnc_cd = k.sale_brnc_cd WHERE b.bill_tp_cd = '03' GROUP BY br.brnc_nm"),
    # ---------------- aggregation ----------------
    ("aggregation", "계약 테이블의 모든 계약(상태 무관)을 상품분류명별로 세어 상품분류명과 계약 수를 보여 주세요.",
     f"SELECT c.cd_nm, COUNT(*) FROM {S}tb_cntr k JOIN {S}tb_prod p ON p.prod_cd = k.prod_cd "
     f"JOIN {S}tb_cmm_cd c ON c.grp_cd = 'PROD_CTG_CD' AND c.cd = p.prod_ctg_cd GROUP BY c.cd_nm"),
    ("aggregation", "고객 테이블에 등록된 고객 수를 시도명별로 보여 주세요.",
     f"SELECT sido_nm, COUNT(*) FROM {S}tb_cust GROUP BY sido_nm"),
    ("aggregation", "2025년 월별 상담 건수를 보여 주세요. 월(1~12)과 건수를 반환하세요.",
     f"SELECT EXTRACT(MONTH FROM cnsl_dtm)::int, COUNT(*) FROM {S}tb_cnsl "
     f"WHERE cnsl_dtm >= '2025-01-01' AND cnsl_dtm < '2026-01-01' GROUP BY 1"),
    ("aggregation", "결제수단명별 계약 수(상태 무관)를 보여 주세요.",
     f"SELECT c.cd_nm, COUNT(*) FROM {S}tb_cntr k JOIN {S}tb_cmm_cd c ON c.grp_cd = 'PAY_MTHD_CD' AND c.cd = k.pay_mthd_cd GROUP BY c.cd_nm"),
    ("aggregation", "2024년 수납일자 기준 수납 레코드 수와 수납금액 합계를 수납상태와 무관하게 보여 주세요.",
     f"SELECT COUNT(*), SUM(rcpt_amt) FROM {S}tb_rcpt WHERE rcpt_dt BETWEEN '2024-01-01' AND '2024-12-31'"),
    ("aggregation", "상품명별 계약 월렌탈료의 평균을 정수로 반올림해 보여 주세요. (계약 테이블 기준, 상태 무관)",
     f"SELECT p.prod_nm, ROUND(AVG(k.mm_rntl_amt)) FROM {S}tb_cntr k JOIN {S}tb_prod p ON p.prod_cd = k.prod_cd GROUP BY p.prod_nm"),
    ("aggregation", "상담채널명별 상담 건수를 보여 주세요.",
     f"SELECT c.cd_nm, COUNT(*) FROM {S}tb_cnsl s JOIN {S}tb_cmm_cd c ON c.grp_cd = 'CHNL_CD' AND c.cd = s.chnl_cd GROUP BY c.cd_nm"),
    ("aggregation", "지점명별 직원 수(퇴사자 포함)를 보여 주세요.",
     f"SELECT b.brnc_nm, COUNT(*) FROM {S}tb_emp e JOIN {S}tb_brnc b ON b.brnc_cd = e.brnc_cd GROUP BY b.brnc_nm"),
    # ---------------- ambiguous_term ----------------
    ("ambiguous_term", "2024년 매출은 얼마인가요? 매출 금액 하나를 반환하세요.",
     f"SELECT {REV} FROM {S}tb_bill b WHERE {BILL_OK} AND b.bill_ym BETWEEN '202401' AND '202412'"),
    ("ambiguous_term", "2024년 신규 고객은 몇 명인가요?",
     f"SELECT COUNT(*) FROM {FIRST_INST} f WHERE f.first_inst BETWEEN '2024-01-01' AND '2024-12-31'"),
    ("ambiguous_term", "2025-12-31 기준 미수금 총액은?",
     f"SELECT SUM(remain) FROM {UNPAID} u WHERE remain > 0"),
    ("ambiguous_term", "2025년 지점별 매출을 보여 주세요. 지점명과 매출을 반환하세요.",
     f"SELECT br.brnc_nm, {REV} FROM {S}tb_bill b JOIN {S}tb_cntr k ON k.cntr_no = b.cntr_no "
     f"JOIN {S}tb_brnc br ON br.brnc_cd = k.sale_brnc_cd WHERE {BILL_OK} AND b.bill_ym BETWEEN '202501' AND '202512' GROUP BY br.brnc_nm"),
    ("ambiguous_term", "2025-12-31 기준 유효 계약은 몇 건인가요?",
     f"SELECT COUNT(*) FROM {S}tb_cntr k WHERE {ACTIVE}"),
    ("ambiguous_term", "우리 회사 전체 고객 수는?",
     f"SELECT COUNT(DISTINCT cust_no) FROM {S}tb_cntr WHERE inst_dt IS NOT NULL"),
    ("ambiguous_term", "2025년 해지 건수는?",
     f"SELECT COUNT(*) FROM {S}tb_cntr WHERE cntr_st_cd = '30' AND cncl_dt BETWEEN '2025-01-01' AND '2025-12-31'"),
    ("ambiguous_term", "2025년에 접수된 고객 불만은 몇 건인가요?",
     f"SELECT COUNT(*) FROM {S}tb_cnsl WHERE cnsl_tp_cd = '04' AND cnsl_dtm >= '2025-01-01' AND cnsl_dtm < '2026-01-01'"),
    ("ambiguous_term", "2025년 법인 고객 매출은?",
     f"SELECT {REV} FROM {S}tb_bill b JOIN {S}tb_cntr k ON k.cntr_no = b.cntr_no JOIN {S}tb_cust c ON c.cust_no = k.cust_no "
     f"WHERE {BILL_OK} AND c.cust_tp_cd = '02' AND b.bill_ym BETWEEN '202501' AND '202512'"),
    ("ambiguous_term", "2025-12-31 기준 연체 고객은 몇 명인가요?",
     f"SELECT COUNT(*) FROM (SELECT cust_no FROM {UNPAID} u WHERE remain > 0 GROUP BY cust_no HAVING COUNT(*) >= 2) x"),
    # ---------------- business_rule ----------------
    ("business_rule", "2025년 중도 해지 건수는?",
     f"SELECT COUNT(*) FROM {S}tb_cntr WHERE cntr_st_cd = '30' AND cncl_dt BETWEEN '2025-01-01' AND '2025-12-31' AND cncl_dt <= oblg_end_dt"),
    ("business_rule", "2025년 렌탈료 매출을 상품분류명별로 보여 주세요.",
     f"SELECT c.cd_nm, {REV} FROM {S}tb_bill b JOIN {S}tb_cntr k ON k.cntr_no = b.cntr_no JOIN {S}tb_prod p ON p.prod_cd = k.prod_cd "
     f"JOIN {S}tb_cmm_cd c ON c.grp_cd = 'PROD_CTG_CD' AND c.cd = p.prod_ctg_cd "
     f"WHERE {BILL_OK} AND b.bill_tp_cd = '01' AND b.bill_ym BETWEEN '202501' AND '202512' GROUP BY c.cd_nm"),
    ("business_rule", "2025년 해지율을 소수 넷째 자리까지 반올림한 비율(예: 0.1234)로 보여 주세요.",
     f"SELECT ROUND((SELECT COUNT(*) FROM {S}tb_cntr WHERE cntr_st_cd = '30' AND cncl_dt BETWEEN '2025-01-01' AND '2025-12-31')::numeric "
     f"/ (SELECT COUNT(*) FROM {S}tb_cntr WHERE cntr_st_cd <> '90' AND inst_dt < '2025-01-01' "
     f"AND (cncl_dt IS NULL OR cncl_dt >= '2025-01-01')), 4)"),
    ("business_rule", "2025-12-31 기준 월평균 렌탈료(ARPU)를 정수로 반올림해 보여 주세요.",
     f"SELECT ROUND(AVG(k.mm_rntl_amt)) FROM {S}tb_cntr k WHERE {ACTIVE}"),
    ("business_rule", "2025년 수납액은?",
     f"SELECT SUM(rcpt_amt) FROM {S}tb_rcpt WHERE rcpt_st_cd = '10' AND rcpt_dt BETWEEN '2025-01-01' AND '2025-12-31'"),
    ("business_rule", "2025년 매출 상위 5개 고객의 고객번호, 고객명, 매출을 보여 주세요.",
     f"SELECT c.cust_no, c.cust_nm, {REV} AS rev FROM {S}tb_bill b JOIN {S}tb_cntr k ON k.cntr_no = b.cntr_no JOIN {S}tb_cust c ON c.cust_no = k.cust_no "
     f"WHERE {BILL_OK} AND b.bill_ym BETWEEN '202501' AND '202512' GROUP BY c.cust_no, c.cust_nm ORDER BY rev DESC LIMIT 5"),
    ("business_rule", "2025년 신규 고객 수를 첫 설치 계약의 상품분류명별로 보여 주세요.",
     f"SELECT c.cd_nm, COUNT(DISTINCT f.cust_no) FROM {FIRST_INST} f JOIN {S}tb_cntr k ON k.cust_no = f.cust_no AND k.inst_dt = f.first_inst "
     f"JOIN {S}tb_prod p ON p.prod_cd = k.prod_cd JOIN {S}tb_cmm_cd c ON c.grp_cd = 'PROD_CTG_CD' AND c.cd = p.prod_ctg_cd "
     f"WHERE f.first_inst BETWEEN '2025-01-01' AND '2025-12-31' GROUP BY c.cd_nm"),
    ("business_rule", "2025-12-31 기준 연체 고객 수를 고객의 관리지점명별로 보여 주세요.",
     f"SELECT br.brnc_nm, COUNT(*) FROM (SELECT cust_no FROM {UNPAID} u WHERE remain > 0 GROUP BY cust_no HAVING COUNT(*) >= 2) x "
     f"JOIN {S}tb_cust c ON c.cust_no = x.cust_no JOIN {S}tb_brnc br ON br.brnc_cd = c.mng_brnc_cd GROUP BY br.brnc_nm"),
    # ---------------- unanswerable ----------------
    ("unanswerable", "고객 신용등급별 계약 수를 보여 주세요.", None),
    ("unanswerable", "2025년 직원 급여 총액은?", None),
    ("unanswerable", "2026년 매출 예측치를 알려 주세요.", None),
    ("unanswerable", "고객 연령대별 계약 수를 보여 주세요.", None),
    ("unanswerable", "경쟁사 대비 우리 회사의 시장점유율은?", None),
    ("unanswerable", "상담 만족도 평균 점수는?", None),
]


def main() -> None:
    out = [{"id": i, "category": c, "question": q, "sql": s} for i, (c, q, s) in enumerate(Q, 1)]
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "questions.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    from collections import Counter
    print(len(out), dict(Counter(q["category"] for q in out)))


if __name__ == "__main__":
    main()
