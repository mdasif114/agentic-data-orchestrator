FROM python:3.12-slim
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
WORKDIR /app
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt
COPY --chown=65532:65532 app ./app
COPY --chown=65532:65532 tools ./tools
USER 65532:65532
EXPOSE 8010
CMD ["uvicorn", "app.api:app", "--host", "0.0.0.0", "--port", "8010", "--workers", "1", "--no-access-log"]
