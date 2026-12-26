# Build from the repo root, because the backend imports ai/:
#   docker build -f backend/Dockerfile -t sales-ai-backend .
FROM python:3.11-slim

WORKDIR /app/backend

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV PYTHONPATH=/app

RUN apt-get update \
    && apt-get install -y --no-install-recommends build-essential libpq-dev \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt /app/
COPY backend/requirements.txt /app/backend/

# Install CPU-only PyTorch first, because the default build adds gigabytes of GPU libraries
RUN pip install --no-cache-dir --upgrade pip \
    && pip install --no-cache-dir torch --index-url https://download.pytorch.org/whl/cpu \
    && pip install --no-cache-dir -r /app/requirements.txt

# Copy only what the app runs, so a local .env or database never ends up in the image
COPY ai /app/ai
COPY backend/alembic.ini /app/backend/
COPY backend/alembic /app/backend/alembic
COPY backend/app /app/backend/app
COPY backend/scripts /app/backend/scripts

EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
