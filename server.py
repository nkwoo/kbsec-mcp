"""저장소 체크아웃에서 `python server.py`로 실행하기 위한 호환 엔트리포인트.

설치 없이 소스에서 바로 실행하던 기존 MCP 클라이언트 설정이 계속 동작하도록 유지한다.
패키지로 설치했다면 `kbsec-mcp` 명령(또는 `uvx kbsec-mcp`)을 사용하면 된다.
"""
from kbsec_mcp.server import main, mcp

__all__ = ["mcp", "main"]

if __name__ == "__main__":
    main()
