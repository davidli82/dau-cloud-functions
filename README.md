# Daily Active Users (DAU) – In‑Memory Python Cloud Functions

A small backend service (cloud-function friendly) that:

1. **Logs user activity** (user_id, timestamp, optional metadata)
2. **Returns today's Daily Active Users (DAU)** = count of unique users who logged activity today
3. **Retrieves all user activity logs for a specific date**

✅ **No external services / databases** — data is stored **in-memory** using a dictionary of sets/lists.  
⚠️ In-memory means the data resets when the process/container restarts (typical for serverless cold starts).

---

## Project structure

- `dau_service/store.py` – in-memory store (dictionary of sets + events list), thread-safe
- `dau_service/handlers.py` – cloud-function handlers (AWS Lambda + generic Python callable style)
- `dau_service/validation.py` – input validation & parsing
- `tests/` – unit tests (pytest)

---

## Requirements

- Python 3.10+ (3.11 recommended)

Install dependencies:

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Run tests:

```bash
pytest -q
```

---

## Local usage (simple demo)

You can run a tiny local demo server with FastAPI (optional) to simulate cloud functions:

```bash
pip install -r requirements-dev.txt
uvicorn dau_service.api:app --reload
```

Then:

```bash
# Log activity
curl -X POST http://127.0.0.1:8000/log_activity \
  -H "Content-Type: application/json" \
  -d '{"user_id":"user1","timestamp":"2026-02-24T12:34:56Z","metadata":{"action":"view_article","article_id":"a1"}}'

# Get today's DAU
curl http://127.0.0.1:8000/dau_today

# Get logs for a date
curl "http://127.0.0.1:8000/activities_by_date?date=2026-02-24"
```

> FastAPI is **optional**. The core deliverable is the in-memory cloud-function handlers.

---

## Cloud function deployment notes

### AWS Lambda (Python)

Handler entrypoints:

- `dau_service.handlers.log_activity_lambda_handler`
- `dau_service.handlers.get_dau_today_lambda_handler`
- `dau_service.handlers.get_activities_by_date_lambda_handler`

Example Lambda event payload for **log activity** (API Gateway HTTP API v2 typical shape):

```json
{
  "body": "{"user_id":"user1","timestamp":"2026-02-24T12:34:56Z","metadata":{"action":"click"}}",
  "headers": {"content-type":"application/json"},
  "isBase64Encoded": false
}
```

### Google Cloud Functions (2nd gen) / Cloud Run

Use the generic callables:

- `dau_service.handlers.log_activity(payload: dict) -> dict`
- `dau_service.handlers.get_dau_today(payload: dict | None) -> dict`
- `dau_service.handlers.get_activities_by_date(payload: dict) -> dict`

You can wrap them with your framework of choice (Flask/FastAPI/etc).

---

## API contracts

### 1) Log activity

**Input**
```json
{
  "user_id": "user1",
  "timestamp": "2026-02-24T12:34:56Z",
  "metadata": {"action":"view_article"}
}
```

**Success**
```json
{"ok": true}
```

**Errors**
- Invalid user_id: `{"ok":false,"error":{"code":"INVALID_USER_ID","message":"..."}}`
- Invalid timestamp: `{"ok":false,"error":{"code":"INVALID_TIMESTAMP","message":"..."}}`

---

### 2) Get today's DAU

**Output**
```json
{"ok": true, "date": "2026-02-24", "daily_active_users": 123}
```

---

### 3) Get activities for a specific date

**Input**
```json
{"date":"2026-02-24"}
```

**Output**
```json
{"ok": true, "date":"2026-02-24", "activities":[...]}
```

---

## Performance & concurrency notes

- The in-memory store uses:
  - `dict[YYYY-MM-DD] -> set(user_id)` for **fast unique counting**
  - `dict[YYYY-MM-DD] -> list(events)` for **log retrieval**
- Updates are protected with a `threading.Lock` to safely handle bursts of concurrent requests.

---

## License

MIT
