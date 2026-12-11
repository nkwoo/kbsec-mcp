"""KB증권 MCP 서버 인스턴스.

tools/*.py, prompts.py, resources.py와 server.py가 공유하는 단일 MCPServer 인스턴스.
순환 import를 피하기 위해 별도 모듈로 분리한다.
"""
from mcp.server import MCPServer

from . import __version__

INSTRUCTIONS = """KB증권 OpenAPI(국내·해외주식 시세, 주문, 계좌)를 호출하는 서버입니다.
- 도구 이름은 `<분류>_<kr|os>_<동작>` 형식입니다 (quote/ranking/order/account/orderhist/market, kr=국내, os=해외).
- 어떤 도구를 쓸지 모르겠다면 `kbsec://tools/catalog` 리소스를, 파라미터 코드값은 `kbsec://tools/{tool_name}` 리소스를 읽으세요.
- HTTP 200이어도 업무상 실패일 수 있으니 응답의 `o_msg`/`msg`를 확인하세요.
- 설명이 `⚠️ 실거래 도구`로 시작하는 도구는 실제 주문을 냅니다. 사용자의 명시적인 확인 없이 호출하지 마세요.
- 네트워크가 바뀐 뒤 인증 오류가 계속되면 `auth_revoke_token`을 호출하고 다시 시도하세요."""

mcp = MCPServer(
    "kbsec",
    title="KB증권 OpenAPI",
    version=__version__,
    instructions=INSTRUCTIONS,
    website_url="https://github.com/nkwoo/kbsec-mcp",
)
