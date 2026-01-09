# Multi-stage build para servicio ML optimizado

# Stage 1: Training (opcional, solo para entrenar modelos)
FROM python:3.11-slim as trainer

WORKDIR /app

# Instalar dependencias del sistema
RUN apt-get update && apt-get install -y \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

# Copiar requirements
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copiar código de entrenamiento
COPY training/ ./training/
COPY data/ ./data/

# Este stage se usa solo para entrenar modelos
# docker build --target trainer -t leads-ai-ml-trainer .


# Stage 2: Inference (producción)
FROM python:3.11-slim

WORKDIR /app

# Instalar dependencias mínimas del sistema
RUN apt-get update && apt-get install -y \
    --no-install-recommends \
    ca-certificates \
    && rm -rf /var/lib/apt/lists/*

# Copiar requirements
COPY requirements.txt .

# Instalar solo dependencias necesarias para inferencia
RUN pip install --no-cache-dir -r requirements.txt

# Crear directorios
RUN mkdir -p models/urgency_classifier models/response_generator inference

# Copiar código de inferencia
COPY inference/ ./inference/

# Los modelos entrenados se montarán como volumen o se copiarán después de entrenar
# COPY models/ ./models/

# Exponer puerto
EXPOSE 8000

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=60s --retries=3 \
    CMD python -c "import requests; requests.get('http://localhost:8000/health')"

# Comando para ejecutar
CMD ["python", "-m", "uvicorn", "inference.api:app", "--host", "0.0.0.0", "--port", "8000"]
