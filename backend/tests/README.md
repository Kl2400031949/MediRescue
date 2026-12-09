# MediRescue Automated Tests

## Overview

Automated backend tests use pytest and FastAPI TestClient.

## Test Coverage

- Authentication: signup, login, validation, duplicate accounts.
- Dashboard: homepage and analytics API responses.
- Operations: role permissions, inventory management, medicine requests, request lifecycle, stock validation, and audit.

## Install Dependencies

From the backend directory:

```bash
python -m pip install pytest httpx
```

## Run Tests

```bash
python -m pytest tests/ -v
```

## Generate JUnit Report

```bash
mkdir -p reports
python -m pytest tests/ -v --junitxml=reports/junit.xml
```

## Latest Results

- Total tests: 27
- Passed: 27
- Failed: 0
- Result: All tests passed.

One Starlette deprecation warning related to the current httpx TestClient integration was observed. It did not cause test failures.

## Database Isolation

Tests use a separate temporary SQLite database through the test configuration.

## Scope

These tests cover selected authentication, dashboard, and operations behaviour. They do not represent complete application or production coverage.
