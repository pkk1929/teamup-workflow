FROM python:3.12-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

RUN useradd --uid 1001 --create-home worker && chown -R 1001 /app
USER 1001

ENV PYTHONUNBUFFERED=1

CMD ["python", "-m", "entrypoints.worker"]
