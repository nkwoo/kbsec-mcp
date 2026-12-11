import pytest
from pathlib import Path

import kbsec_mcp
import server as root_server
from kbsec_mcp import server

tomllib = pytest.importorskip("tomllib")

ROOT = Path(__file__).resolve().parent.parent


def test_console_script_points_to_server_main():
    pyproject = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    assert pyproject["project"]["scripts"]["kbsec-mcp"] == "kbsec_mcp.server:main"
    assert callable(server.main)


def test_root_server_shim_reuses_package_instance():
    assert root_server.mcp is server.mcp
    assert root_server.main is server.main


def test_package_exposes_version():
    assert kbsec_mcp.__version__
