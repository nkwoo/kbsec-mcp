"""KB증권 OpenAPI MCP 서버 엔트리포인트 (stdio transport).

`kbsec-mcp` 콘솔 스크립트(uvx/pip 설치), `python -m kbsec_mcp`, 저장소 루트의
`python server.py` 모두 이 모듈의 `main()`을 실행한다.
"""
from . import prompts, resources  # noqa: F401  (모듈 import 시 등록)
from .app import mcp
from .tools import (  # noqa: F401  (모듈 import 시 도구 등록)
    auth,
    domestic_account,
    domestic_market,
    domestic_order,
    domestic_order_history,
    domestic_quote,
    domestic_ranking,
    overseas_account,
    overseas_order,
    overseas_order_history,
    overseas_quote,
    overseas_ranking,
)

__all__ = ["mcp", "main"]


def main() -> None:
    mcp.run()


if __name__ == "__main__":
    main()
