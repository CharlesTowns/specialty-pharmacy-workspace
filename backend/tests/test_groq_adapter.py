"""Mocked tests for the hosted AI Librarian adapter."""

import copy
import json

import httpx
import pytest

from backend.app.groq_adapter import (
    InvalidModelOutput,
    ProviderConfigurationError,
    ProviderUnavailable,
    generate_draft,
)


SOURCES = [
    {
        "id": "src_001",
        "excerpt": (
            "Status active; next fill date 2027-11-02; "
            "refills remaining 2."
        ),
    }
]

VALID_DRAFT = {
    "status": "answered",
    "answer": "The recorded next fill date is November 2, 2027.",
    "claims": [
        {
            "text": "Next fill date is 2027-11-02.",
            "source_ids": ["src_001"],
        }
    ],
    "missing_information": [],
}


def success_transport(draft):
    def handler(request):
        return httpx.Response(
            200,
            json={
                "choices": [
                    {
                        "message": {
                            "content": json.dumps(draft),
                        }
                    }
                ]
            },
        )

    return httpx.MockTransport(handler)


def test_valid_grounded_draft():
    requests = []

    def handler(request):
        requests.append(request)
        return httpx.Response(
            200,
            json={
                "choices": [
                    {
                        "message": {
                            "content": json.dumps(VALID_DRAFT),
                        }
                    }
                ]
            },
        )

    result = generate_draft(
        "What next fill date is recorded?",
        SOURCES,
        api_key="synthetic-test-key",
        transport=httpx.MockTransport(handler),
    )

    assert result == VALID_DRAFT
    assert len(requests) == 1

    request = requests[0]
    payload = json.loads(request.content)

    assert request.headers["Authorization"] == (
        "Bearer synthetic-test-key"
    )
    assert payload["model"] == "openai/gpt-oss-20b"
    assert payload["response_format"]["json_schema"]["strict"] is True

    supplied = json.loads(payload["messages"][1]["content"])
    assert supplied["sources"] == SOURCES


def test_fabricated_citation_is_rejected():
    draft = copy.deepcopy(VALID_DRAFT)
    draft["claims"][0]["source_ids"] = ["src_999"]

    with pytest.raises(InvalidModelOutput):
        generate_draft(
            "What next fill date is recorded?",
            SOURCES,
            api_key="synthetic-test-key",
            transport=success_transport(draft),
        )


def test_duplicate_citations_are_rejected():
    draft = copy.deepcopy(VALID_DRAFT)
    draft["claims"][0]["source_ids"] = [
        "src_001",
        "src_001",
    ]

    with pytest.raises(InvalidModelOutput):
        generate_draft(
            "What next fill date is recorded?",
            SOURCES,
            api_key="synthetic-test-key",
            transport=success_transport(draft),
        )


def test_answer_without_claims_is_rejected():
    draft = copy.deepcopy(VALID_DRAFT)
    draft["claims"] = []

    with pytest.raises(InvalidModelOutput):
        generate_draft(
            "What next fill date is recorded?",
            SOURCES,
            api_key="synthetic-test-key",
            transport=success_transport(draft),
        )


def test_malformed_provider_json_is_rejected():
    def handler(request):
        return httpx.Response(
            200,
            json={
                "choices": [
                    {"message": {"content": "{invalid-json"}}
                ]
            },
        )

    with pytest.raises(InvalidModelOutput):
        generate_draft(
            "What next fill date is recorded?",
            SOURCES,
            api_key="synthetic-test-key",
            transport=httpx.MockTransport(handler),
        )


def test_missing_api_key_fails_before_request(monkeypatch):
    monkeypatch.delenv("GROQ_API_KEY", raising=False)

    with pytest.raises(ProviderConfigurationError):
        generate_draft(
            "What next fill date is recorded?",
            SOURCES,
        )


def test_provider_timeout_is_retryable():
    def handler(request):
        raise httpx.ReadTimeout(
            "Synthetic timeout",
            request=request,
        )

    with pytest.raises(ProviderUnavailable) as error:
        generate_draft(
            "What next fill date is recorded?",
            SOURCES,
            api_key="synthetic-test-key",
            transport=httpx.MockTransport(handler),
        )

    assert error.value.retryable is True


@pytest.mark.parametrize(
    "status,retryable",
    [
        (429, True),
        (401, False),
    ],
)
def test_provider_http_failure(status, retryable):
    def handler(request):
        return httpx.Response(
            status,
            json={"error": "Synthetic provider failure"},
        )

    with pytest.raises(ProviderUnavailable) as error:
        generate_draft(
            "What next fill date is recorded?",
            SOURCES,
            api_key="synthetic-test-key",
            transport=httpx.MockTransport(handler),
        )

    assert error.value.retryable is retryable
