"""
root conftest.py
================
Root pytest configuration for AMR Sentinel.
Configures custom marks and selection options for PostgreSQL integration tests.
"""

import pytest

def pytest_addoption(parser):
    parser.addoption(
        "--postgres",
        action="store_true",
        default=False,
        help="Run live PostgreSQL integration tests against test database (Milestone 9.5)",
    )

def pytest_configure(config):
    config.addinivalue_line(
        "markers",
        "postgres: integration tests requiring a live PostgreSQL test database (Milestone 9.5)",
    )

def pytest_collection_modifyitems(config, items):
    # Check if user explicitly requested postgres tests via --postgres or -m postgres
    requested_postgres = config.getoption("--postgres") or (
        bool(config.option.markexpr) and "postgres" in config.option.markexpr
    )
    if not requested_postgres:
        skip_pg = pytest.mark.skip(
            reason="PostgreSQL integration tests require --postgres option or -m postgres"
        )
        for item in items:
            if "postgres" in item.keywords:
                item.add_marker(skip_pg)
