FROM python:3.13-slim
WORKDIR /app
COPY requirements.txt requirements.lock ./
RUN pip install --no-cache-dir torch --index-url https://download.pytorch.org/whl/cpu
RUN pip install --no-cache-dir -r requirements.lock --extra-index-url https://download.pytorch.org/whl/cpu
ENV HF_HOME=/app/data/models/huggingface
ENV DATA_DIR=/app/data
ENV EMBEDDING_CACHE=/app/data/processed/embeddings
COPY app app
COPY migrations migrations
COPY alembic.ini .
CMD ["sh", "-c", "alembic upgrade head && uvicorn app.main:app --host 0.0.0.0 --port 8000"]
