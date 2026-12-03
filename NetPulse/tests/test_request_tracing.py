import json
import re

import pytest
import structlog
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.db import database
from app.db.database import Base, get_session
from app.db.dependencies import get_device_service
from app.main import app


@pytest.fixture
def client(tmp_path, monkeypatch):
    engine = create_engine(
        f"sqlite:///{tmp_path / 'tracing.db'}",
        connect_args={"check_same_thread": False},
    )
    monkeypatch.setattr(database, "engine", engine)
    session_factory = sessionmaker(bind=engine)
    original_overrides = app.dependency_overrides.copy()

    def override_get_session():
        session = session_factory()
        try:
            yield session
            session.commit()
        except BaseException:
            session.rollback()
            raise
        finally:
            session.close()

    app.dependency_overrides[get_session] = override_get_session
    try:
        with TestClient(app) as test_client:
            yield test_client
    finally:
        app.dependency_overrides.clear()
        app.dependency_overrides.update(original_overrides)
        engine.dispose()


def json_log_events(caplog):
    events = []
    for record in caplog.records:
        try:
            events.append(json.loads(record.getMessage()))
        except json.JSONDecodeError:
            continue
    return events


def test_request_id_generated_supplied_and_invalid(client, caplog):
    caplog.set_level("INFO", logger="app")

    generated = client.get("/health")
    supplied = client.get("/health", headers={"X-Request-ID": "lab-trace-101"})
    invalid = client.get("/health", headers={"X-Request-ID": "not safe!"})

    assert re.fullmatch(r"[0-9a-f]{32}", generated.headers["X-Request-ID"])
    assert supplied.headers["X-Request-ID"] == "lab-trace-101"
    assert re.fullmatch(r"[0-9a-f]{32}", invalid.headers["X-Request-ID"])
    assert invalid.headers["X-Request-ID"] != "not safe!"
    completed = [
        event
        for event in json_log_events(caplog)
        if event.get("event") == "request_completed"
    ]
    assert len(completed) == 3
    assert all(event.get("timestamp") for event in completed)
    assert all(event.get("level") == "info" for event in completed)
    assert completed[1]["request_id"] == "lab-trace-101"


def test_workflow_events_share_request_id_and_alert_is_not_duplicated(
    client, caplog
):
    caplog.set_level("INFO", logger="app")
    device = {
        "device_id": "RTR-401",
        "name": "Branch Router",
        "device_type": "router",
        "ip_address": "192.168.10.41",
        "status": "online",
    }
    assert client.post(
        "/devices", json=device, headers={"X-Request-ID": "lab-trace-401"}
    ).status_code == 201

    for _ in range(2):
        response = client.patch(
            "/devices/RTR-401/status",
            json={"status": "offline"},
            headers={"X-Request-ID": "lab-trace-401"},
        )
        assert response.status_code == 200
        assert response.headers["X-Request-ID"] == "lab-trace-401"

    assert len(client.get("/alerts").json()) == 1
    events = json_log_events(caplog)
    workflow_events = [
        event
        for event in events
        if event.get("event")
        in {
            "device_registration_requested",
            "device_registered",
            "device_status_changed",
            "offline_alert_created",
        }
    ]
    assert all(event["request_id"] == "lab-trace-401" for event in workflow_events)
    assert [event["event"] for event in workflow_events].count(
        "device_status_changed"
    ) == 1
    assert [event["event"] for event in workflow_events].count(
        "offline_alert_created"
    ) == 1
    completions = [
        event
        for event in events
        if event.get("event") == "request_completed"
        and event.get("request_id") == "lab-trace-401"
    ]
    assert len(completions) == 3
    assert all(event["status_code"] == 200 for event in completions[1:])
    assert all("?" not in event["path"] for event in completions)


def test_handled_not_found_logs_one_warning_and_preserves_response(client, caplog):
    caplog.set_level("INFO", logger="app")

    response = client.get(
        "/devices/unknown-404", headers={"X-Request-ID": "lab-trace-301"}
    )

    assert response.status_code == 404
    assert response.json() == {"detail": "Device 'unknown-404' was not found."}
    assert response.headers["X-Request-ID"] == "lab-trace-301"
    events = json_log_events(caplog)
    warnings = [event for event in events if event.get("level") == "warning"]
    assert len(warnings) == 1
    assert warnings[0]["event"] == "request_domain_error"
    assert warnings[0]["error_type"] == "DeviceNotFoundError"
    assert warnings[0]["device_id"] == "unknown-404"
    completion = [event for event in events if event.get("event") == "request_completed"]
    assert len(completion) == 1
    assert completion[0]["status_code"] == 404


def test_unexpected_error_keeps_request_id_and_omits_exception_message(
    client, caplog
):
    caplog.set_level("INFO", logger="app")

    def fail_service():
        raise RuntimeError("credential-value-must-not-be-logged")

    app.dependency_overrides[get_device_service] = fail_service
    try:
        with TestClient(app, raise_server_exceptions=False) as failing_client:
            response = failing_client.get(
                "/devices", headers={"X-Request-ID": "lab-trace-500"}
            )
    finally:
        app.dependency_overrides.pop(get_device_service, None)

    assert response.status_code == 500
    assert response.text == "Internal Server Error"
    assert response.headers["X-Request-ID"] == "lab-trace-500"
    output = "\n".join(record.getMessage() for record in caplog.records)
    assert "credential-value-must-not-be-logged" not in output
    events = json_log_events(caplog)
    failures = [event for event in events if event.get("event") == "request_failed"]
    completions = [
        event for event in events if event.get("event") == "request_completed"
    ]
    assert len(failures) == 1
    assert failures[0]["error_type"] == "RuntimeError"
    assert "in fail_service" in failures[0]["stacktrace"]
    assert len(completions) == 1
    assert completions[0]["status_code"] == 500


def test_redaction_masks_sensitive_fields_and_keeps_safe_fields(caplog):
    caplog.set_level("INFO", logger="app")

    structlog.get_logger("app.redaction_test").info(
        "redaction_check", token="DEMO-DO-NOT-USE", device_id="RTRTEST"
    )

    output = "\n".join(record.getMessage() for record in caplog.records)
    assert "DEMO-DO-NOT-USE" not in output
    event = next(
        parsed
        for record in caplog.records
        if (parsed := json.loads(record.getMessage())).get("event")
        == "redaction_check"
    )
    assert event["token"] == "***"
    assert event["device_id"] == "RTRTEST"