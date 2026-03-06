FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV PIP_NO_CACHE_DIR=1
ENV PYTHONPATH=/app/src

WORKDIR /app

COPY pyproject.toml README.md LICENSE /app/
COPY src /app/src
COPY dashboard /app/dashboard
COPY examples /app/examples

RUN pip install --upgrade pip && pip install -e .[all]

CMD ["python", "examples/basic_usage.py"]
