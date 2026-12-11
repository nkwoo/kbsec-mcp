import re

import pytest

from kbsec_mcp.server import mcp

EXPECTED_PROMPTS = {
    "analyze_domestic_stock": {"stock_code": "005930"},
    "analyze_overseas_stock": {"stock_code": "AAPL"},
    "review_portfolio": {},
    "market_briefing": {},
    "prepare_order": {"stock_code": "005930", "side": "매수", "quantity": "1"},
}


async def _render(name: str, arguments: dict) -> str:
    result = await mcp.get_prompt(name, arguments)
    return "\n".join(m.content.text for m in result.messages)


async def test_expected_prompts_are_registered():
    names = {p.name for p in await mcp.list_prompts()}
    assert names == set(EXPECTED_PROMPTS)


@pytest.mark.parametrize("name,arguments", EXPECTED_PROMPTS.items())
async def test_prompts_only_reference_registered_tools(name, arguments):
    text = await _render(name, arguments)
    registered = {t.name for t in await mcp.list_tools()}
    referenced = set(re.findall(r"`([a-z]+_(?:kr|os)_[a-z_]+)`", text))
    assert referenced, f"{name} should reference at least one tool"
    assert referenced <= registered, referenced - registered


async def test_analyze_domestic_stock_fills_in_stock_code():
    text = await _render("analyze_domestic_stock", {"stock_code": "005930"})
    assert 'shrt_cd="005930"' in text


@pytest.mark.parametrize("scope,expected,unexpected", [
    ("domestic", "account_kr_get_holdings", "account_os_get_balance"),
    ("overseas", "account_os_get_balance", "account_kr_get_holdings"),
])
async def test_review_portfolio_respects_scope(scope, expected, unexpected):
    text = await _render("review_portfolio", {"scope": scope})
    assert expected in text
    assert unexpected not in text


async def test_review_portfolio_rejects_unknown_scope():
    text = await _render("review_portfolio", {"scope": "crypto"})
    assert "알 수 없습니다" in text


async def test_prepare_order_requires_explicit_confirmation():
    text = await _render("prepare_order", EXPECTED_PROMPTS["prepare_order"])
    assert "아직 주문하지 마세요" in text
    assert "명시적으로 승인한 경우에만" in text
