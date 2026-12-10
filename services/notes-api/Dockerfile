# syntax=docker/dockerfile:1

# ---------- Stage 1: залежності у віртуальному оточенні ----------
FROM python:3.13-slim AS builder
WORKDIR /build
ENV PIP_NO_CACHE_DIR=1 PIP_DISABLE_PIP_VERSION_CHECK=1
RUN python -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"
COPY requirements.txt .
# pip у фінальному образі не потрібен — після встановлення прибираємо його з venv
RUN pip install --upgrade pip \
 && pip install -r requirements.txt \
 && pip uninstall -y pip

# ---------- Stage 2: мінімальний runtime ----------
FROM python:3.13-slim
ARG APP_VERSION=dev
ENV PATH="/opt/venv/bin:$PATH" \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    APP_VERSION=${APP_VERSION}
LABEL org.opencontainers.image.title="notes-api" \
      org.opencontainers.image.version="${APP_VERSION}"

# Оновлюємо системні пакети (виправлення вразливостей) і прибираємо
# pip/setuptools базового образу — у runtime вони не потрібні.
RUN apt-get update \
 && apt-get upgrade -y --no-install-recommends \
 && rm -rf /var/lib/apt/lists/*
RUN python -m pip uninstall -y pip setuptools wheel
RUN groupadd --system app && useradd --system --gid app --no-create-home app
WORKDIR /app
COPY --from=builder /opt/venv /opt/venv
COPY app ./app

USER app
EXPOSE 8000
HEALTHCHECK --interval=15s --timeout=3s --start-period=10s --retries=3 \
  CMD python -c "import urllib.request,sys; sys.exit(0 if urllib.request.urlopen('http://127.0.0.1:8000/health').status==200 else 1)"
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
