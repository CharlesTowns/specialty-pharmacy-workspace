"""Required-retrieval errors must match both published B03 schemas.

The same tests run on #8 and the combined #10 checkout. Include the librarian
route only when that dependency is present, without adding #10 to the #8 PR.
"""
import json
from pathlib import Path
from unittest.mock import Mock

import pytest
from fastapi.testclient import TestClient
from jsonschema import Draft202012Validator, FormatChecker
from sqlalchemy.exc import InterfaceError, OperationalError, SQLAlchemyError

import backend.app.main as api
from backend.app.database import DatabaseConfigurationError

ROOT = Path(__file__).resolve().parents[2] / "B03"
DOMAIN = json.loads((ROOT / "contracts/domain.schema.json").read_text())
SPEC = json.loads((ROOT / "contracts/openapi.json").read_text())
SCHEMAS = [
    {**DOMAIN, "$ref": "#/$defs/Error"},
    {"$ref": "#/components/schemas/Error", "components": SPEC["components"]},
]
REQUESTS = [
    ("GET", "/patients", "/patients", None),
    ("GET", "/patients/pat_001", "/patients/{id}", None),
    ("GET", "/prescriptions?patient_id=pat_001", "/prescriptions", None),
    ("GET", "/prescriptions/rx_001", "/prescriptions/{id}", None),
    ("GET", "/shipments?patient_id=pat_001", "/shipments", None),
    ("GET", "/shipments/shp_001", "/shipments/{id}", None),
]
if any(route.path == "/api/v1/librarian/query" for route in api.app.routes):
    REQUESTS.append(("POST", "/librarian/query", "/librarian/query", {
        "patient_id": "pat_001", "question": "What next fill date is recorded?",
    }))


def validate_error(body):
    for schema in SCHEMAS:
        Draft202012Validator(schema, format_checker=FormatChecker()).validate(body)


@pytest.mark.parametrize("method,path,spec_path,body", REQUESTS)
@pytest.mark.parametrize("failure,retryable", [
    (OperationalError("private query", {}, OSError("private connection")), True),
    (InterfaceError("private query", {}, OSError("private interface")), True),
    (SQLAlchemyError("private database error"), False),
    (DatabaseConfigurationError("private configuration"), False),
])
def test_required_retrieval_failure_contract(
    monkeypatch, method, path, spec_path, body, failure, retryable,
):
    def fail_repository():
        raise failure

    monkeypatch.setattr(api, "get_repository", fail_repository)
    generate = Mock(side_effect=AssertionError("Generation must not run"))
    if method == "POST":
        import backend.app.librarian_orchestrator as orchestrator
        monkeypatch.setattr(orchestrator, "generate_draft", generate)

    response = TestClient(api.app, raise_server_exceptions=False).request(
        method, "/api/v1" + path, json=body,
    )
    assert response.status_code == 503
    packet = response.json()
    validate_error(packet)
    assert packet["error"]["code"] == "SERVICE_UNAVAILABLE"
    assert packet["error"]["retryable"] is retryable
    assert "private" not in response.text
    generate.assert_not_called()
    declared = SPEC["paths"][spec_path][method.lower()]["responses"]["503"]
    assert declared["content"]["application/json"]["schema"] == {
        "$ref": "#/components/schemas/Error",
    }


def test_failed_prescription_retrieval_preserves_other_read_endpoints(monkeypatch):
    class PartialRepository:
        def list_records(self, resource, **query):
            if resource == "prescriptions":
                raise OperationalError("private query", {}, OSError("private connection"))
            return api.repository.list_records(resource, **query)

    monkeypatch.setattr(api, "get_repository", lambda: PartialRepository())
    client = TestClient(api.app, raise_server_exceptions=False)
    assert client.get("/api/v1/patients/pat_001").json()["id"] == "pat_001"
    failed = client.get("/api/v1/prescriptions?patient_id=pat_001")
    assert failed.status_code == 503
    validate_error(failed.json())
    shipments = client.get("/api/v1/shipments?patient_id=pat_001")
    assert shipments.status_code == 200
    assert all(item["patient_id"] == "pat_001" for item in shipments.json()["items"])
    if any(route.path == "/api/v1/librarian/query" for route in api.app.routes):
        import backend.app.librarian_orchestrator as orchestrator
        generate = Mock(side_effect=AssertionError("Generation must not run"))
        monkeypatch.setattr(orchestrator, "generate_draft", generate)
        response = client.post("/api/v1/librarian/query", json={
            "patient_id": "pat_001", "question": "What next fill date is recorded?",
        })
        assert response.status_code == 503
        validate_error(response.json())
        assert response.json()["error"]["code"] == "SERVICE_UNAVAILABLE"
        generate.assert_not_called()
