from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from pulsea.main import create_app

CLIENT = {"name": "Иван Петров", "phone": "+79991234567"}


@pytest.fixture
def app(tmp_path: Path) -> FastAPI:
    return create_app(f"sqlite:///{tmp_path / 'test.db'}")


@pytest.fixture
def api(app: FastAPI) -> Iterator[TestClient]:
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def client(api: TestClient) -> dict[str, Any]:
    result: dict[str, Any] = api.post("/clients", json=CLIENT).json()
    return result
