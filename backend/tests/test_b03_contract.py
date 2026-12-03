import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from jsonschema import Draft202012Validator, FormatChecker

from backend.app.main import app


ROOT = Path(__file__).resolve().parents[2]
SPEC = json.loads(
    (ROOT / "B03" / "contracts" / "openapi.json")
    .read_text(encoding="utf-8-sig")
)

client = TestClient(app)


def validate_contract(contract_path, status, response):
    assert response.status_code == status

    operation = SPEC["paths"][contract_path]["get"]
    response_definition = operation["responses"][str(status)]

    schema_reference = (
        response_definition["content"]["application/json"]["schema"]
    )

    validation_schema = {
        "$schema": "https://json-schema.org/draft/2020-12/schema",
        "components": SPEC["components"],
        **schema_reference,
    }

    Draft202012Validator(
        validation_schema,
        format_checker=FormatChecker(),
    ).validate(response.json())


@pytest.mark.parametrize(
    "contract_path,request_path",
    [
        ("/patients", "/api/v1/patients"),
        ("/patients/{id}", "/api/v1/patients/pat_001"),
        (
            "/prescriptions",
            "/api/v1/prescriptions?patient_id=pat_001",
        ),
        (
            "/prescriptions/{id}",
            "/api/v1/prescriptions/rx_001",
        ),
        (
            "/shipments",
            "/api/v1/shipments?patient_id=pat_001",
        ),
        (
            "/shipments/{id}",
            "/api/v1/shipments/shp_001",
        ),
    ],
)
def test_success_response_matches_b03(contract_path, request_path):
    response = client.get(request_path)
    validate_contract(contract_path, 200, response)


@pytest.mark.parametrize(
    "contract_path,request_path,status",
    [
        ("/patients/{id}", "/api/v1/patients/pat_999", 404),
        (
            "/prescriptions/{id}",
            "/api/v1/prescriptions/rx_999",
            404,
        ),
        ("/shipments/{id}", "/api/v1/shipments/shp_999", 404),
        ("/patients", "/api/v1/patients?limit=0", 422),
        ("/prescriptions", "/api/v1/prescriptions", 422),
        ("/shipments", "/api/v1/shipments", 422),
    ],
)
def test_error_response_matches_b03(
    contract_path, request_path, status
):
    response = client.get(request_path)
    validate_contract(contract_path, status, response)
