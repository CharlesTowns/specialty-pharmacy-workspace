import pytest

from backend.app.fixture_repository import FixtureRepository
from backend.app.main import get_repository, _postgres_repository


def test_fixture_mode(monkeypatch):
    monkeypatch.setenv("PHARMACY_DATA_BACKEND", "fixtures")

    assert isinstance(get_repository(), FixtureRepository)


def test_postgres_requires_credentials(monkeypatch):
    monkeypatch.setenv("PHARMACY_DATA_BACKEND", "postgres")
    monkeypatch.delenv("PHARMACY_DB_PASSWORD", raising=False)

    _postgres_repository.cache_clear()

    with pytest.raises(RuntimeError, match="PHARMACY_DB_PASSWORD"):
        get_repository()


def test_unknown_repository_mode_rejected(monkeypatch):
    monkeypatch.setenv("PHARMACY_DATA_BACKEND", "unknown")

    with pytest.raises(RuntimeError, match="PHARMACY_DATA_BACKEND"):
        get_repository()
