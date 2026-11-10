import os
from getpass import getpass

from sqlalchemy import URL


class DatabaseConfigurationError(RuntimeError):
    """Database configuration is missing or invalid."""


def get_database_url(prompt_for_password=False):
    password = os.environ.get("PHARMACY_DB_PASSWORD")

    if not password and prompt_for_password:
        password = getpass("Enter pharmacy_app database password: ")

    if not password:
        raise DatabaseConfigurationError(
            "PHARMACY_DB_PASSWORD must be configured"
        )

    return URL.create(
        "postgresql+psycopg",
        username=os.environ.get("PHARMACY_DB_USER", "pharmacy_app"),
        password=password,
        host=os.environ.get("PHARMACY_DB_HOST", "127.0.0.1"),
        port=int(os.environ.get("PHARMACY_DB_PORT", "5432")),
        database=os.environ.get(
            "PHARMACY_DB_NAME", "specialty_pharmacy_dev"
        ),
    )
