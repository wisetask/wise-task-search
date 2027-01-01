FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

COPY requirements.txt ./requirements.txt

RUN pip install --no-cache-dir --upgrade pip \
    && pip install --no-cache-dir -r requirements.txt

COPY . /app/semantic_search_api

ENV SEARCH_PORT=8005
EXPOSE ${SEARCH_PORT}
CMD ["sh", "-c", "exec uvicorn semantic_search_api.main:app --host 0.0.0.0 --port \"$SEARCH_PORT\""]
