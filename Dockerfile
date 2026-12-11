# KB증권 OpenAPI MCP 서버 (stdio)
#   docker build -t kbsec-mcp .
#   docker run -i --rm -e KBSEC_APP_KEY=... -e KBSEC_APP_SECRET=... kbsec-mcp
FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /app

COPY pyproject.toml README.md LICENSE ./
COPY kbsec_mcp ./kbsec_mcp
RUN pip install . && useradd --create-home --uid 10001 kbsec

USER kbsec

ENTRYPOINT ["kbsec-mcp"]
