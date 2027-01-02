FROM python:3.12-slim
WORKDIR /app
ENV HOME=/tmp PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1
RUN pip install --no-cache-dir fastapi==0.141.1 uvicorn==0.52.1 numpy==2.3.5 yfinance==1.9.0 exchange-calendars==4.13.4 tzdata
COPY api.py provider.py tests.py ./
USER 10001:10001
RUN python tests.py
CMD ["uvicorn","api:app","--host","0.0.0.0","--port","8788","--no-access-log"]
