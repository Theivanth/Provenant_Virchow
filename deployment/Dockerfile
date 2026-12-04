FROM python:3.12-slim

WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app/src

COPY deployment/requirements.txt /app/deployment/requirements.txt
RUN python -m pip install --no-cache-dir -r /app/deployment/requirements.txt
COPY src /app/src
COPY deployment /app/deployment

RUN groupadd --system --gid 10001 virchow \
    && useradd --system --uid 10001 --gid virchow --no-create-home virchow
USER 10001:10001

EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=3s --start-period=10s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=2)"
CMD ["uvicorn", "deployment.api.app:app", "--host", "0.0.0.0", "--port", "8000"]
