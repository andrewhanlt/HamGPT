FROM python:3.11-slim
RUN pip install --no-cache-dir "fastapi>=0.115,<1" "uvicorn>=0.30,<1" "pypdf>=6.10,<8" "httpx>=0.27,<1"
WORKDIR /app
COPY api.py .
CMD ["uvicorn","api:app","--host","0.0.0.0","--port","8096","--no-access-log"]
