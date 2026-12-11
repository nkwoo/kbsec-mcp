"""MCP 리소스: LLM이 도구를 고르고 응답을 해석할 때 참고할 컨텍스트 데이터.

- kbsec://tools/catalog     : 등록된 전체 도구를 카테고리별로 정리한 카탈로그(JSON)
- kbsec://tools/{tool_name} : 도구 하나의 설명/입력 스키마/실거래 여부(JSON)
- kbsec://config/status     : 현재 서버 설정 상태(JSON, 시크릿 값은 노출하지 않음)
- kbsec://guide/usage       : 응답 해석, 실거래 안전장치, 자주 쓰는 코드값 안내(Markdown)

카탈로그와 도구 상세는 실제 등록된 도구 목록에서 매번 만들어 내므로, 도구를 다시 생성해도
리소스 내용이 자동으로 따라간다.
"""
import json
import os
import re

from .app import mcp
from .config import DEFAULT_BASE_URL, DEFAULT_TIMEOUT_SECONDS, _TRUTHY_VALUES

TRADING_MARKER = "⚠️ 실거래 도구"

# 도구 이름 접두어 -> (카테고리 키, 한글 이름). 정의 순서가 카탈로그 출력 순서다.
CATEGORIES: dict[str, tuple[str, str]] = {
    "auth_": ("auth", "인증"),
    "quote_kr_": ("domestic_quote", "국내주식 기본시세"),
    "ranking_kr_": ("domestic_ranking", "국내주식 시세분석"),
    "order_kr_": ("domestic_order", "국내주식 주문"),
    "account_kr_": ("domestic_account", "국내주식 계좌잔고"),
    "orderhist_kr_": ("domestic_order_history", "국내주식 주문내역"),
    "market_kr_": ("domestic_market", "국내 투자정보"),
    "quote_os_": ("overseas_quote", "해외주식 기본시세"),
    "ranking_os_": ("overseas_ranking", "해외주식 시세분석"),
    "order_os_": ("overseas_order", "해외주식 주문"),
    "account_os_": ("overseas_account", "해외주식 계좌잔고"),
    "orderhist_os_": ("overseas_order_history", "해외주식 주문내역"),
}

_API_CODE_RE = re.compile(r"KB증권 API: (\S+) \(POST (\S+)\)")


def _category_of(tool_name: str) -> tuple[str, str]:
    for prefix, category in CATEGORIES.items():
        if tool_name.startswith(prefix):
            return category
    return ("other", "기타")


def _summarize(tool) -> dict:
    description = tool.description or ""
    match = _API_CODE_RE.search(description)
    summary = description.strip().splitlines()[0] if description.strip() else ""
    is_trading = summary.startswith(TRADING_MARKER)
    return {
        "name": tool.name,
        "summary": summary,
        "api_code": match.group(1) if match else None,
        "api_path": match.group(2) if match else None,
        "trading": is_trading,
        "required_params": list(tool.input_schema.get("required", [])),
    }


async def _registered_tools() -> list:
    return await mcp.list_tools()


@mcp.resource(
    "kbsec://tools/catalog",
    name="tool_catalog",
    title="KB증권 도구 카탈로그",
    description="등록된 전체 도구를 카테고리별로 정리한 목록. 각 도구의 KB증권 API 코드, 필수 파라미터, 실거래 여부를 담는다.",
    mime_type="application/json",
)
async def tool_catalog() -> str:
    tools = await _registered_tools()
    groups: dict[str, dict] = {}
    for key, label in CATEGORIES.values():
        groups[key] = {"category": key, "label": label, "tools": []}
    for tool in tools:
        key, label = _category_of(tool.name)
        groups.setdefault(key, {"category": key, "label": label, "tools": []})
        groups[key]["tools"].append(_summarize(tool))

    categories = [g for g in groups.values() if g["tools"]]
    trading_tools = [t["name"] for g in categories for t in g["tools"] if t["trading"]]
    catalog = {
        "total_tools": len(tools),
        "trading_tools": trading_tools,
        "trading_enabled": _trading_enabled(),
        "categories": categories,
    }
    return json.dumps(catalog, ensure_ascii=False, indent=2)


@mcp.resource(
    "kbsec://tools/{tool_name}",
    name="tool_detail",
    title="KB증권 도구 상세",
    description="도구 하나의 전체 설명(파라미터별 코드값 포함), 입력 JSON 스키마, 실거래 여부.",
    mime_type="application/json",
)
async def tool_detail(tool_name: str) -> str:
    tools = {tool.name: tool for tool in await _registered_tools()}
    tool = tools.get(tool_name)
    if tool is None:
        raise ValueError(
            f"알 수 없는 도구입니다: {tool_name}. 사용 가능한 도구는 kbsec://tools/catalog 에서 확인하세요."
        )
    key, label = _category_of(tool.name)
    detail = {
        **_summarize(tool),
        "category": key,
        "category_label": label,
        "description": tool.description,
        "input_schema": tool.input_schema,
    }
    return json.dumps(detail, ensure_ascii=False, indent=2)


def _trading_enabled() -> bool:
    return os.environ.get("KBSEC_ENABLE_TRADING", "false").strip().lower() in _TRUTHY_VALUES


@mcp.resource(
    "kbsec://config/status",
    name="config_status",
    title="서버 설정 상태",
    description="인증 정보 설정 여부, API 서버 주소, 타임아웃, 실거래 허용 여부. appKey/appSecret 값 자체는 노출하지 않는다.",
    mime_type="application/json",
)
def config_status() -> str:
    app_key_set = bool(os.environ.get("KBSEC_APP_KEY"))
    app_secret_set = bool(os.environ.get("KBSEC_APP_SECRET"))
    missing = [
        name
        for name, present in (("KBSEC_APP_KEY", app_key_set), ("KBSEC_APP_SECRET", app_secret_set))
        if not present
    ]
    status = {
        "credentials_configured": not missing,
        "missing_env": missing,
        "base_url": os.environ.get("KBSEC_BASE_URL", DEFAULT_BASE_URL),
        "timeout_seconds": os.environ.get("KBSEC_TIMEOUT_SECONDS", str(DEFAULT_TIMEOUT_SECONDS)),
        "trading_enabled": _trading_enabled(),
    }
    return json.dumps(status, ensure_ascii=False, indent=2)


USAGE_GUIDE = """# KB증권 MCP 사용 가이드

## 응답 해석
- 모든 도구는 KB증권 API 응답의 `dataBody`를 그대로 반환합니다.
- **HTTP 200이어도 업무상 실패일 수 있습니다.** 응답의 `o_msg` 또는 `msg` 필드를 반드시 확인하세요
  (예: 잔고 부족으로 주문 거부).
- 숫자 값도 문자열로 내려옵니다. 계산 전에 숫자로 변환하세요.
- 연속 조회가 필요한 API는 응답의 다음키(`nxt_key` 등)를 다음 호출에 넘겨 이어서 조회합니다.

## 실거래 안전장치
- 주문 접수/정정/취소 도구 14개는 `KBSEC_ENABLE_TRADING=true`일 때만 실행됩니다.
  꺼져 있으면 KB증권에 요청을 보내지 않고 즉시 에러를 반환합니다.
- 실거래 도구의 설명은 `⚠️ 실거래 도구입니다`로 시작합니다.
- 주문 전에는 종목코드, 수량, 단가, 주문구분을 사용자에게 보여주고 **명시적인 확인을 받은 뒤** 호출하세요.
- 매수가능금액 조회(`order_kr_get_buyable_amount`, `order_os_get_buyable_amount` 등)는 주문을 넣지 않으므로 항상 사용할 수 있습니다.

## 인증 오류
- KB증권은 토큰과 함께 발급 당시의 IP/MAC 주소를 검증합니다. VPN 연결이나 Wi-Fi 전환 뒤 모든 호출이
  인증 실패로 거부되면 `auth_revoke_token`을 호출한 다음 다시 시도하세요.
- 토큰 발급은 도구 호출 시 자동으로 처리됩니다.

## 자주 쓰는 코드값
| 파라미터 | 값 |
|---|---|
| `excg_clsf` (거래소구분, 국내) | 0: 통합, 1: KRX, 2: NXT |
| `mkt_clsf` (시장구분, 순위 조회) | 1: 전체, 2: KOSPI, 3: KOSDAQ |
| `mkt_clsf` (시장구분, `quote_kr_get_chart`) | 0: KOSPI, 1: KOSDAQ |
| `chrt_clsf` (차트구분) | D: 일, W: 주, M: 월, Y: 년, B: 분봉, T: 틱 |
| `krx_cd` (거래소코드, 해외) | NAS: 나스닥, NYS: 뉴욕거래소, AMX: 아멕스 |
| `ordr_ccd` (주문구분, 국내) | 00: 지정가, 03: 시장가, 12: 최유리지정가, 13: 최우선지정가, M3: 중간가 |
| `std_crncy_f` (기준통화, 해외 잔고) | 1: 외화기준, 2: 원화기준 |

파라미터별 전체 코드값은 `kbsec://tools/{tool_name}` 리소스의 `description`에 있습니다.
최종 기준은 KB증권 오픈API 공식 문서(https://openapi.kbsec.com/apidoc_b2c)입니다.
"""


@mcp.resource(
    "kbsec://guide/usage",
    name="usage_guide",
    title="KB증권 MCP 사용 가이드",
    description="응답 해석 방법, 실거래 안전장치, 인증 오류 대처, 자주 쓰는 파라미터 코드값.",
    mime_type="text/markdown",
)
def usage_guide() -> str:
    return USAGE_GUIDE
