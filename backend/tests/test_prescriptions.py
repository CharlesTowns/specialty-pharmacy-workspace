from fastapi.testclient import TestClient
from backend.app.main import app

client = TestClient(app)


def test_list_avery_prescriptions():
    response = client.get(
        "/api/v1/prescriptions",
        params={"patient_id": "pat_001"},
    )

    assert response.status_code == 200

    data = response.json()
    assert len(data["items"]) == 1
    assert data["items"][0]["id"] == "rx_001"
    assert data["items"][0]["patient_id"] == "pat_001"
    assert data["next_cursor"] is None


def test_blair_pending_renewal():
    response = client.get(
        "/api/v1/prescriptions",
        params={"patient_id": "pat_002"},
    )

    assert response.status_code == 200

    rx = response.json()["items"][0]

    assert rx["status"] == "pending_renewal"
    assert rx["pending_refill_approval"] is True
    assert rx["review_required"] is False
    assert rx["renewal_follow_up_at"] == "2027-10-29T10:00:00Z"


def test_unknown_patient_prescriptions_empty():
    response = client.get(
        "/api/v1/prescriptions",
        params={"patient_id": "pat_999"},
    )

    assert response.status_code == 200
    assert response.json() == {
        "items": [],
        "next_cursor": None,
    }


def test_get_prescription_by_id():
    response = client.get("/api/v1/prescriptions/rx_003")

    assert response.status_code == 200
    assert response.json()["patient_id"] == "pat_003"
    assert response.json()["refills_remaining"] == 1


def test_unknown_prescription():
    response = client.get("/api/v1/prescriptions/rx_999")

    assert response.status_code == 404


def test_prescriptions_require_patient_id():
    response = client.get("/api/v1/prescriptions")

    assert response.status_code == 422
