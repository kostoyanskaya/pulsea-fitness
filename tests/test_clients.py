from datetime import date, timedelta
from http import HTTPStatus
from typing import Any

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from tests.conftest import CLIENT
from tests.helpers import EIGHT_VISITS, buy, set_end_date


def test_create_client(api: TestClient) -> None:
    response = api.post("/clients", json=CLIENT)

    assert response.status_code == HTTPStatus.CREATED
    assert response.json() == {"id": 1, **CLIENT}


def test_create_client_strips_name(api: TestClient) -> None:
    response = api.post(
        "/clients", json={"name": "  Анна  ", "phone": "+79990000000"}
    )

    assert response.json()["name"] == "Анна"


def test_duplicate_phone_returns_conflict(
    api: TestClient, client: dict[str, Any]
) -> None:
    response = api.post(
        "/clients", json={"name": "Другой", "phone": client["phone"]}
    )

    assert response.status_code == HTTPStatus.CONFLICT


@pytest.mark.parametrize(
    "payload",
    [
        {},
        {"phone": "+79991234567"},
        {"name": "Иван"},
        {"name": "", "phone": "+79991234567"},
        {"name": "   ", "phone": "+79991234567"},
        {"name": "Иван", "phone": "abc"},
        {"name": "Иван", "phone": "123"},
        {"name": "Иван", "phone": "+7 (999) 123-45-67"},
        {"name": "Иван", "phone": "٠٠٠٠٠٠٠٠٠٠٠"},
    ],
)
def test_create_client_validation_error(
    api: TestClient, payload: dict[str, str]
) -> None:
    response = api.post("/clients", json=payload)

    assert response.status_code == HTTPStatus.UNPROCESSABLE_ENTITY


def test_get_client_without_membership(
    api: TestClient, client: dict[str, Any]
) -> None:
    response = api.get(f"/clients/{client['id']}")

    assert response.status_code == HTTPStatus.OK
    assert response.json() == {**client, "active_membership": None}


def test_get_client_with_active_membership(
    api: TestClient, client: dict[str, Any]
) -> None:
    buy(api, client["id"], EIGHT_VISITS)

    membership = api.get(f"/clients/{client['id']}").json()[
        "active_membership"
    ]

    assert membership["plan"]["name"] == "8 занятий"
    assert membership["visits_left"] == 8


def test_get_client_hides_expired_membership(
    app: FastAPI, api: TestClient, client: dict[str, Any]
) -> None:
    buy(api, client["id"], EIGHT_VISITS)
    set_end_date(app, client["id"], date.today() - timedelta(days=1))

    response = api.get(f"/clients/{client['id']}")

    assert response.json()["active_membership"] is None


def test_get_unknown_client_returns_404(api: TestClient) -> None:
    response = api.get("/clients/999")

    assert response.status_code == HTTPStatus.NOT_FOUND


def test_find_client_by_phone(
    api: TestClient, client: dict[str, Any]
) -> None:
    api.post("/clients", json={"name": "Анна", "phone": "+79990000000"})

    response = api.get("/clients", params={"phone": client["phone"]})

    assert response.status_code == HTTPStatus.OK
    assert response.json() == [client]


def test_find_client_by_unknown_phone_returns_empty_list(
    api: TestClient, client: dict[str, Any]
) -> None:
    response = api.get("/clients", params={"phone": "+70000000000"})

    assert response.json() == []


def test_find_client_with_invalid_phone_returns_422(
    api: TestClient,
) -> None:
    response = api.get("/clients", params={"phone": "abc"})

    assert response.status_code == HTTPStatus.UNPROCESSABLE_ENTITY


def test_list_all_clients_without_filter(
    api: TestClient, client: dict[str, Any]
) -> None:
    api.post("/clients", json={"name": "Анна", "phone": "+79990000000"})

    assert len(api.get("/clients").json()) == 2


def test_phone_without_plus_is_normalized(api: TestClient) -> None:
    response = api.post(
        "/clients", json={"name": "Анна", "phone": "79990000000"}
    )

    assert response.status_code == HTTPStatus.CREATED
    assert response.json()["phone"] == "+79990000000"


def test_duplicate_phone_with_different_format_returns_conflict(
    api: TestClient, client: dict[str, Any]
) -> None:
    response = api.post(
        "/clients",
        json={"name": "Другой", "phone": client["phone"].removeprefix("+")},
    )

    assert response.status_code == HTTPStatus.CONFLICT


def test_find_client_by_phone_without_plus(
    api: TestClient, client: dict[str, Any]
) -> None:
    phone = client["phone"].removeprefix("+")

    response = api.get("/clients", params={"phone": phone})

    assert response.json() == [client]
