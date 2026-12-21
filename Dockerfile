# Backend image for Hugging Face Spaces (free CPU: 2 vCPU, 16 GB RAM).
# Settings (DATABASE_URL, GROQ_API_KEY, SECRET_KEY, CORS_ORIGINS) come from the Space's secrets.
FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1

# Spaces run the container as user 1000.
RUN useradd -m -u 1000 user
WORKDIR /home/user/app

# CPU-only PyTorch first (~200 MB instead of ~2 GB with GPU libraries), then the rest.
COPY requirements.txt .
RUN pip install torch --index-url https://download.pytorch.org/whl/cpu \
 && pip install -r requirements.txt

USER user
# Download the embedding model at build time, so a fresh start doesn't wait for it.
RUN python -c "from sentence_transformers import SentenceTransformer; SentenceTransformer('sentence-transformers/all-MiniLM-L6-v2')"

COPY --chown=user . .

EXPOSE 7860
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "7860"]
