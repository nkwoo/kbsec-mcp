import json

import pytest

from kbsec_mcp.server import mcp


async def _read_json(uri: str) -> dict:
    contents = list(await mcp.read_resource(uri))
    assert len(contents) == 1
    return json.loads(contents[0].content)


async def test_expected_resources_and_templates_are_registered():
    uris = {str(r.uri) for r in await mcp.list_resources()}
    templates = {t.uri_template for t in await mcp.list_resource_templates()}
    assert uris == {"kbsec://tools/catalog", "kbsec://config/status", "kbsec://guide/usage"}
    assert templates == {"kbsec://tools/{tool_name}"}


async def test_tool_catalog_lists_every_registered_tool_once():
    catalog = await _read_json("kbsec://tools/catalog")
    names = [t["name"] for c in catalog["categories"] for t in c["tools"]]
    registered = {t.name for t in await mcp.list_tools()}
    assert catalog["total_tools"] == len(registered) == 74
    assert sorted(names) == sorted(registered)
    assert all(c["category"] != "other" for c in catalog["categories"])


async def test_tool_catalog_flags_exactly_the_14_trading_tools():
    catalog = await _read_json("kbsec://tools/catalog")
    trading = set(catalog["trading_tools"])
    assert len(trading) == 14
    assert "order_kr_place_buy_order" in trading
    assert "order_kr_get_buyable_amount" not in trading


async def test_tool_catalog_extracts_api_code_and_required_params():
    catalog = await _read_json("kbsec://tools/catalog")
    tools = {t["name"]: t for c in catalog["categories"] for t in c["tools"]}
    price = tools["quote_kr_get_price"]
    assert price["api_code"] == "IVU10140"
    assert price["api_path"] == "/api/v1/ivu10140"
    assert price["required_params"] == ["excg_clsf", "shrt_cd"]


async def test_tool_detail_returns_schema_and_description():
    detail = await _read_json("kbsec://tools/order_kr_place_buy_order")
    assert detail["trading"] is True
    assert detail["category"] == "domestic_order"
    assert "ordr_ccd" in detail["input_schema"]["properties"]
    assert "00:지정가" in detail["description"]


async def test_tool_detail_rejects_unknown_tool():
    with pytest.raises(Exception) as exc_info:
        await mcp.read_resource("kbsec://tools/no_such_tool")
    # SDK가 원래 예외를 감싸므로 원인 체인에서 메시지를 확인한다.
    messages = []
    exc = exc_info.value
    while exc is not None:
        messages.append(str(exc))
        exc = exc.__cause__ or exc.__context__
    assert any("알 수 없는 도구" in m for m in messages), messages


async def test_config_status_reports_missing_credentials_without_values(monkeypatch):
    monkeypatch.delenv("KBSEC_APP_KEY", raising=False)
    monkeypatch.setenv("KBSEC_APP_SECRET", "super-secret-value")
    monkeypatch.setenv("KBSEC_ENABLE_TRADING", "yes")

    contents = list(await mcp.read_resource("kbsec://config/status"))
    raw = contents[0].content
    status = json.loads(raw)

    assert status["credentials_configured"] is False
    assert status["missing_env"] == ["KBSEC_APP_KEY"]
    assert status["trading_enabled"] is True
    assert "super-secret-value" not in raw


async def test_usage_guide_is_markdown():
    contents = list(await mcp.read_resource("kbsec://guide/usage"))
    assert contents[0].mime_type == "text/markdown"
    assert "o_msg" in contents[0].content
