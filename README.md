# DevTrack

A small Django API for tracking software issues and the people who report them. Data is stored in JSON files, not a database.

## How to run

Requires Python 3.10+.

```bash
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
python manage.py runserver
```

On macOS/Linux, activate the venv with `source venv/bin/activate`.

The API is available at `http://127.0.0.1:8000`.

## Endpoints

All endpoints live under `/api/` and accept/return JSON.

### Reporters — `GET` / `POST` `/api/reporters/`

| Method | Query | What it does |
|--------|--------|----------------|
| `GET` | — | Returns every reporter. |
| `GET` | `?id=<int>` | Returns one reporter, or `404` if missing. |
| `POST` | — | Creates a reporter. Body: `name`, `email`, `team`. Optional `id` (auto-assigned if omitted). |

Validation: name and team cannot be empty; email must contain `@`. Duplicate IDs return `400`.

Example:

```bash
curl -X POST http://127.0.0.1:8000/api/reporters/ \
  -H "Content-Type: application/json" \
  -d "{\"name\": \"Ada\", \"email\": \"ada@example.com\", \"team\": \"Platform\"}"
```

### Issues — `GET` / `POST` `/api/issues/`

| Method | Query | What it does |
|--------|--------|----------------|
| `GET` | — | Returns every issue. |
| `GET` | `?id=<int>` | Returns one issue, or `404` if missing. |
| `GET` | `?status=<status>` | Returns issues with that status (`open`, `in_progress`, `resolved`, `closed`). |
| `POST` | — | Creates an issue. Body: `title`, `description`, `status`, `priority`, `reporter_id`. Optional `id`. |

Valid priorities: `low`, `medium`, `high`, `critical`. The create response includes a `message` from `describe()` (critical and low priorities use different wording).

Example:

```bash
curl -X POST http://127.0.0.1:8000/api/issues/ \
  -H "Content-Type: application/json" \
  -d "{\"title\": \"Login fails on iOS\", \"description\": \"Tap does nothing\", \"status\": \"open\", \"priority\": \"critical\", \"reporter_id\": 1}"
```

Unsupported methods on either URL return `405`. Invalid JSON or validation errors return `400`.

## Design decision

**Issue subclasses instead of a single `if` on priority when describing an issue.**

`Issue` is the default. `CriticalIssue` and `LowPriorityIssue` override `describe()`. The view picks the class from `priority`, then always calls `validate()` and `describe()` the same way.

That keeps the HTTP layer thin: it does not need to know how urgent copy is written. Adding another priority style is a new subclass, not more branching in the view. Persistence stays a list of dicts in `issues/files/issues.json`, which is enough for a local demo without wiring up a database.

