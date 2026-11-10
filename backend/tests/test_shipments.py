from fastapi.testclient import TestClient
from backend.app.main import app

client = TestClient(app)


def test_avery_shipment():
    response = client.get(
        "/api/v1/shipments",
        params={"patient_id": "pat_001"},
    )

    assert response.status_code == 200
    data = response.json()

    assert len(data["items"]) == 1
    shipment = data["items"][0]
    assert shipment["id"] == "shp_001"
    assert shipment["prescription_id"] == "rx_001"
    assert shipment["status"] == "preparing"
    assert data["next_cursor"] is None


def test_casey_delayed_shipment():
    response = client.get(
        "/api/v1/shipments",
        params={"patient_id": "pat_003"},
    )

    assert response.status_code == 200
    shipment = response.json()["items"][0]

    assert shipment["id"] == "shp_003"
    assert shipment["prescription_id"] == "rx_003"
    assert shipment["status"] == "delayed"
    assert "unconfirmed" in shipment["exception_note"]


def test_emery_has_no_shipments():
    response = client.get(
        "/api/v1/shipments",
        params={"patient_id": "pat_005"},
    )

    assert response.status_code == 200
    assert response.json() == {
        "items": [],
        "next_cursor": None,
    }


def test_get_shipment_by_id():
    response = client.get("/api/v1/shipments/shp_001")

    assert response.status_code == 200
    assert response.json()["patient_id"] == "pat_001"


def test_unknown_shipment():
    response = client.get("/api/v1/shipments/shp_999")
    assert response.status_code == 404


def test_shipments_require_patient_id():
    response = client.get("/api/v1/shipments")
    assert response.status_code == 422


def test_shipment_prescription_relationships():
    for patient_id in ("pat_001", "pat_003"):
        response = client.get(
            "/api/v1/shipments",
            params={"patient_id": patient_id},
        )
        assert response.status_code == 200

        for shipment in response.json()["items"]:
            prescription = client.get(
                f"/api/v1/prescriptions/{shipment['prescription_id']}"
            )

            assert prescription.status_code == 200
            assert prescription.json()["patient_id"] == patient_id
