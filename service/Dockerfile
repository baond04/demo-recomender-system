# AI service (FastAPI). Build từ gốc repo recommender-system: docker build -f service/Dockerfile .
FROM python:3.11-slim
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 HF_HOME=/models CHROMA_DIR=/data/chroma
COPY service/requirements.txt service/requirements.txt
RUN pip install --no-cache-dir -r service/requirements.txt
# Tải sẵn mô hình nhúng lúc build để container không cần mạng khi chạy (trừ gọi Gemini)
RUN python -c "from sentence_transformers import SentenceTransformer; SentenceTransformer('intfloat/multilingual-e5-small')"
COPY crs/ crs/
COPY service/ service/
# /data: thư mục ChromaDB (Vector DB), gắn volume ở docker-compose để giữ vector khi dựng lại container
RUN useradd --uid 10001 app && mkdir -p /data/chroma && chown -R app /data
USER app
EXPOSE 8000
CMD ["uvicorn", "service.main:app", "--host", "0.0.0.0", "--port", "8000"]
