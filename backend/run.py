import os
from getpass import getpass

import uvicorn
from sqlalchemy import create_engine, text

from backend.app.database import get_database_url


def main():
    mode = os.environ.get("PHARMACY_DATA_BACKEND", "postgres")

    if mode not in ("postgres", "fixtures"):
        raise SystemExit("Invalid PHARMACY_DATA_BACKEND setting")

    os.environ["PHARMACY_DATA_BACKEND"] = mode

    if mode == "postgres":
        if not os.environ.get("PHARMACY_DB_PASSWORD"):
            os.environ["PHARMACY_DB_PASSWORD"] = getpass(
                "Enter pharmacy_app database password: "
            )

        engine = create_engine(
            get_database_url(),
            pool_pre_ping=True,
            connect_args={"connect_timeout": 5},
        )

        try:
            with engine.connect() as connection:
                count = connection.execute(
                    text("SELECT COUNT(*) FROM patients")
                ).scalar_one()

            print(f"PASS: PostgreSQL connected ({count} patients)")
        finally:
            engine.dispose()

    print(f"Starting backend with {mode} storage")

    uvicorn.run(
        "backend.app.main:app",
        host="127.0.0.1",
        port=8000,
    )


if __name__ == "__main__":
    main()
