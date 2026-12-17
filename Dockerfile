# ---------- Stage 1: install dependencies and train the model ----------
FROM python:3.12-slim AS builder

WORKDIR /build
ENV PIP_NO_CACHE_DIR=1 PIP_DISABLE_PIP_VERSION_CHECK=1

COPY requirements.txt .
RUN pip install --prefix=/install -r requirements.txt

# Train inside the image so the model is always built with the same
# scikit-learn version that will load it at runtime.
ENV PYTHONPATH=/install/lib/python3.12/site-packages
COPY data/ data/
COPY train.py .
RUN python train.py

# ---------- Stage 2: small runtime image ----------
FROM python:3.12-slim

LABEL org.opencontainers.image.title="diabetes-risk-api" \
      org.opencontainers.image.description="ESOF401 final assignment - ML model serving API"

WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1

COPY --from=builder /install /usr/local
COPY --from=builder /build/model/model.joblib model/model.joblib
COPY app/ app/

# Do not run as root inside the container
RUN useradd --create-home --uid 1000 appuser
USER appuser

EXPOSE 8000

# Docker marks the container "unhealthy" if /health stops answering
HEALTHCHECK --interval=15s --timeout=3s --start-period=10s --retries=3 \
  CMD python -c "import urllib.request,sys; sys.exit(0 if urllib.request.urlopen('http://localhost:8000/health').status==200 else 1)"

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
