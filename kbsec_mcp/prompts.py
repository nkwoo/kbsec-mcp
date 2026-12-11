"""MCP 프롬프트: 자주 쓰는 분석/조회 흐름을 도구 호출 순서까지 담은 템플릿.

모든 프롬프트는 조회 도구만 사용하도록 안내한다. 주문 준비 프롬프트(prepare_order)도
주문 도구를 바로 호출하지 않고, 사용자에게 주문 내용을 확인받은 뒤에만 호출하도록 지시한다.
"""
from .app import mcp

_RESPONSE_NOTE = (
    "각 응답의 `o_msg`/`msg` 필드로 업무상 실패 여부를 먼저 확인하고, "
    "숫자 필드는 문자열이므로 숫자로 바꿔 계산하세요."
)


@mcp.prompt(
    name="analyze_domestic_stock",
    title="국내 종목 분석",
    description="국내 주식 한 종목의 현재가, 호가, 투자자 동향, 차트, 기업개요를 조회해 요약합니다.",
)
def analyze_domestic_stock(stock_code: str, exchange: str = "0") -> str:
    return f"""국내 주식 종목 `{stock_code}`를 분석해 주세요.

다음 순서로 KB증권 도구를 호출하세요.
1. `quote_kr_get_price` (excg_clsf="{exchange}", shrt_cd="{stock_code}"): 현재가, 등락률, 거래량, 재무/투자지표
2. `quote_kr_get_orderbook` (is_cd="{stock_code}"): 매수/매도 호가 잔량
3. `quote_kr_get_investor_trend` (is_cd="{stock_code}"): 기관/외국인/개인 매매동향
4. `quote_kr_get_chart` (is_cd="{stock_code}", chrt_clsf="D", inq_clsf="2", inq_cnt="60", info_ccd="2"): 최근 60거래일 일봉.
   mkt_clsf는 종목이 KOSPI면 "0", KOSDAQ이면 "1"입니다. 모르면 먼저 `quote_kr_get_stock_info`로 확인하세요.
5. `quote_kr_get_company_overview` (is_cd="{stock_code}"): 기업개요

{_RESPONSE_NOTE}

결과는 다음 형식으로 정리하세요.
- 한 줄 요약
- 가격/거래 현황 (현재가, 전일 대비, 거래량, 52주 고저가 등)
- 수급 (투자자별 순매수 흐름)
- 추세 (최근 60거래일 흐름, 이동평균 대비 위치)
- 기업 개요와 주요 투자지표 (PER, PBR 등 응답에 있는 값만)
- 확인이 필요한 리스크

조회 결과에 근거한 사실만 쓰고, 매수/매도 권유는 하지 마세요."""


@mcp.prompt(
    name="analyze_overseas_stock",
    title="해외 종목 분석",
    description="해외 주식 한 종목의 현재가, 호가, 체결, 차트를 조회해 요약합니다.",
)
def analyze_overseas_stock(stock_code: str, exchange_code: str = "NAS") -> str:
    return f"""해외 주식 종목 `{stock_code}` (거래소 `{exchange_code}`)를 분석해 주세요.
거래소코드는 NAS: 나스닥, NYS: 뉴욕거래소, AMX: 아멕스입니다.

다음 순서로 KB증권 도구를 호출하세요.
1. `quote_os_get_stock_info`: 종목 기본정보
2. `quote_os_get_price` (krx_cd="{exchange_code}", is_cd="{stock_code}"): 현재가와 등락
3. `quote_os_get_orderbook`: 호가 잔량
4. `quote_os_get_time_trades`: 최근 체결 흐름
5. `quote_os_get_chart`: 일봉 추세

각 도구의 필수 파라미터는 `kbsec://tools/{{tool_name}}` 리소스에서 확인하세요.
{_RESPONSE_NOTE}

결과는 한 줄 요약, 가격/거래 현황, 단기 체결 흐름, 추세, 확인이 필요한 리스크 순으로 정리하세요.
조회 결과에 근거한 사실만 쓰고, 매수/매도 권유는 하지 마세요."""


@mcp.prompt(
    name="review_portfolio",
    title="보유 자산 점검",
    description="국내/해외 계좌 잔고와 손익을 조회해 포트폴리오 현황을 정리합니다.",
)
def review_portfolio(scope: str = "all") -> str:
    scope = scope.strip().lower()
    steps: list[str] = []
    if scope in ("all", "domestic", "kr"):
        steps += [
            "`account_kr_get_balance_trade_basis`: 국내 잔고와 총자산 평가(체결기준)",
            "`account_kr_get_holdings`: 국내 보유 종목별 수량, 평균단가, 평가손익",
            "`account_kr_get_deposit_details`: 국내 예수금",
        ]
    if scope in ("all", "overseas", "os"):
        steps += [
            '`account_os_get_balance` (std_crncy_f="2"): 해외 잔고 평가(원화기준)',
            "`account_os_get_margin`: 글로벌원마켓 통합증거금 사용현황",
        ]
    if not steps:
        return f"scope 값 `{scope}`를 알 수 없습니다. all, domestic, overseas 중 하나를 사용하세요."

    numbered = "\n".join(f"{i}. {step}" for i, step in enumerate(steps, start=1))
    return f"""내 KB증권 계좌의 보유 자산을 점검해 주세요 (범위: {scope}).

다음 도구를 호출하세요.
{numbered}

{_RESPONSE_NOTE}
연속 조회 키(nxt_key 등)가 응답에 있으면 이어서 조회해 전체 보유 종목을 빠짐없이 모으세요.

결과는 다음 형식으로 정리하세요.
- 총자산, 예수금, 주식 평가금액, 총 평가손익(금액/수익률)
- 보유 종목 표: 종목명, 수량, 평균단가, 현재가, 평가금액, 손익률, 비중
- 비중이 큰 종목과 손실이 큰 종목
- 국내/해외 자산 배분 (범위가 all일 때)

이 점검은 조회만 합니다. 주문 도구는 호출하지 마세요."""


@mcp.prompt(
    name="market_briefing",
    title="시장 브리핑",
    description="국내 시장종합, 거래대금/등락률 상위, 세계지수, 환율을 조회해 오늘의 시장을 요약합니다.",
)
def market_briefing() -> str:
    return f"""오늘의 시장 브리핑을 작성해 주세요.

다음 도구를 호출하세요.
1. `quote_kr_get_market_status`: 장운영 상태 (장중/장마감 여부)
2. `market_kr_get_market_summary`: 국내 시장종합
3. `ranking_kr_get_top_trading_value` (mkt_clsf="1", inq_cnt="10"): 거래대금 상위 10
4. `ranking_kr_get_top_change_rate`: 등락률 상위
5. `market_kr_get_sector_ranking`: 업종 랭킹
6. `market_kr_get_world_indices`: 세계지수
7. `market_kr_get_exchange_rates`: 환율

각 도구의 필수 파라미터는 `kbsec://tools/{{tool_name}}` 리소스에서 확인하세요.
{_RESPONSE_NOTE}

결과는 다음 형식으로 정리하세요.
- 시장 한 줄 요약과 장운영 상태
- 국내 지수와 수급
- 거래대금 상위와 급등 종목, 강세/약세 업종
- 주요 해외 지수와 환율

조회 결과에 근거한 사실만 쓰세요."""


@mcp.prompt(
    name="prepare_order",
    title="주문 전 점검",
    description="주문 가능 금액과 현재가를 확인하고 주문 내용을 정리합니다. 사용자의 명시적 확인 없이 주문하지 않습니다.",
)
def prepare_order(stock_code: str, side: str, quantity: str, price: str = "", market: str = "domestic") -> str:
    market = market.strip().lower()
    price_text = price or "시장가 (단가 미지정)"
    if market in ("overseas", "os"):
        checks = (
            "1. `quote_os_get_price`: 현재가 확인\n"
            "2. `order_os_get_buyable_amount`: 통화별 주문가능금액 확인\n"
            "3. 매도라면 `account_os_get_balance`로 보유 수량 확인"
        )
        order_tool = "`order_os_place_order`"
    else:
        checks = (
            f'1. `quote_kr_get_price` (excg_clsf="0", shrt_cd="{stock_code}"): 현재가와 호가 단위 확인\n'
            f'2. `order_kr_get_buyable_amount` (is_no="{stock_code}"): 매수 가능 금액/수량 확인\n'
            "3. 매도라면 `account_kr_get_holdings`로 보유 수량 확인"
        )
        order_tool = (
            "`order_kr_place_buy_order` (매수) 또는 `order_kr_place_sell_order` (매도)"
        )

    return f"""다음 주문을 준비해 주세요. 아직 주문하지 마세요.

- 종목: {stock_code}
- 매수/매도: {side}
- 수량: {quantity}
- 단가: {price_text}
- 시장: {market}

먼저 아래 조회로 주문이 가능한지 점검하세요.
{checks}

{_RESPONSE_NOTE}

점검 결과를 바탕으로 주문 요약(종목, 매수/매도, 수량, 단가, 주문구분, 예상 금액)과
주의사항(현재가와 단가 차이, 가능 금액 초과 여부 등)을 보여주세요.

그 다음 사용자에게 "이대로 주문할까요?"라고 묻고, 사용자가 명시적으로 승인한 경우에만
{order_tool}를 호출하세요. 승인 전에는 어떤 주문 도구도 호출하지 마세요.
주문 도구는 `KBSEC_ENABLE_TRADING=true`일 때만 동작합니다. 차단 에러가 나오면 설정을 바꾸라고
권하지 말고, 차단되어 있다는 사실만 알리세요."""
