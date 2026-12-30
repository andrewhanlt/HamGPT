FROM python:3.12-slim
RUN pip install --no-cache-dir "requests>=2.32.5,<3" "psycopg[binary]>=3.2.10,<4"
WORKDIR /app
COPY server.py .
USER 10001
CMD ["python","-B","server.py"]
