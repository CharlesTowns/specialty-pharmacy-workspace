from fastapi.testclient import TestClient
from backend.app.main import app

client = TestClient(app)


def test_get_avery():
    response = client.get("/api/v1/patients/pat_001")

    assert response.status_code == 200
    assert response.json()["id"] == "pat_001"
    assert response.json()["display_name"] == "Avery Demo"
    assert response.json()["is_fictional"] is True


def test_unknown_patient():
    response = client.get("/api/v1/patients/pat_999")
    assert response.status_code == 404


def test_list_all_patients():
    response = client.get("/api/v1/patients")
    assert response.status_code == 200
    assert len(response.json()["items"]) == 5
    assert response.json()["next_cursor"] is None


def test_patient_search_case_insensitive():
    response = client.get("/api/v1/patients", params={"q": "aVeRy"})
    assert response.status_code == 200
    assert [p["id"] for p in response.json()["items"]] == ["pat_001"]


def test_patient_pagination():
    first = client.get("/api/v1/patients", params={"limit": 2})
    assert first.status_code == 200
    assert len(first.json()["items"]) == 2
    assert first.json()["next_cursor"] is not None

    second = client.get(
        "/api/v1/patients",
        params={"limit": 2, "cursor": first.json()["next_cursor"]},
    )
    assert second.status_code == 200
    assert [p["id"] for p in second.json()["items"]] == [
        "pat_003", "pat_004"
    ]


def test_cursor_rejects_changed_filter():
    first = client.get("/api/v1/patients", params={"limit": 2})
    response = client.get(
        "/api/v1/patients",
        params={
            "limit": 2,
            "cursor": first.json()["next_cursor"],
            "q": "Emery",
        },
    )
    assert response.status_code == 422
