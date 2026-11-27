"""12장 가상 렌탈 회사 DB(krrental)의 스키마와 합성 데이터를 만든다. 표준 라이브러리만 쓴다.

    python gen_data.py                 # → krrental.sql (DDL + 주석 + COPY 데이터)
    createdb krrental && psql -d krrental -f krrental.sql

설계 원칙 (12-1)
  - 한국 SI 관행: 테이블 tb_ 접두어, 컬럼은 영문 약어(cust_no, cntr_st_cd), 한글 뜻은 COMMENT에만
  - PK만 선언하고 FK는 선언하지 않는다
  - 상태·유형은 공통코드(tb_cmm_cd)의 코드값으로 저장한다
  - 업무 정의가 필요한 함정: 청구 취소 후 재청구, 부가세 별도, 다음 달 납기(후불), 위약금 비과세,
    명의변경(청구 고객 ≠ 계약 고객), 계약 없는 가망 고객, 설치 전 취소, 수납 취소
  - 데이터 기간: 2021-01-01 ~ 2025-12-31 (기준일 2025-12-31)
  - 실존 인물·회사와 무관한 합성 데이터. 연락처·주소·주민번호 같은 개인정보 컬럼은 두지 않는다
"""

from __future__ import annotations

import calendar
import datetime as dt
import random

SEED = 20261127
START = dt.date(2021, 1, 1)
BASE = dt.date(2025, 12, 31)
rnd = random.Random(SEED)

# ---------------------------------------------------------------- 공통코드
CODES = {
    "CUST_TP_CD": ("고객유형", {"01": "개인", "02": "법인"}),
    "CUST_ST_CD": ("고객상태", {"10": "정상", "20": "휴면", "90": "탈퇴"}),
    "PROD_CTG_CD": ("상품분류", {"01": "정수기", "02": "공기청정기", "03": "비데", "04": "매트리스", "05": "연수기"}),
    "CNTR_ST_CD": ("계약상태", {"10": "정상", "20": "일시정지", "30": "해지", "40": "만료", "90": "취소"}),
    "CNCL_RSN_CD": ("해지사유", {"01": "이사", "02": "서비스 불만족", "03": "경제적 사유", "04": "타사 전환", "05": "기타"}),
    "PAY_MTHD_CD": ("결제수단", {"01": "자동이체", "02": "신용카드", "03": "가상계좌"}),
    "BILL_TP_CD": ("청구유형", {"01": "렌탈료", "02": "위약금", "03": "유상AS"}),
    "BILL_ST_CD": ("청구상태", {"10": "정상", "90": "취소"}),
    "RCPT_ST_CD": ("수납상태", {"10": "정상", "90": "취소"}),
    "CHNL_CD": ("상담채널", {"01": "전화", "02": "채팅", "03": "방문", "04": "앱"}),
    "CNSL_TP_CD": ("상담유형", {"01": "일반문의", "02": "AS요청", "03": "해지요청", "04": "민원", "05": "계약변경"}),
    "PRC_ST_CD": ("처리상태", {"10": "접수", "20": "처리중", "30": "완료"}),
    "VST_TP_CD": ("방문유형", {"01": "정기점검", "02": "AS방문", "03": "설치", "04": "회수"}),
    "DEPT_CD": ("부서", {"10": "영업", "20": "서비스", "30": "고객상담", "40": "관리"}),
    "RGN_CD": ("권역", {"01": "수도권", "02": "충청", "03": "호남", "04": "영남", "05": "강원제주"}),
}

# ---------------------------------------------------------------- DDL
DDL = """
CREATE SCHEMA rntl;
COMMENT ON SCHEMA rntl IS '렌탈 업무';

CREATE TABLE rntl.tb_cmm_cd (
  grp_cd varchar(20) NOT NULL, cd varchar(4) NOT NULL, grp_nm varchar(50), cd_nm varchar(50), sort_ord int, use_yn char(1),
  PRIMARY KEY (grp_cd, cd));
COMMENT ON TABLE rntl.tb_cmm_cd IS '공통코드';
COMMENT ON COLUMN rntl.tb_cmm_cd.grp_cd IS '코드그룹 (컬럼명 대문자, 예: CNTR_ST_CD)';
COMMENT ON COLUMN rntl.tb_cmm_cd.cd IS '코드값';
COMMENT ON COLUMN rntl.tb_cmm_cd.grp_nm IS '코드그룹명';
COMMENT ON COLUMN rntl.tb_cmm_cd.cd_nm IS '코드명';
COMMENT ON COLUMN rntl.tb_cmm_cd.sort_ord IS '정렬순서';
COMMENT ON COLUMN rntl.tb_cmm_cd.use_yn IS '사용여부';

CREATE TABLE rntl.tb_brnc (
  brnc_cd varchar(4) PRIMARY KEY, brnc_nm varchar(50), rgn_cd varchar(2), opn_dt date);
COMMENT ON TABLE rntl.tb_brnc IS '지점';
COMMENT ON COLUMN rntl.tb_brnc.brnc_cd IS '지점코드';
COMMENT ON COLUMN rntl.tb_brnc.brnc_nm IS '지점명';
COMMENT ON COLUMN rntl.tb_brnc.rgn_cd IS '권역코드';
COMMENT ON COLUMN rntl.tb_brnc.opn_dt IS '개설일자';

CREATE TABLE rntl.tb_emp (
  emp_no varchar(8) PRIMARY KEY, emp_nm varchar(30), brnc_cd varchar(4), dept_cd varchar(2), hire_dt date, rsgn_dt date);
COMMENT ON TABLE rntl.tb_emp IS '직원';
COMMENT ON COLUMN rntl.tb_emp.emp_no IS '사번';
COMMENT ON COLUMN rntl.tb_emp.emp_nm IS '직원명';
COMMENT ON COLUMN rntl.tb_emp.brnc_cd IS '소속지점코드';
COMMENT ON COLUMN rntl.tb_emp.dept_cd IS '부서코드';
COMMENT ON COLUMN rntl.tb_emp.hire_dt IS '입사일자';
COMMENT ON COLUMN rntl.tb_emp.rsgn_dt IS '퇴사일자';

CREATE TABLE rntl.tb_prod (
  prod_cd varchar(8) PRIMARY KEY, prod_nm varchar(60), prod_ctg_cd varchar(2), mm_rntl_amt numeric(12,0), oblg_mm int, chk_cyc_mm int, rls_dt date);
COMMENT ON TABLE rntl.tb_prod IS '상품';
COMMENT ON COLUMN rntl.tb_prod.prod_cd IS '상품코드';
COMMENT ON COLUMN rntl.tb_prod.prod_nm IS '상품명';
COMMENT ON COLUMN rntl.tb_prod.prod_ctg_cd IS '상품분류코드';
COMMENT ON COLUMN rntl.tb_prod.mm_rntl_amt IS '기본 월렌탈료 (공급가액, 부가세 별도)';
COMMENT ON COLUMN rntl.tb_prod.oblg_mm IS '의무사용개월수';
COMMENT ON COLUMN rntl.tb_prod.chk_cyc_mm IS '정기점검주기(개월)';
COMMENT ON COLUMN rntl.tb_prod.rls_dt IS '출시일자';

CREATE TABLE rntl.tb_cust (
  cust_no varchar(10) PRIMARY KEY, cust_nm varchar(60), cust_tp_cd varchar(2), sido_nm varchar(20), reg_dt date,
  mng_brnc_cd varchar(4), cust_st_cd varchar(2), mktg_agr_yn char(1));
COMMENT ON TABLE rntl.tb_cust IS '고객';
COMMENT ON COLUMN rntl.tb_cust.cust_no IS '고객번호';
COMMENT ON COLUMN rntl.tb_cust.cust_nm IS '고객명';
COMMENT ON COLUMN rntl.tb_cust.cust_tp_cd IS '고객유형코드';
COMMENT ON COLUMN rntl.tb_cust.sido_nm IS '시도명';
COMMENT ON COLUMN rntl.tb_cust.reg_dt IS '고객등록일자';
COMMENT ON COLUMN rntl.tb_cust.mng_brnc_cd IS '관리지점코드';
COMMENT ON COLUMN rntl.tb_cust.cust_st_cd IS '고객상태코드';
COMMENT ON COLUMN rntl.tb_cust.mktg_agr_yn IS '마케팅수신동의여부';

CREATE TABLE rntl.tb_cntr (
  cntr_no varchar(12) PRIMARY KEY, cust_no varchar(10), prod_cd varchar(8), sale_emp_no varchar(8), sale_brnc_cd varchar(4),
  cntr_dt date, inst_dt date, oblg_end_dt date, cntr_st_cd varchar(2), cncl_dt date, cncl_rsn_cd varchar(2),
  mm_rntl_amt numeric(12,0), pay_mthd_cd varchar(2), pay_day int);
COMMENT ON TABLE rntl.tb_cntr IS '렌탈계약';
COMMENT ON COLUMN rntl.tb_cntr.cntr_no IS '계약번호';
COMMENT ON COLUMN rntl.tb_cntr.cust_no IS '계약고객번호';
COMMENT ON COLUMN rntl.tb_cntr.prod_cd IS '상품코드';
COMMENT ON COLUMN rntl.tb_cntr.sale_emp_no IS '판매사원사번';
COMMENT ON COLUMN rntl.tb_cntr.sale_brnc_cd IS '판매지점코드';
COMMENT ON COLUMN rntl.tb_cntr.cntr_dt IS '계약일자';
COMMENT ON COLUMN rntl.tb_cntr.inst_dt IS '설치일자 (렌탈 개시)';
COMMENT ON COLUMN rntl.tb_cntr.oblg_end_dt IS '의무사용종료일자';
COMMENT ON COLUMN rntl.tb_cntr.cntr_st_cd IS '계약상태코드';
COMMENT ON COLUMN rntl.tb_cntr.cncl_dt IS '해지일자';
COMMENT ON COLUMN rntl.tb_cntr.cncl_rsn_cd IS '해지사유코드';
COMMENT ON COLUMN rntl.tb_cntr.mm_rntl_amt IS '계약 월렌탈료 (할인 반영 공급가액, 부가세 별도)';
COMMENT ON COLUMN rntl.tb_cntr.pay_mthd_cd IS '결제수단코드';
COMMENT ON COLUMN rntl.tb_cntr.pay_day IS '결제일 (매월)';

CREATE TABLE rntl.tb_bill (
  bill_no varchar(14) PRIMARY KEY, cntr_no varchar(12), cust_no varchar(10), bill_ym char(6), bill_tp_cd varchar(2),
  bill_dt date, due_dt date, spl_amt numeric(12,0), vat_amt numeric(12,0), bill_amt numeric(12,0), bill_st_cd varchar(2));
COMMENT ON TABLE rntl.tb_bill IS '청구';
COMMENT ON COLUMN rntl.tb_bill.bill_no IS '청구번호';
COMMENT ON COLUMN rntl.tb_bill.cntr_no IS '계약번호';
COMMENT ON COLUMN rntl.tb_bill.cust_no IS '납부고객번호';
COMMENT ON COLUMN rntl.tb_bill.bill_ym IS '청구년월';
COMMENT ON COLUMN rntl.tb_bill.bill_tp_cd IS '청구유형코드';
COMMENT ON COLUMN rntl.tb_bill.bill_dt IS '청구일자';
COMMENT ON COLUMN rntl.tb_bill.due_dt IS '납기일자';
COMMENT ON COLUMN rntl.tb_bill.spl_amt IS '공급가액';
COMMENT ON COLUMN rntl.tb_bill.vat_amt IS '부가세';
COMMENT ON COLUMN rntl.tb_bill.bill_amt IS '청구금액 (공급가액 + 부가세)';
COMMENT ON COLUMN rntl.tb_bill.bill_st_cd IS '청구상태코드';

CREATE TABLE rntl.tb_rcpt (
  rcpt_no varchar(14) PRIMARY KEY, bill_no varchar(14), cust_no varchar(10), rcpt_dt date, rcpt_amt numeric(12,0),
  pay_mthd_cd varchar(2), rcpt_st_cd varchar(2));
COMMENT ON TABLE rntl.tb_rcpt IS '수납';
COMMENT ON COLUMN rntl.tb_rcpt.rcpt_no IS '수납번호';
COMMENT ON COLUMN rntl.tb_rcpt.bill_no IS '청구번호';
COMMENT ON COLUMN rntl.tb_rcpt.cust_no IS '납부고객번호';
COMMENT ON COLUMN rntl.tb_rcpt.rcpt_dt IS '수납일자';
COMMENT ON COLUMN rntl.tb_rcpt.rcpt_amt IS '수납금액';
COMMENT ON COLUMN rntl.tb_rcpt.pay_mthd_cd IS '결제수단코드';
COMMENT ON COLUMN rntl.tb_rcpt.rcpt_st_cd IS '수납상태코드';

CREATE TABLE rntl.tb_cnsl (
  cnsl_no varchar(14) PRIMARY KEY, cust_no varchar(10), cntr_no varchar(12), cnsl_dtm timestamp, chnl_cd varchar(2),
  cnsl_tp_cd varchar(2), cnsl_emp_no varchar(8), prc_st_cd varchar(2), cnsl_cn varchar(200));
COMMENT ON TABLE rntl.tb_cnsl IS '상담';
COMMENT ON COLUMN rntl.tb_cnsl.cnsl_no IS '상담번호';
COMMENT ON COLUMN rntl.tb_cnsl.cust_no IS '고객번호';
COMMENT ON COLUMN rntl.tb_cnsl.cntr_no IS '관련계약번호';
COMMENT ON COLUMN rntl.tb_cnsl.cnsl_dtm IS '상담일시';
COMMENT ON COLUMN rntl.tb_cnsl.chnl_cd IS '상담채널코드';
COMMENT ON COLUMN rntl.tb_cnsl.cnsl_tp_cd IS '상담유형코드';
COMMENT ON COLUMN rntl.tb_cnsl.cnsl_emp_no IS '상담사번';
COMMENT ON COLUMN rntl.tb_cnsl.prc_st_cd IS '처리상태코드';
COMMENT ON COLUMN rntl.tb_cnsl.cnsl_cn IS '상담내용';

CREATE TABLE rntl.tb_vst (
  vst_no varchar(14) PRIMARY KEY, cntr_no varchar(12), vst_dt date, vst_tp_cd varchar(2), vst_emp_no varchar(8), cnsl_no varchar(14));
COMMENT ON TABLE rntl.tb_vst IS '방문서비스';
COMMENT ON COLUMN rntl.tb_vst.vst_no IS '방문번호';
COMMENT ON COLUMN rntl.tb_vst.cntr_no IS '계약번호';
COMMENT ON COLUMN rntl.tb_vst.vst_dt IS '방문일자';
COMMENT ON COLUMN rntl.tb_vst.vst_tp_cd IS '방문유형코드';
COMMENT ON COLUMN rntl.tb_vst.vst_emp_no IS '방문사원사번';
COMMENT ON COLUMN rntl.tb_vst.cnsl_no IS '원인상담번호';
"""

INDEXES = """
CREATE INDEX ix_cntr_cust ON rntl.tb_cntr (cust_no);
CREATE INDEX ix_bill_cntr ON rntl.tb_bill (cntr_no);
CREATE INDEX ix_bill_cust ON rntl.tb_bill (cust_no);
CREATE INDEX ix_rcpt_bill ON rntl.tb_rcpt (bill_no);
CREATE INDEX ix_cnsl_cust ON rntl.tb_cnsl (cust_no);
CREATE INDEX ix_vst_cntr ON rntl.tb_vst (cntr_no);
"""

# ---------------------------------------------------------------- 도우미
SURNAMES = list("김이박최정강조윤장임한오서신권황안송류홍")
SYL = list("민서준예도하지윤우현수아은채유진시연건태경나영호성훈재빈")
CORP_A = ["가람", "누리", "다온", "새솔", "한결", "미르", "온새", "바른", "푸른", "하늘", "슬기", "참빛", "든솔", "라온"]
CORP_B = ["상사", "물산", "테크", "푸드", "의원", "학원", "카페", "산업", "약국", "유통", "치과", "디자인"]
SIDO = [("서울", 30), ("경기", 26), ("인천", 6), ("부산", 7), ("대구", 5), ("대전", 4), ("광주", 3),
        ("충남", 4), ("전북", 3), ("경남", 6), ("강원", 3), ("제주", 3)]
SIDO_RGN = {"서울": "01", "경기": "01", "인천": "01", "대전": "02", "충남": "02", "광주": "03", "전북": "03",
            "부산": "04", "대구": "04", "경남": "04", "강원": "05", "제주": "05"}
BRANCHES = [("B01", "서울강남지점", "01", "2015-03-02"), ("B02", "서울강북지점", "01", "2016-05-02"),
            ("B03", "경기남부지점", "01", "2016-09-01"), ("B04", "경기북부지점", "01", "2018-02-01"),
            ("B05", "인천지점", "01", "2017-04-03"), ("B06", "대전지점", "02", "2017-07-03"),
            ("B07", "광주지점", "03", "2018-03-02"), ("B08", "부산지점", "04", "2016-11-01"),
            ("B09", "대구지점", "04", "2018-06-01"), ("B10", "창원지점", "04", "2019-09-02"),
            ("B11", "강원지점", "05", "2020-03-02"), ("B12", "제주지점", "05", "2020-07-01")]
SIDO_BRNC = {"서울": ["B01", "B02"], "경기": ["B03", "B04"], "인천": ["B05"], "대전": ["B06"], "충남": ["B06"],
             "광주": ["B07"], "전북": ["B07"], "부산": ["B08"], "대구": ["B09"], "경남": ["B10"],
             "강원": ["B11"], "제주": ["B12"]}
PRODUCTS = [  # 코드, 이름, 분류, 월렌탈료, 의무개월, 점검주기, 출시일
    ("P0101", "냉온정수기 슬림", "01", 29900, 36, 4, "2019-03-01"), ("P0102", "냉온정수기 프리미엄", "01", 39900, 60, 4, "2020-05-01"),
    ("P0103", "직수정수기 미니", "01", 24900, 36, 4, "2021-02-01"), ("P0104", "얼음정수기", "01", 49900, 60, 4, "2022-06-01"),
    ("P0201", "공기청정기 20평", "02", 27900, 36, 4, "2019-09-01"), ("P0202", "공기청정기 40평", "02", 37900, 48, 4, "2020-09-01"),
    ("P0203", "가습공기청정기", "02", 32900, 48, 4, "2022-10-01"), ("P0301", "비데 기본형", "03", 17900, 36, 4, "2019-01-01"),
    ("P0302", "비데 살균형", "03", 21900, 36, 4, "2021-05-01"), ("P0401", "매트리스 싱글", "04", 34900, 60, 12, "2020-03-01"),
    ("P0402", "매트리스 퀸", "04", 49900, 60, 12, "2020-03-01"), ("P0403", "매트리스 킹", "04", 59900, 60, 12, "2023-03-01"),
    ("P0501", "연수기 샤워형", "05", 19900, 36, 6, "2021-08-01"), ("P0502", "연수기 전체형", "05", 44900, 60, 6, "2023-07-01")]


def d(s: str) -> dt.date:
    return dt.date.fromisoformat(s)


def add_months(x: dt.date, n: int) -> dt.date:
    m = x.month - 1 + n
    y, m = x.year + m // 12, m % 12 + 1
    return dt.date(y, m, min(x.day, calendar.monthrange(y, m)[1]))


def rand_date(a: dt.date, b: dt.date) -> dt.date:
    return a + dt.timedelta(days=rnd.randint(0, max(0, (b - a).days)))


def weighted(pairs):
    return rnd.choices([p[0] for p in pairs], weights=[p[1] for p in pairs])[0]


def person_name() -> str:
    return rnd.choice(SURNAMES) + rnd.choice(SYL) + rnd.choice(SYL)


def corp_name() -> str:
    n = rnd.choice(CORP_A) + rnd.choice(CORP_B)
    return ("(주)" + n) if rnd.random() < 0.5 else n


def ym(x: dt.date) -> str:
    return f"{x.year}{x.month:02d}"


# ---------------------------------------------------------------- 생성
def generate():
    T = {k: [] for k in ["tb_cmm_cd", "tb_brnc", "tb_emp", "tb_prod", "tb_cust", "tb_cntr", "tb_bill", "tb_rcpt", "tb_cnsl", "tb_vst"]}
    for grp, (gnm, m) in CODES.items():
        for i, (cd, nm) in enumerate(m.items(), 1):
            T["tb_cmm_cd"].append([grp, cd, gnm, nm, i, "Y"])
    for b in BRANCHES:
        T["tb_brnc"].append(list(b))
    for p in PRODUCTS:
        T["tb_prod"].append(list(p))
    prod = {p[0]: p for p in PRODUCTS}

    # 직원: 지점마다 영업 5, 서비스 4, 상담은 본사(B01) 20, 관리 지점마다 1
    emps = {"10": {}, "20": {}, "30": [], "40": {}}
    eno = 0
    def new_emp(brnc, dept, opn):
        nonlocal eno
        eno += 1
        no = f"E{eno:05d}"
        hire = rand_date(max(d(opn), d("2015-01-01")), d("2021-06-30"))
        rsgn = rand_date(d("2022-01-01"), d("2025-11-30")) if rnd.random() < 0.15 else None
        T["tb_emp"].append([no, person_name(), brnc, dept, hire, rsgn])
        return no
    for b, _, _, opn in BRANCHES:
        emps["10"][b] = [new_emp(b, "10", opn) for _ in range(5)]
        emps["20"][b] = [new_emp(b, "20", opn) for _ in range(4)]
        emps["40"][b] = [new_emp(b, "40", opn)]
    emps["30"] = [new_emp("B01", "30", "2015-03-02") for _ in range(20)]

    # 고객 5,000명 (가망 고객 약 8%)
    custs = []
    for i in range(1, 5001):
        tp = "02" if rnd.random() < 0.12 else "01"
        sido = weighted(SIDO)
        reg = rand_date(d("2020-10-01"), d("2025-12-15"))
        brnc = rnd.choice(SIDO_BRNC[sido])
        c = {"no": f"C{i:07d}", "tp": tp, "sido": sido, "reg": reg, "brnc": brnc,
             "prospect": rnd.random() < 0.08,
             "payer": weighted([("good", 90), ("late", 7), ("bad", 3)])}
        custs.append(c)

    cntr_seq = bill_seq = rcpt_seq = cnsl_seq = vst_seq = 0
    cust_status = {}

    def add_cnsl(c, cntr_no, when: dt.datetime, tp, prc="30", cn=""):
        nonlocal cnsl_seq
        cnsl_seq += 1
        no = f"S{cnsl_seq:09d}"
        chnl = weighted([("01", 55), ("02", 25), ("04", 15), ("03", 5)])
        T["tb_cnsl"].append([no, c["no"], cntr_no, when, chnl, tp, rnd.choice(emps["30"]), prc, cn])
        return no

    def add_vst(cntr_no, when, tp, brnc, cnsl_no=None):
        nonlocal vst_seq
        vst_seq += 1
        T["tb_vst"].append([f"V{vst_seq:09d}", cntr_no, when, tp, rnd.choice(emps["20"][brnc]), cnsl_no])

    def add_bill(cntr, payer_no, bym, tp, spl, vat, st, bill_dt, due):
        nonlocal bill_seq
        bill_seq += 1
        no = f"BL{bill_seq:010d}"
        T["tb_bill"].append([no, cntr["no"], payer_no, bym, tp, bill_dt, due, spl, vat, spl + vat, st])
        return no

    def add_rcpt(bill_no, payer_no, when, amt, mthd, st="10"):
        nonlocal rcpt_seq
        rcpt_seq += 1
        T["tb_rcpt"].append([f"R{rcpt_seq:010d}", bill_no, payer_no, when, amt, mthd, st])

    def pay(c, bill_no, payer_no, amt, due, mthd, bad_from):
        """납부 행동: good은 납기일 전후, late는 늦게, bad는 어느 시점부터 납부 중단."""
        if due > BASE:
            if rnd.random() < 0.03:  # 일부는 납기 전에 미리 납부
                when = rand_date(due - dt.timedelta(days=25), BASE)
                if when <= BASE:
                    add_rcpt(bill_no, payer_no, when, amt, mthd)
            return
        p = c["payer"]
        if p == "bad" and bad_from and due >= bad_from:
            return
        if p == "good":
            when = due + dt.timedelta(days=rnd.choice([0, 0, 0, 0, -2, 1, 3]))
            if rnd.random() < 0.005:
                return  # 드물게 누락
        elif p == "late":
            r = rnd.random()
            if r < 0.15:
                return
            when = due + dt.timedelta(days=rnd.randint(5, 75) if r < 0.6 else rnd.randint(0, 4))
        else:
            when = due + dt.timedelta(days=rnd.randint(0, 20))
        if when > BASE:
            return
        if rnd.random() < 0.01 and amt > 10000:  # 분할 납부
            first = (amt // 2) // 10 * 10
            add_rcpt(bill_no, payer_no, when, first, mthd)
            w2 = when + dt.timedelta(days=rnd.randint(5, 40))
            if w2 <= BASE:
                add_rcpt(bill_no, payer_no, w2, amt - first, mthd)
            return
        if rnd.random() < 0.005:  # 수납 취소 후 재수납
            add_rcpt(bill_no, payer_no, when, amt, mthd, "90")
            when = when + dt.timedelta(days=rnd.randint(1, 10))
            if when > BASE:
                return
        add_rcpt(bill_no, payer_no, when, amt, mthd)

    for c in custs:
        if c["prospect"]:
            cust_status[c["no"]] = "10"
            if rnd.random() < 0.5:  # 가망 고객도 문의 상담은 남긴다
                add_cnsl(c, None, dt.datetime.combine(rand_date(c["reg"], min(BASE, c["reg"] + dt.timedelta(days=60))), dt.time(rnd.randint(9, 17), rnd.randint(0, 59))), "01", cn="상품 문의")
            continue
        n = weighted([(1, 62), (2, 27), (3, 11)]) if c["tp"] == "01" else weighted([(1, 30), (2, 30), (3, 25), (4, 15)])
        bad_from = rand_date(d("2022-06-01"), d("2025-10-01")) if c["payer"] == "bad" else None
        first = True
        alive_any = False
        made = 0
        for k in range(n):
            cdt = rand_date(c["reg"], min(BASE - dt.timedelta(days=10), c["reg"] + dt.timedelta(days=30))) if first \
                else rand_date(c["reg"] + dt.timedelta(days=30), BASE - dt.timedelta(days=10))
            if cdt > BASE - dt.timedelta(days=10) or cdt < c["reg"]:
                continue
            first = False
            made += 1
            avail = [p for p in PRODUCTS if d(p[6]) <= cdt]
            p = rnd.choice(avail)
            cntr_seq += 1
            cno = f"K{cdt.year}{cntr_seq:07d}"
            sale_brnc = c["brnc"] if rnd.random() < 0.85 else rnd.choice([b[0] for b in BRANCHES])
            sale_emp = rnd.choice(emps["10"][sale_brnc])
            dc = 0.0 if c["tp"] == "01" else rnd.choice([0.1, 0.15, 0.2])
            if c["tp"] == "01" and rnd.random() < 0.2:
                dc = 0.1
            amt = int(round(p[3] * (1 - dc) / 100.0)) * 100
            mthd = weighted([("01", 70), ("02", 25), ("03", 5)])
            pday = rnd.choice([5, 10, 15, 25])
            cntr = {"no": cno}
            # 설치 전 취소 3%
            if rnd.random() < 0.03:
                T["tb_cntr"].append([cno, c["no"], p[0], sale_emp, sale_brnc, cdt, None, None, "90", cdt + dt.timedelta(days=rnd.randint(1, 7)), None, amt, mthd, pday])
                add_cnsl(c, cno, dt.datetime.combine(cdt + dt.timedelta(days=1), dt.time(10, 0)), "05", cn="설치 전 계약 취소")
                continue
            inst = cdt + dt.timedelta(days=rnd.randint(2, 14))
            if inst > BASE:
                inst = None
            if inst is None:
                T["tb_cntr"].append([cno, c["no"], p[0], sale_emp, sale_brnc, cdt, None, None, "10", None, None, amt, mthd, pday])
                alive_any = True
                continue
            oblg_end = add_months(inst, p[4]) - dt.timedelta(days=1)
            add_vst(cno, inst, "03", c["brnc"])
            # 종료 시점: 월 해지 확률(법인 낮음), 의무기간 종료 후 만료 50%
            hz = 0.010 if c["tp"] == "01" else 0.006
            if c["payer"] == "bad":
                hz *= 2
            end_dt, st, rsn = None, "10", None
            expire = rnd.random() < 0.5  # 의무기간이 끝나면 만료할지 (아니면 계속 사용)
            m = 1
            while True:
                t = add_months(inst, m)
                if t > BASE:
                    break
                if t > oblg_end and expire:
                    end_dt, st = oblg_end + dt.timedelta(days=1), "40"
                    break
                h = hz * (0.5 if t <= oblg_end else 2.0)
                if rnd.random() < h:
                    end_dt = rand_date(t - dt.timedelta(days=27), t)
                    st = "30"
                    rsn = weighted([("01", 30), ("02", 20), ("03", 20), ("04", 15), ("05", 15)])
                    break
                m += 1
            paused = st == "10" and rnd.random() < 0.025
            if paused:
                st = "20"
            T["tb_cntr"].append([cno, c["no"], p[0], sale_emp, sale_brnc, cdt, inst, oblg_end, st, end_dt, rsn, amt, mthd, pday])
            if st in ("10", "20"):
                alive_any = True
            # 명의변경 2%: 어느 달부터 다른 고객이 납부
            payer_no = c["no"]
            transfer_from = transfer_to = None
            if rnd.random() < 0.02:
                transfer_from = add_months(inst, rnd.randint(3, 30))
                transfer_to = rnd.choice(custs)["no"]
            # 청구: 설치 다음 달부터 매월 1일, 납기는 다음 달 결제일
            bm = add_months(dt.date(inst.year, inst.month, 1), 1)
            last = end_dt or BASE
            pause_from = add_months(dt.date(BASE.year, BASE.month, 1), -rnd.randint(0, 2)) if paused else None
            while bm <= last and bm <= BASE:
                if pause_from and bm >= pause_from:
                    break
                payer = transfer_to if transfer_from and bm >= transfer_from else payer_no
                payer_c = c if payer == c["no"] else {"payer": "good"}
                due = add_months(bm, 1).replace(day=pday)
                spl = amt
                vat = int(round(spl * 0.1))
                if rnd.random() < 0.012:  # 잘못 청구 → 취소 후 재청구
                    add_bill(cntr, payer, ym(bm), "01", spl + rnd.choice([10000, 5000, -3000]), vat, "90", bm, due)
                bno = add_bill(cntr, payer, ym(bm), "01", spl, vat, "10", bm, due)
                pay(payer_c, bno, payer, spl + vat, due, mthd, bad_from)
                bm = add_months(bm, 1)
            # 정기점검 방문
            vd = add_months(inst, p[5])
            while vd <= (end_dt or BASE) and vd <= BASE:
                if not (pause_from and vd >= pause_from):
                    add_vst(cno, vd + dt.timedelta(days=rnd.randint(-5, 5)), "01", c["brnc"])
                vd = add_months(vd, p[5])
            # AS 요청 상담 → AS 방문, 일부 유상 AS 청구
            n_as = sum(1 for _ in range(((end_dt or BASE) - inst).days // 365 + 1) if rnd.random() < 0.25)
            for _ in range(n_as):
                when = rand_date(inst + dt.timedelta(days=20), end_dt or BASE)
                if when > BASE:
                    continue
                sno = add_cnsl(c, cno, dt.datetime.combine(when, dt.time(rnd.randint(9, 19), rnd.randint(0, 59))), "02", cn="고장 접수")
                vdt = when + dt.timedelta(days=rnd.randint(1, 5))
                if vdt <= BASE:
                    add_vst(cno, vdt, "02", c["brnc"], sno)
                    if rnd.random() < 0.3:
                        bmon = add_months(dt.date(vdt.year, vdt.month, 1), 1)
                        if bmon <= BASE:
                            spl = rnd.choice([30000, 45000, 60000, 80000])
                            bno = add_bill(cntr, c["no"], ym(bmon), "03", spl, spl // 10, "10", bmon, add_months(bmon, 1).replace(day=pday))
                            pay(c, bno, c["no"], spl + spl // 10, add_months(bmon, 1).replace(day=pday), mthd, bad_from)
            # 해지: 해지요청 상담(70%), 불만 사유면 민원, 회수 방문, 중도 해지면 위약금
            if st == "30":
                if rnd.random() < 0.7:
                    add_cnsl(c, cno, dt.datetime.combine(end_dt - dt.timedelta(days=rnd.randint(1, 30)), dt.time(rnd.randint(9, 18), rnd.randint(0, 59))), "03", cn="해지 요청")
                if rsn == "02":
                    for _ in range(rnd.randint(1, 3)):
                        add_cnsl(c, cno, dt.datetime.combine(end_dt - dt.timedelta(days=rnd.randint(10, 120)), dt.time(rnd.randint(9, 18), rnd.randint(0, 59))), "04", cn="서비스 불만")
                add_vst(cno, min(BASE, end_dt + dt.timedelta(days=rnd.randint(1, 7))), "04", c["brnc"])
                if end_dt <= oblg_end:
                    remain = max(1, (oblg_end - end_dt).days // 30)
                    pen = int(round(remain * amt * 0.1 / 10.0)) * 10
                    bmon = add_months(dt.date(end_dt.year, end_dt.month, 1), 1)
                    if bmon <= BASE:
                        bno = add_bill(cntr, c["no"], ym(bmon), "02", pen, 0, "10", bmon, add_months(bmon, 1).replace(day=pday))
                        pay(c, bno, c["no"], pen, add_months(bmon, 1).replace(day=pday), mthd, bad_from)
            elif st == "40":
                add_vst(cno, min(BASE, end_dt + dt.timedelta(days=rnd.randint(1, 7))), "04", c["brnc"])
            # 일반 문의·계약변경·민원(해지와 무관)
            for _ in range(rnd.randint(0, 2)):
                when = rand_date(inst, end_dt or BASE)
                tp = weighted([("01", 60), ("05", 25), ("04", 15)])
                prc = "30" if when < BASE - dt.timedelta(days=14) else weighted([("10", 30), ("20", 30), ("30", 40)])
                add_cnsl(c, cno if rnd.random() < 0.8 else None, dt.datetime.combine(when, dt.time(rnd.randint(9, 19), rnd.randint(0, 59))), tp, prc,
                         {"01": "이용 문의", "05": "결제수단 변경", "04": "방문 일정 불만"}[tp])
        cust_status[c["no"]] = "10" if (alive_any or made == 0) else weighted([("20", 60), ("90", 40)])

    for c in custs:
        T["tb_cust"].append([c["no"], person_name() if c["tp"] == "01" else corp_name(), c["tp"], c["sido"], c["reg"],
                             c["brnc"], cust_status[c["no"]], "Y" if rnd.random() < 0.4 else "N"])
    return T


def copy_value(v) -> str:
    if v is None:
        return "\\N"
    if isinstance(v, dt.datetime):
        return v.strftime("%Y-%m-%d %H:%M:%S")
    return str(v).replace("\\", "\\\\").replace("\t", " ").replace("\n", " ")


COLS = {
    "tb_cmm_cd": "grp_cd, cd, grp_nm, cd_nm, sort_ord, use_yn",
    "tb_brnc": "brnc_cd, brnc_nm, rgn_cd, opn_dt",
    "tb_emp": "emp_no, emp_nm, brnc_cd, dept_cd, hire_dt, rsgn_dt",
    "tb_prod": "prod_cd, prod_nm, prod_ctg_cd, mm_rntl_amt, oblg_mm, chk_cyc_mm, rls_dt",
    "tb_cust": "cust_no, cust_nm, cust_tp_cd, sido_nm, reg_dt, mng_brnc_cd, cust_st_cd, mktg_agr_yn",
    "tb_cntr": "cntr_no, cust_no, prod_cd, sale_emp_no, sale_brnc_cd, cntr_dt, inst_dt, oblg_end_dt, cntr_st_cd, cncl_dt, cncl_rsn_cd, mm_rntl_amt, pay_mthd_cd, pay_day",
    "tb_bill": "bill_no, cntr_no, cust_no, bill_ym, bill_tp_cd, bill_dt, due_dt, spl_amt, vat_amt, bill_amt, bill_st_cd",
    "tb_rcpt": "rcpt_no, bill_no, cust_no, rcpt_dt, rcpt_amt, pay_mthd_cd, rcpt_st_cd",
    "tb_cnsl": "cnsl_no, cust_no, cntr_no, cnsl_dtm, chnl_cd, cnsl_tp_cd, cnsl_emp_no, prc_st_cd, cnsl_cn",
    "tb_vst": "vst_no, cntr_no, vst_dt, vst_tp_cd, vst_emp_no, cnsl_no",
}


def main() -> None:
    T = generate()
    with open("krrental.sql", "w", encoding="utf-8", newline="\n") as f:
        f.write("SET client_encoding = 'UTF8';\n")
        f.write(DDL)
        for name, rows in T.items():
            f.write(f"\nCOPY rntl.{name} ({COLS[name]}) FROM stdin;\n")
            for r in rows:
                f.write("\t".join(copy_value(v) for v in r) + "\n")
            f.write("\\.\n")
        f.write(INDEXES)
        f.write("ANALYZE;\n")
    for name, rows in T.items():
        print(f"{name:10} {len(rows):>8,}")


if __name__ == "__main__":
    main()
