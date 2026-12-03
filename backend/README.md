# Specialty Pharmacy Workspace Backend

Read-only FastAPI backend for CMSC 495 Group 3.
Uses Joshua's approved B03 v0.1.1 contracts and fictional records.

## Requirements

- Python 3.12
- PostgreSQL 18
- Git

All commands below run from the repository root.

## Install dependencies (Windows PowerShell)

    py -3.12 -m venv ..\.venv-specialty-backend
    & "..\.venv-specialty-backend\Scripts\python.exe" -m pip install -r backend\requirements.txt

## Create PostgreSQL database

Connect to PostgreSQL as an administrator and execute:

    CREATE ROLE pharmacy_app LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE;

Set the application password interactively:

    \password pharmacy_app

Create the database:

    CREATE DATABASE specialty_pharmacy_dev OWNER pharmacy_app;

Do not commit database passwords or credentials.

## Apply database migration

    & "..\.venv-specialty-backend\Scripts\python.exe" -m alembic upgrade head

## Validate and seed fictional records

    & "..\.venv-specialty-backend\Scripts\python.exe" -m backend.seed
    & "..\.venv-specialty-backend\Scripts\python.exe" -m backend.seed --apply

Expected records: 5 patients, 4 prescriptions,
2 shipments, and 4 follow-up tasks.

## Start the PostgreSQL-backed API

    $env:PHARMACY_DATA_BACKEND = "postgres"
    & "..\.venv-specialty-backend\Scripts\python.exe" -m backend.run

Enter the database password when prompted.

API: http://127.0.0.1:8000/api/v1
Swagger: http://127.0.0.1:8000/docs

## Run tests

    $env:PHARMACY_DATA_BACKEND = "fixtures"
    & "..\.venv-specialty-backend\Scripts\python.exe" -m pytest -q backend\tests

## Supported endpoints

GET /api/v1/patients
GET /api/v1/patients/{id}
GET /api/v1/prescriptions?patient_id=pat_001
GET /api/v1/prescriptions/{id}
GET /api/v1/shipments?patient_id=pat_001
GET /api/v1/shipments/{id}

## Known limitations

- Only fictional data is permitted.
- Follow-up task API is pending.
- The AI librarian integration is pending.
- Joshua's frontend HTTP adapter and development proxy/CORS
  configuration remain pending.
- PostgreSQL mode must be selected explicitly for database-backed tests.
- No real pharmacy systems or autonomous clinical decisions.

Initial database migration: a8ac5bc9d72a.
