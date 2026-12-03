from backend.app.database import get_database_url
from backend.app.postgres_repository import PostgresRepository
from backend.seed import RESOURCES, convert_record, validate_fixtures


def main():
    fixtures = validate_fixtures()

    repository = PostgresRepository(
        get_database_url(prompt_for_password=True)
    )

    try:
        total = 0

        for filename, schema_name, model in RESOURCES:
            resource = model.__tablename__

            expected = {
                record["id"]: convert_record(record, model)
                for record in fixtures[filename]
            }

            actual = {
                record["id"]: convert_record(record, model)
                for record in repository.list_records(resource)
            }

            if actual != expected:
                raise RuntimeError(
                    f"PostgreSQL records differ from B03: {resource}"
                )

            total += len(actual)
            print(f"PASS: {resource}: {len(actual)} records match B03")

            if resource != "patients":
                scoped = repository.list_records(
                    resource,
                    patient_id="pat_001",
                )

                if any(
                    record["patient_id"] != "pat_001"
                    for record in scoped
                ):
                    raise RuntimeError(
                        f"Patient filtering failed: {resource}"
                    )

        assert total == 15
        print("PASS: All 15 PostgreSQL records match approved fixtures")
        print("PASS: Patient-scoped queries validated")
        print("CHECK ONLY: No database changes made")

    finally:
        repository.close()


if __name__ == "__main__":
    main()
