# NetPulse

Network monitoring API built as a small modular monolith (FastAPI, in-memory storage).

- `app/routes` – HTTP endpoints
- `app/services` – business logic
- `app/repositories` – in-memory data access
- `app/events.py` – in-process event bus

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Start

```bash
uvicorn app.main:app --reload
```

## Test

```bash
pytest
```
