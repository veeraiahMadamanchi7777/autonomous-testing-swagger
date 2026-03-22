"""Shared pytest fixtures."""
from __future__ import annotations
from pathlib import Path
import pytest


FIXTURES_DIR = Path(__file__).parent / "fixtures"


@pytest.fixture
def petstore_v2_path() -> Path:
    return FIXTURES_DIR / "petstore_v2.json"


@pytest.fixture
def fakerestapi_path() -> Path:
    return FIXTURES_DIR / "fakerestapi.json"
