import re

from fastapi.testclient import TestClient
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
