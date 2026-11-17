"""Verify allowed claims flow from retrieval to GroqCloud."""

import json
from pathlib import Path

import httpx

from backend.app.fixture_repository import FixtureRepository
from backend.app.groq_adapter import generate_draft
from backend.app.librarian_orchestrator import build_librarian_response


ROOT = Path(__file__).resolve().parents[2]
REPOSITORY = FixtureRepository(ROOT / "B03" / "fixtures")
STATEMENT = "Next fill date is 2027-11-02."


def make_draft(source_id):
    return {
        "status": "answered",
        "answer": STATEMENT,
        "claims": [
            {
                "text": STATEMENT,
                "source_ids": [source_id],
            }
        ],
        "missing_information": [],
    }


def test_orchestrator_supplies_exact_permitted_claim():
    def model(question, sources):
        assert len(sources) == 1
        assert sources[0]["record_id"] == "rx_001"
        assert sources[0]["allowed_claims"] == [STATEMENT]

        return make_draft(sources[0]["id"])

    result = build_librarian_response(
        REPOSITORY,
        "pat_001",
        "What next fill date is recorded?",
        generator=model,
    )

    assert result["status"] == "answered"
    assert result["answer"] == STATEMENT
    assert "allowed_claims" not in result["sources"][0]


def test_groq_request_receives_exact_permitted_claim():
    received = []

    def handler(request):
        payload = json.loads(request.content)
        supplied = json.loads(
            payload["messages"][1]["content"]
        )

        assert "allowed_claims" in payload["messages"][0]["content"]
        assert supplied["sources"][0]["allowed_claims"] == [
            STATEMENT
        ]

        received.append(payload)

        return httpx.Response(
            200,
            json={
                "choices": [{
                    "message": {
                        "content": json.dumps(
                            make_draft("rec_001")
                        )
                    }
                }]
            },
        )

    draft = generate_draft(
        "What next fill date is recorded?",
        [{
            "id": "rec_001",
            "excerpt": "next_fill_date: 2027-11-02",
            "allowed_claims": [STATEMENT],
        }],
        api_key="synthetic-test-key",
        transport=httpx.MockTransport(handler),
    )

    assert len(received) == 1
    assert draft["answer"] == STATEMENT
