# Backend image (Render / Hugging Face Spaces). Settings come from environment variables:
# DATABASE_URL, GROQ_API_KEY, SECRET_KEY, CORS_ORIGINS.
FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1

RUN useradd -m -u 1000 user
WORKDIR /home/user/app

# CPU-only PyTorch keeps the image small.
COPY requirements.txt .
RUN pip install torch --index-url https://download.pytorch.org/whl/cpu \
 && pip install -r requirements.txt

USER user
# Bake the embedding model into the image.
RUN python -c "from sentence_transformers import SentenceTransformer; SentenceTransformer('sentence-transformers/all-MiniLM-L6-v2')"

COPY --chown=user . .

EXPOSE 7860
# Render provides $PORT; Hugging Face Spaces expects 7860.
CMD uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-7860}
