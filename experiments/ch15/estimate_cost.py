"""월 질문량으로 LLM 토큰·비용·동시 처리량을 견적한다 (이 책 11-2 실측값 기반)."""

# 문항당 평균 (입력 토큰, 출력 토큰, 평균 지연 초, 최대 지연 초)
PROFILES = {
    "스키마만": (13_655, 88, 4.2, 11.1),       # 9장 초기 평가(7dac5ff) schema-only
    "에이전트": (19_321, 348, 26.5, 153.2),     # 9장 초기 평가(7dac5ff) auto-ontology
}

PRICE_IN = 0.0          # 입력 100만 토큰당 단가 (쓰려는 모델의 공개 단가)
PRICE_OUT = 0.0         # 출력 100만 토큰당 단가
CACHE_SHARE = 0.0       # 입력 중 캐시로 처리될 비율 (0이면 캐시 없음으로 계산)
CACHE_PRICE_RATIO = 1.0 # 캐시 입력 단가 / 일반 입력 단가 (공급자 정책)


def monthly_estimate(questions_per_day, workdays, peak_per_minute, profile):
    tin, tout, lat_avg, lat_max = PROFILES[profile]
    n = questions_per_day * workdays
    input_tokens = tin * n
    output_tokens = tout * n
    cached_in = input_tokens * CACHE_SHARE
    billed_in = (input_tokens - cached_in) + cached_in * CACHE_PRICE_RATIO
    cost = (billed_in * PRICE_IN + output_tokens * PRICE_OUT) / 1_000_000
    concurrent = peak_per_minute / 60 * lat_avg   # 리틀의 법칙: 도착률 × 체류 시간
    return n, input_tokens, output_tokens, cost, concurrent, lat_max


if __name__ == "__main__":
    for name in PROFILES:
        n, tin, tout, cost, conc, lat_max = monthly_estimate(200, 22, 10, name)
        print(f"{name}: 월 {n:,}문항"
              f" | 입력 {tin / 1e4:,.0f}만"
              f" / 출력 {tout / 1e4:,.1f}만 토큰"
              f" | 비용 {cost:,.2f}"
              f" | 피크 동시 처리 {conc:.1f}건"
              f" | 최대 지연 {lat_max}초")
