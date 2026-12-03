FROM python:3.13.7-slim
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
COPY requirements.txt .
RUN python -m pip install --no-cache-dir --only-binary=:all: --no-deps -r requirements.txt && python -m pip check
COPY . .
USER 65534:65534
CMD ["python", "-m", "src.main"]
