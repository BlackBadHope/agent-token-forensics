FROM python:3.12-slim

WORKDIR /app

COPY pyproject.toml README.md LICENSE agent_token_forensics_cli.py ./
COPY agent_token_forensics ./agent_token_forensics

RUN pip install --no-cache-dir --no-deps . \
    && useradd -m -u 10001 appuser

USER appuser

ENV PYTHONUNBUFFERED=1

ENTRYPOINT ["python", "-m", "agent_token_forensics.mcp_server"]
