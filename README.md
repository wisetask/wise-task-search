# WiseTask Semantic Search API

Сервис строит эмбеддинги задач и плагинов с помощью `BAAI/bge-m3` и ищет похожие записи в PostgreSQL по косинусному расстоянию.

## Запуск

Укажи строку подключения PostgreSQL в `DATABASE_URL` и настрой публичный JWT-ключ. При запуске сервис применит SQL из `migrations/` и запишет применённые версии в `search_schema_migrations`. PostgreSQL должен иметь доступное расширение pgvector (0.8 или новее), а пользователь подключения должен иметь права на создание расширения, таблиц и индексов.

```bash
docker build -t wise-task-search .
docker run --rm --name wise-task-search -p 8001:8001 -e DATABASE_URL -e JWT_ISSUER -e JWT_AUDIENCE wise-task-search
curl http://localhost:8001/health
```

Контейнер должен иметь сетевой доступ к PostgreSQL по адресу из `DATABASE_URL`. Сервис использует локальную модель из `BGE_M3_MODEL_PATH` или каталога `bge_m3_model`, если он есть. В остальных случаях он загружает `BAAI/bge-m3` с Hugging Face или из локального кэша.

## JWT

Помести публичный RSA-ключ сервиса авторизации в `keys/jwt-public.pem` или укажи путь внутри контейнера через `JWT_PUBLIC_KEY_PATH`. Файл можно примонтировать в контейнер в режиме чтения. Сервис требует ключ при запуске. Поддерживаются токены RS256 с обязательным `exp`. Если токены содержат `aud`, задай ожидаемое значение в `JWT_AUDIENCE`. Для проверки издателя задай `JWT_ISSUER`.

Все маршруты `/api/v1/*` требуют `Authorization: Bearer <JWT>`. `/health` доступен без токена.

## API

| Метод | Путь | Параметры |
| --- | --- | --- |
| GET | `/api/v1/task` | `query`, `page`, `size` |
| GET | `/api/v1/plugin` | `query`, `page`, `size` |
| POST | `/api/v1/task/bulk` | JSON-массив задач |
| POST | `/api/v1/plugin/bulk` | JSON-массив плагинов |

В bulk обязательны `id` (UUID) и `name`. Можно передать `description` и `category`, а для плагинов также `graph_type` и `plugin_type`. Повторная загрузка того же UUID обновляет запись. Ответ содержит количество принятых записей в поле `indexed`.

```bash
curl -X POST http://localhost:8001/api/v1/task/bulk \
  -H "Authorization: Bearer $TOKEN" \
  -H 'Content-Type: application/json' \
  -d '[{"id":"3fa85f64-5717-4562-b3fc-2c963f66afa6","name":"Задача о паросочетаниях","category":"graph"}]'

curl --get http://localhost:8001/api/v1/task \
  -H "Authorization: Bearer $TOKEN" \
  --data-urlencode 'query=паросочетания' \
  --data 'page=0' --data 'size=10'
```

Нумерация страниц начинается с 0. Размер страницы от 1 до 50, по умолчанию 10. Поиск возвращает `items`, `page`, `has_previous` и `has_next`.
