# Job Orchestrator

Система для асинхронного выполнения команд на множестве хостов с поддержкой 
approval workflow, host‑level блокировок, идемпотентности, retry, outbox pattern и приоритетов.

---

## Старт


```bash
git clone <repo-url>
cd job_orchestrator
make all
```

API будет доступно по адресу: `http://localhost:8000/api/v1/`.


---

## Основные эндпоинты API

Базовый URL: `http://localhost:8000/api/v1/`
### Основные эндпоинты API

- **`POST /webhook/jobs`**  
  Создание задачи (идемпотентно).

- **`GET /jobs/{job_id}`**  
  Агрегированный статус задачи.

- **`GET /jobs/{job_id}/executions`**  
  Детализация по хостам.

- **`POST /jobs/{job_id}/approve`**  
  Одобрение задачи (переводит из `WAIT_APPROVAL` в очередь).

- **`POST /jobs/{job_id}/reject`**  
  Отклонение задачи.

- **`POST /jobs/{job_id}/cancel`**  
  Отмена задачи (останавливает невыполненные `Execution`).

- **`GET /executions/{execution_id}/logs`**  
  Логи выполнения команды.

- **`GET /hosts/{host_id}/blocks`**  
  Список блокировок хоста.

- **`PUT /hosts/{host_id}/blocks`**  
  Полная замена списка блокировок.

- **`DELETE /hosts/{host_id}/blocks/{command_type_id}`**  
  Удаление блокировки.

---

## Примеры запросов (curl)

### Создание задачи 
```bash
curl -X POST http://localhost:8000/api/v1/webhook/jobs \
  -H "Content-Type: application/json" \
  -d '{"external_id": "test-001", "command_type": "PING", "hosts_selector": {"type": "id", "values": [1]}, "params": {}}'
```

### Получение статуса задачи
```bash
curl -X GET http://localhost:8000/api/v1/jobs/593ab572-04e9-4b69-997b-6ee67f28d2f2
```

### Установить блокировки на хосте
```bash
curl -X PUT http://localhost:8000/api/v1/hosts/1/blocks \
  -H "Content-Type: application/json" \
  -d '{"command_type_ids": [1,2]}'
```

---

## Тестирование

```bash
make test 
```

Тесты используют SQLite в памяти и выполняются изолированно.

### Покрытие: 
- unit (модели, сервисы, валидаторы)
- интеграционный (webhook → outbox → dispatch → run_execution → success).

---

## Модели и приложения

### jobs

- Модели: `Job`, `CommandType`, `JobHost`.  
- Отвечают за задачи, типы команд и связь задач с хостами.

### executions

- Модель: `Execution`.  
- Хранит информацию о выполнении команды на одном хосте: статус, логи, количество попыток (`retry`), временные метки.

### hosts

- Модели: `Host`, `HostCommandBlock`.  
- Управляют хостами и блокировками команд на уровне хоста.

### outbox

- Модель: `OutboxEvent`.  
- Реализует паттерн `outbox` для надёжной асинхронной доставки событий (гарантия *at‑least‑once*).

### approvals

- Модель: `Approval`.  
- Фиксирует состояние согласования задачи.

---

### Idempotency

- `external_id` + `signature` (sha256 от команды, хостов и параметров).
- При повторном webhook с тем же `external_id` возвращается существующий `job_id`, новая задача не создаётся.

---

### Outbox pattern

- `OutboxEvent` создаётся в той же транзакции, что и `Job`.
- Периодическая задача `dispatch_outbox_events` забирает события со статусом `NEW` или `FAILED` (с попытками `< max_attempts`).
- Используется `select_for_update(skip_locked=True)` для параллельной обработки разных событий.
- После успешного вызова `dispatch_job.delay()` событие помечается `PROCESSED`.
- Упрощение: событие не ждёт фактического выполнения `dispatch_job` (at‑least‑once доставка в очередь).

---

### Retry и timeout

- `run_execution`:
  - `max_retries=3`,
  - `retry_backoff=60` ,
  - `soft_time_limit=30` .
- `dispatch_job`: `autoretry_for` для временных ошибок БД (до 5 раз).
- Типы ошибок:
  - `ConnectionError`, `TimeoutError` - retry;
  - `RuntimeError` – permanent failure.

---

### Ограничение параллелизма на хосте (per‑host)

- Redis lock: `host_lock:{host_id}`.
- В `run_execution` перед вызовом агента выполняется `acquire_host_lock()`. Если блокировка уже занята – задача возвращается в очередь через `self.retry(countdown=10)`.
- Блокировка освобождается в `finally`.

---

### Host‑level блокировки

- Модель `HostCommandBlock` запрещает выполнение команды определённого типа на хосте.
- При `dispatch_job` для заблокированного хоста создаётся `Execution` со статусом `BLOCKED`.
- При удалении блокировки через `DELETE /hosts/{id}/blocks/{command_type_id}`:
  - Все `Execution` с `status=BLOCKED` для этой пары переходят в `QUEUED` и отправляются в очередь (chunking по 100).

---

### Chunking 

- Создание `JobHost`: пачки по 100 записей через `bulk_create`.
- Отправка `run_execution`: группы по 100 задач в `group.apply_async()`.

---

### Отмена job 

- `POST /jobs/{job_id}/cancel` переводит `Job` в статус `CANCELLED`, а все `Execution` со статусами `QUEUED`, `RUNNING`, `RETRY` – в `CANCELLED`.
- Уже завершённые (`SUCCESS`/`FAILED`) не трогаются.

---


### Логирование

- Логи:
  - `logs/jobs.log`
  - `logs/executions.log`
  - `logs/outbox.log`
  - `logs/approvals.log`
- Метрики: логирование времени ожидания в outbox, количества успешных/упавших задач.

---

### Упрощения 

- Отсутствие авторизации.
- Селектор хостов – только по `id` или `hostname`.
- Метрики – только логирование.

---
