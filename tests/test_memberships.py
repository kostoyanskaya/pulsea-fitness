from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
from http import HTTPStatus
from typing import Any

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from tests.helpers import (
    EIGHT_VISITS,
    ONE_TIME,
    UNLIMITED,
    buy,
    set_end_date,
    visit,
)


@pytest.mark.parametrize(
    ("plan_id", "visits_left", "days"),
    [(ONE_TIME, 1, 7), (EIGHT_VISITS, 8, 30), (UNLIMITED, None, 30)],
)
def test_sell_membership(
    api: TestClient,
    client: dict[str, Any],
    plan_id: int,
    visits_left: int | None,
    days: int,
) -> None:
    response = buy(api, client["id"], plan_id)

    assert response.status_code == HTTPStatus.CREATED
    body = response.json()
    assert body["plan"]["id"] == plan_id
    assert body["visits_left"] == visits_left
    assert body["start_date"] == date.today().isoformat()
    expected_end = date.today() + timedelta(days=days)
    assert body["end_date"] == expected_end.isoformat()


def test_sell_membership_to_unknown_client(api: TestClient) -> None:
    response = buy(api, 999, ONE_TIME)

    assert response.status_code == HTTPStatus.NOT_FOUND


def test_sell_unknown_plan(
    api: TestClient, client: dict[str, Any]
) -> None:
    response = buy(api, client["id"], 999)

    assert response.status_code == HTTPStatus.NOT_FOUND


@pytest.mark.parametrize("plan_id", [ONE_TIME, EIGHT_VISITS, UNLIMITED])
def test_second_active_membership_returns_conflict(
    api: TestClient, client: dict[str, Any], plan_id: int
) -> None:
    buy(api, client["id"], EIGHT_VISITS)

    response = buy(api, client["id"], plan_id)

    assert response.status_code == HTTPStatus.CONFLICT


def test_can_buy_after_membership_expired(
    app: FastAPI, api: TestClient, client: dict[str, Any]
) -> None:
    buy(api, client["id"], EIGHT_VISITS)
    set_end_date(app, client["id"], date.today() - timedelta(days=1))

    response = buy(api, client["id"], EIGHT_VISITS)

    assert response.status_code == HTTPStatus.CREATED


def test_can_buy_after_visits_exhausted(
    api: TestClient, client: dict[str, Any]
) -> None:
    buy(api, client["id"], ONE_TIME)
    visit(api, client["id"])

    response = buy(api, client["id"], UNLIMITED)

    assert response.status_code == HTTPStatus.CREATED


def test_memberships_of_different_clients_are_independent(
    api: TestClient, client: dict[str, Any]
) -> None:
    other = api.post(
        "/clients", json={"name": "Анна", "phone": "+79990000000"}
    ).json()
    buy(api, client["id"], EIGHT_VISITS)

    response = buy(api, other["id"], EIGHT_VISITS)

    assert response.status_code == HTTPStatus.CREATED


@pytest.mark.parametrize("payload", [{}, {"plan_id": "abc"}])
def test_sell_membership_validation_error(
    api: TestClient, client: dict[str, Any], payload: dict[str, str]
) -> None:
    response = api.post(
        f"/clients/{client['id']}/memberships", json=payload
    )

    assert response.status_code == HTTPStatus.UNPROCESSABLE_ENTITY


def test_concurrent_sales_create_single_membership(
    api: TestClient, client: dict[str, Any]
) -> None:
    with ThreadPoolExecutor(max_workers=16) as pool:
        codes = list(
            pool.map(
                lambda _: buy(api, client["id"], UNLIMITED).status_code,
                range(32),
            )
        )

    assert codes.count(HTTPStatus.CREATED) == 1
    assert codes.count(HTTPStatus.CONFLICT) == 31
