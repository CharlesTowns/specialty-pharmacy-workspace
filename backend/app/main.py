import json
from pathlib import Path

import os
from functools import lru_cache

from backend.app.database import DatabaseConfigurationError, get_database_url
from backend.app.postgres_repository import PostgresRepository
from backend.app.fixture_repository import FixtureRepository
from fastapi import FastAPI, HTTPException, Path as ApiPath
from sqlalchemy.exc import InterfaceError, OperationalError, SQLAlchemyError

app = FastAPI(title="Specialty Pharmacy Workspace API")

FIXTURES = Path(__file__).resolve().parents[2] / "B03" / "fixtures"
repository = FixtureRepository(FIXTURES)


@lru_cache(maxsize=1)
def _postgres_repository():
    return PostgresRepository(
        get_database_url(prompt_for_password=False)
    )


def get_repository():
    mode = os.environ.get("PHARMACY_DATA_BACKEND", "fixtures")

    if mode == "fixtures":
        return repository

    if mode == "postgres":
        return _postgres_repository()

    raise RuntimeError(
        "PHARMACY_DATA_BACKEND must be fixtures or postgres"
    )



@app.get("/api/v1/patients/{patient_id}")
def get_patient(
    patient_id: str = ApiPath(pattern=r"^[a-z]+_[0-9]{3}$"),
):
    patients = get_repository().list_records("patients")

    for patient in patients:
        if patient["id"] == patient_id:
            return patient

    raise HTTPException(status_code=404, detail="Patient not found")

import base64
import binascii
from fastapi import Query


def encode_cursor(last_id: str, search: str, limit: int) -> str:
    state = {"last_id": last_id, "q": search, "limit": limit}
    data = json.dumps(state).encode("utf-8")
    return base64.urlsafe_b64encode(data).decode("ascii").rstrip("=")


def decode_cursor(cursor: str, search: str, limit: int, ids: list[str]) -> int:
    try:
        padding = "=" * (-len(cursor) % 4)
        raw = base64.urlsafe_b64decode(cursor + padding)
        state = json.loads(raw.decode("utf-8"))
    except (ValueError, UnicodeDecodeError, binascii.Error):
        raise HTTPException(status_code=422, detail="Invalid cursor")

    if (
        not isinstance(state, dict)
        or state.get("q") != search
        or state.get("limit") != limit
        or state.get("last_id") not in ids
    ):
        raise HTTPException(status_code=422, detail="Invalid or mismatched cursor")

    return ids.index(state["last_id"]) + 1


@app.get("/api/v1/patients")
def list_patients(
    q: str | None = Query(default=None, max_length=100),
    limit: int = Query(default=25, ge=1, le=100),
    cursor: str | None = Query(default=None, min_length=1),
):
    patients = get_repository().list_records("patients")

    search = (q or "").strip().casefold()
    matching = sorted(
        (
            patient for patient in patients
            if search in patient["display_name"].casefold()
        ),
        key=lambda patient: patient["id"],
    )

    ids = [patient["id"] for patient in matching]
    start = decode_cursor(cursor, search, limit, ids) if cursor else 0
    page = matching[start:start + limit]

    next_cursor = None
    if page and start + limit < len(matching):
        next_cursor = encode_cursor(page[-1]["id"], search, limit)

    return {"items": page, "next_cursor": next_cursor}




@app.get("/api/v1/prescriptions")
def list_prescriptions(
    patient_id: str = Query(
        ...,
        pattern=r"^[a-z]+_[0-9]{3}$",
    ),
    limit: int = Query(default=25, ge=1, le=100),
    cursor: str | None = Query(default=None, min_length=1),
):
    prescriptions = get_repository().list_records("prescriptions")

    matching = sorted(
        (
            rx for rx in prescriptions
            if rx["patient_id"] == patient_id
        ),
        key=lambda rx: rx["id"],
    )

    ids = [rx["id"] for rx in matching]
    start = decode_cursor(cursor, patient_id, limit, ids) if cursor else 0
    page = matching[start:start + limit]

    next_cursor = None
    if page and start + limit < len(matching):
        next_cursor = encode_cursor(page[-1]["id"], patient_id, limit)

    return {"items": page, "next_cursor": next_cursor}


@app.get("/api/v1/prescriptions/{prescription_id}")
def get_prescription(
    prescription_id: str = ApiPath(
        pattern=r"^[a-z]+_[0-9]{3}$",
    ),
):
    prescriptions = get_repository().list_records("prescriptions")

    for prescription in prescriptions:
        if prescription["id"] == prescription_id:
            return prescription

    raise HTTPException(
        status_code=404,
        detail="Prescription not found",
    )


@app.get("/api/v1/shipments")
def list_shipments(
    patient_id: str = Query(
        ...,
        pattern=r"^[a-z]+_[0-9]{3}$",
    ),
    limit: int = Query(default=25, ge=1, le=100),
    cursor: str | None = Query(default=None, min_length=1),
):
    shipments = get_repository().list_records("shipments")

    matching = sorted(
        (
            shipment for shipment in shipments
            if shipment["patient_id"] == patient_id
        ),
        key=lambda shipment: shipment["id"],
    )

    ids = [shipment["id"] for shipment in matching]
    start = decode_cursor(cursor, patient_id, limit, ids) if cursor else 0
    page = matching[start:start + limit]

    next_cursor = None
    if page and start + limit < len(matching):
        next_cursor = encode_cursor(page[-1]["id"], patient_id, limit)

    return {"items": page, "next_cursor": next_cursor}


@app.get("/api/v1/shipments/{shipment_id}")
def get_shipment(
    shipment_id: str = ApiPath(
        pattern=r"^[a-z]+_[0-9]{3}$",
    ),
):
    shipments = get_repository().list_records("shipments")

    for shipment in shipments:
        if shipment["id"] == shipment_id:
            return shipment

    raise HTTPException(
        status_code=404,
        detail="Shipment not found",
    )


# Shared B03 error response handling.
from itertools import count
from threading import Lock

from fastapi import Request
from fastapi.exceptions import RequestValidationError
from fastapi.exception_handlers import http_exception_handler
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException


_error_sequence = count(1)
_error_lock = Lock()


def build_error(code: str, message: str, retryable: bool = False) -> dict:
    with _error_lock:
        number = next(_error_sequence)

    # Temporary B03 demo identifier format: req_001 through req_999.
    request_id = f"req_{((number - 1) % 999) + 1:03d}"

    return {
        "error": {
            "code": code,
            "message": message,
            "request_id": request_id,
            "retryable": retryable,
        }
    }


@app.exception_handler(StarletteHTTPException)
async def handle_http_exception(
    request: Request,
    exc: StarletteHTTPException,
):
    codes = {
        404: "NOT_FOUND",
        422: "INVALID_REQUEST",
    }

    code = codes.get(exc.status_code)

    if code is None:
        return await http_exception_handler(request, exc)

    message = (
        exc.detail
        if isinstance(exc.detail, str)
        else "Request failed"
    )

    return JSONResponse(
        status_code=exc.status_code,
        content=build_error(code, message),
    )


@app.exception_handler(RequestValidationError)
async def handle_validation_exception(
    request: Request,
    exc: RequestValidationError,
):
    return JSONResponse(
        status_code=422,
        content=build_error(
            "INVALID_REQUEST",
            "Invalid request parameters",
        ),
    )


@app.exception_handler(SQLAlchemyError)
async def handle_database_exception(
    request: Request,
    exc: SQLAlchemyError,
):
    """Return a safe envelope without exposing database details."""
    retryable = isinstance(
        exc,
        (OperationalError, InterfaceError),
    )

    return JSONResponse(
        status_code=503,
        content=build_error(
            "SERVICE_UNAVAILABLE",
            "Required information is temporarily unavailable.",
            retryable=retryable,
        ),
    )


@app.exception_handler(DatabaseConfigurationError)
async def handle_database_configuration_exception(
    request: Request,
    exc: DatabaseConfigurationError,
):
    """Return a safe error without exposing configuration details."""
    return JSONResponse(
        status_code=503,
        content=build_error(
            "SERVICE_UNAVAILABLE",
            "Required information is temporarily unavailable.",
            retryable=False,
        ),
    )



# Staff-facing AI Librarian: B03 v0.1.1.
from pydantic import BaseModel, ConfigDict, Field, field_validator
from jsonschema import FormatChecker, validate as validate_jsonschema
from jsonschema.exceptions import ValidationError as SchemaValidationError

from backend.app.groq_adapter import (
    InvalidModelOutput,
    ProviderConfigurationError,
    ProviderUnavailable,
)
from backend.app.librarian_orchestrator import build_librarian_response
from backend.app.librarian_service import (
    RetrievalIntegrityError,
    UnknownPatient,
    UnsupportedClaim,
)


_librarian_spec = json.loads(
    (FIXTURES.parent / "contracts" / "openapi.json")
    .read_text(encoding="utf-8-sig")
)

_librarian_response_schema = {
    "$ref": "#/components/schemas/LibrarianResponse",
    "components": _librarian_spec["components"],
}


class LibrarianQueryBody(BaseModel):
    model_config = ConfigDict(extra="forbid")

    patient_id: str = Field(
        pattern=r"^[a-z]+_[0-9]{3}$"
    )
    question: str = Field(min_length=1, max_length=2000)

    @field_validator("question")
    @classmethod
    def question_must_not_be_blank(cls, value):
        if not value.strip():
            raise ValueError("Question must not be blank")
        return value


@app.post("/api/v1/librarian/query")
def query_librarian(body: LibrarianQueryBody):
    try:
        result = build_librarian_response(
            get_repository(),
            body.patient_id,
            body.question,
        )

        validate_jsonschema(
            instance=result,
            schema=_librarian_response_schema,
            format_checker=FormatChecker(),
        )

        return result

    except UnknownPatient:
        raise HTTPException(
            status_code=404,
            detail="Patient not found",
        )

    except RetrievalIntegrityError:
        return JSONResponse(
            status_code=503,
            content=build_error(
                "SERVICE_UNAVAILABLE",
                "Required information is temporarily unavailable.",
                retryable=False,
            ),
        )

    except (ProviderConfigurationError, ProviderUnavailable) as exc:
        retryable = (
            isinstance(exc, ProviderUnavailable)
            and exc.retryable
        )

        return JSONResponse(
            status_code=503,
            content=build_error(
                "PROVIDER_UNAVAILABLE",
                "The AI provider is temporarily unavailable.",
                retryable=retryable,
            ),
        )

    except (
        UnsupportedClaim,
        InvalidModelOutput,
        SchemaValidationError,
    ):
        return JSONResponse(
            status_code=502,
            content=build_error(
                "INVALID_AI_OUTPUT",
                "The AI response could not be verified.",
                retryable=False,
            ),
        )
