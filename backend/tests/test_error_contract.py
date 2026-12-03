import re

from fastapi.testclient import TestClient
from sqlalchemy.exc import OperationalError

import backend.app.main as api
from backend.app.main import app

client = TestClient(app)


def check_error(response, status, code):
    assert response.status_code == status

    body = response.json()
    assert set(body) == {"error"}

    error = body["error"]
    assert set(error) == {
        "code", "message", "request_id", "retryable"
    }
    assert error["code"] == code
    assert isinstance(error["message"], str)
    assert error["message"]
    assert re.fullmatch(r"[a-z]+_[0-9]{3}", error["request_id"])
    assert error["retryable"] is False


def test_unknown_patient_error_contract():
    response = client.get("/api/v1/patients/pat_999")
    check_error(response, 404, "NOT_FOUND")


def test_unknown_prescription_error_contract():
    response = client.get("/api/v1/prescriptions/rx_999")
    check_error(response, 404, "NOT_FOUND")


def test_missing_patient_filter_error_contract():
    response = client.get("/api/v1/prescriptions")
    check_error(response, 422, "INVALID_REQUEST")


def test_invalid_pagination_error_contract():
    response = client.get("/api/v1/patients?limit=0")
    check_error(response, 422, "INVALID_REQUEST")


def test_malformed_patient_id_error_contract():
    response = client.get("/api/v1/patients/not-an-id")
    check_error(response, 422, "INVALID_REQUEST")


def test_database_failure_returns_safe_error_envelope(monkeypatch):
    class FailingRepository:
        def list_records(self, resource):
            raise OperationalError(
                "SELECT * FROM patients",
                {},
                OSError("internal database connection details"),
            )

    monkeypatch.setattr(
        api,
        "get_repository",
        lambda: FailingRepository(),
    )

    failure_client = TestClient(
        app,
        raise_server_exceptions=False,
    )

    response = failure_client.get("/api/v1/patients")

    assert response.status_code == 503

    body = response.json()
    assert set(body) == {"error"}

    error = body["error"]
    assert set(error) == {
        "code",
        "message",
        "request_id",
        "retryable",
    }

    assert error["code"] == "SERVICE_UNAVAILABLE"
    assert error["retryable"] is True
    assert re.fullmatch(
        r"[a-z]+_[0-9]{3}",
        error["request_id"],
    )

    assert error["message"]
    assert "internal database connection details" not in str(body)
    assert "SELECT * FROM patients" not in str(body)


def test_missing_database_configuration_returns_safe_error(monkeypatch):
    monkeypatch.setenv("PHARMACY_DATA_BACKEND", "postgres")
    monkeypatch.delenv("PHARMACY_DB_PASSWORD", raising=False)

    api._postgres_repository.cache_clear()

    failure_client = TestClient(
        app,
        raise_server_exceptions=False,
    )

    try:
        response = failure_client.get("/api/v1/patients")

        assert response.status_code == 503

        body = response.json()
        assert set(body) == {"error"}

        error = body["error"]
        assert set(error) == {
            "code", "message", "request_id", "retryable"
        }
        assert error["code"] == "SERVICE_UNAVAILABLE"
        assert error["retryable"] is False
        assert error["message"]
        assert re.fullmatch(
            r"[a-z]+_[0-9]{3}",
            error["request_id"],
        )

        assert "PHARMACY_DB_PASSWORD" not in str(body)

    finally:
        api._postgres_repository.cache_clear()
