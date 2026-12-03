# NetPulse

A small FastAPI network-device monitoring API with persistent SQLite storage.

From the project root, create and activate a virtual environment, then install
dependencies and start the API:

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m uvicorn app.main:app --reload
```

In VS Code, select the `.venv` interpreter. Open
http://127.0.0.1:8000/docs for the API endpoints. FastAPI generates
http://127.0.0.1:8000/openapi.json from the route definitions and Pydantic
models, including examples, validation rules, and documented responses.

## Swagger walkthrough

Use **Try it out** with fresh device IDs. The examples below assume an empty
database; existing devices and alerts persist across restarts.

1. POST `/devices` with the following body; expect HTTP 201.

	```json
	{
	  "device_id": "RTR-101",
	  "name": "Branch Router",
	  "device_type": "router",
	  "ip_address": "192.168.10.1",
	  "status": "online"
	}
	```

2. POST `/devices` with `SW-102`, `Floor Switch`, `switch`, `192.168.10.2`,
	and `online`. GET `/devices/summary` reports two online devices and the
	device types `router` and `switch`.
3. PATCH `/devices/{device_id}/status` with `RTR-101` as the device ID and
	`{"status": "offline"}` as the body; expect HTTP 200 and offline status.
4. GET `/alerts`; expect one alert for `RTR-101`. Repeat the PATCH and GET:
	the count remains one. Registering `RTR-101` again returns HTTP 409.
5. GET `/devices/RTR-101/probe`, then restart Uvicorn and GET `/devices` and
	`/alerts` to confirm that the records remain.

GET `/health` returns `{"status": "ok"}`. Missing devices return HTTP 404;
invalid field values or IPv4 addresses return HTTP 422.

## Architecture

- Routes validate requests; application-level exception handlers map domain
	errors to HTTP responses.
- The service enforces registration and status-transition rules.
- The SQLAlchemy repository stores devices and alerts in `netpulse.db` in the
	project root. A request-scoped session commits both together or rolls back.
- The event creates and saves an alert when a device goes offline.

These modules run as one deployable application, a modular monolith. The
in-memory repository remains available for isolated service tests. The SQLite
file is local data and is excluded from Git. Run from the project root so the
application uses the same database on each start.

## Python runtime

Uvicorn is the ASGI server and FastAPI is the ASGI application. ASGI supports
async endpoints such as the simulated probe, while the older WSGI interface is
synchronous. The probe's database lookup runs in a synchronous dependency on
a worker thread before the async simulation, rather than blocking the event loop.

GET `/devices/summary` reports device totals, status counts, and sorted unique
device types. GET `/devices/{device_id}/probe` performs a deterministic async
simulation only; it does not contact a device, change status, or create alerts.

Run the sequential-versus-concurrent wait demonstration from the project root:

```bash
python -m examples.async_probe_demo
```

The CRUD demonstration uses a temporary database and deletes only its sample
device, without adding a public DELETE endpoint:

```bash
python -m examples.sqlite_crud_demo
```

Run the isolated tests from the project root:

```bash
python -m pytest -q
```

## Structured logs and request tracing

Application events are emitted as one JSON object per line. Each HTTP response
includes `X-Request-ID`; a valid client value containing 1-64 letters,
numbers, underscores, or hyphens is reused, otherwise NetPulse generates one.
The `request_id` correlates route, service, and request-completion events;
`device_id` identifies the device involved and is not a request correlation ID.

Events include an ISO-8601 `timestamp`, `level`, and `event`. Registration and
status transitions are logged at INFO, handled 404/409 domain errors at
WARNING, and unexpected failures at ERROR with a stack trace that excludes the
exception message. Request-completion events include the method, route path,
HTTP status, and duration in milliseconds. Uvicorn startup and access logs
remain plain text.

Never log request bodies, credentials, tokens, personal data, or nested
sensitive structures. A last-resort processor masks top-level fields named
`password`, `token`, `api_key`, `authorization`, or `secret`, regardless of
case; developers must still avoid logging sensitive data in the first place.
The API uses synchronous SQLAlchemy sessions within FastAPI's ASGI application.
FastAPI runs synchronous route and dependency work in a worker thread, while
the async probe remains non-blocking; this keeps the existing database and
transaction boundary without introducing an async database driver.