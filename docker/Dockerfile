FROM python:3.12-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY pyproject.toml .
COPY agent/ agent/
COPY fixtures/ fixtures/

ENV PYTHONPATH=/app
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV AGENT_SOURCE=auto

RUN mkdir -p /out

EXPOSE 8000

CMD ["python", "-m", "agent", "--source", "auto", "--out", "/out/report.md"]
