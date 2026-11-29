from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
from http import HTTPStatus
from typing import Any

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

NO_MEMBERSHIP = {"detail": "Нет активного абонемента"}


def test_visit_deducts_one_session(
    api: TestClient, client: dict[str, Any]
) -> None:
    buy(api, client["id"], EIGHT_VISITS)

    response = visit(api, client["id"])

    assert response.status_code == HTTPStatus.CREATED
    assert response.json()["visits_left"] == 7
    membership = api.get(f"/clients/{client['id']}").json()[
        "active_membership"
    ]
    assert membership["visits_left"] == 7


def test_visit_after_sessions_exhausted_returns_400(
    api: TestClient, client: dict[str, Any]
) -> None:
    buy(api, client["id"], ONE_TIME)

    first = visit(api, client["id"])
    second = visit(api, client["id"])

    assert first.status_code == HTTPStatus.CREATED
    assert first.json()["visits_left"] == 0
    assert second.status_code == HTTPStatus.BAD_REQUEST
    assert second.json() == NO_MEMBERSHIP


def test_all_sessions_can_be_used(
    api: TestClient, client: dict[str, Any]
) -> None:
    buy(api, client["id"], EIGHT_VISITS)

    for left in range(7, -1, -1):
        response = visit(api, client["id"])
        assert response.status_code == HTTPStatus.CREATED
        assert response.json()["visits_left"] == left

    assert visit(api, client["id"]).status_code == HTTPStatus.BAD_REQUEST


def test_unlimited_membership_does_not_deduct(
    api: TestClient, client: dict[str, Any]
) -> None:
    buy(api, client["id"], UNLIMITED)

    for _ in range(10):
        response = visit(api, client["id"])
        assert response.status_code == HTTPStatus.CREATED
        assert response.json()["visits_left"] is None

    history = api.get(f"/clients/{client['id']}/visits").json()
    assert len(history) == 10


def test_visit_without_membership_returns_400(
    api: TestClient, client: dict[str, Any]
) -> None:
    response = visit(api, client["id"])

    assert response.status_code == HTTPStatus.BAD_REQUEST
    assert response.json() == NO_MEMBERSHIP


def test_visit_with_expired_membership_returns_400(
    app: FastAPI, api: TestClient, client: dict[str, Any]
) -> None:
    buy(api, client["id"], UNLIMITED)
    set_end_date(app, client["id"], date.today() - timedelta(days=1))

    response = visit(api, client["id"])

    assert response.status_code == HTTPStatus.BAD_REQUEST
    assert response.json() == NO_MEMBERSHIP


def test_visit_on_last_day_is_allowed(
    app: FastAPI, api: TestClient, client: dict[str, Any]
) -> None:
    buy(api, client["id"], EIGHT_VISITS)
    set_end_date(app, client["id"], date.today())

    response = visit(api, client["id"])

    assert response.status_code == HTTPStatus.CREATED


def test_failed_visit_is_not_recorded(
    api: TestClient, client: dict[str, Any]
) -> None:
    visit(api, client["id"])

    assert api.get(f"/clients/{client['id']}/visits").json() == []


def test_visit_for_unknown_client_returns_404(api: TestClient) -> None:
    assert visit(api, 999).status_code == HTTPStatus.NOT_FOUND


def test_history_is_empty_for_new_client(
    api: TestClient, client: dict[str, Any]
) -> None:
    response = api.get(f"/clients/{client['id']}/visits")

    assert response.status_code == HTTPStatus.OK
    assert response.json() == []


def test_history_lists_newest_first(
    api: TestClient, client: dict[str, Any]
) -> None:
    buy(api, client["id"], UNLIMITED)
    created = [visit(api, client["id"]).json()["id"] for _ in range(3)]

    history = api.get(f"/clients/{client['id']}/visits").json()

    assert [item["id"] for item in history] == created[::-1]


def test_history_contains_only_own_visits(
    api: TestClient, client: dict[str, Any]
) -> None:
    other = api.post(
        "/clients", json={"name": "Анна", "phone": "+79990000000"}
    ).json()
    buy(api, client["id"], UNLIMITED)
    buy(api, other["id"], UNLIMITED)
    visit(api, client["id"])
    visit(api, other["id"])
    visit(api, other["id"])

    assert len(api.get(f"/clients/{client['id']}/visits").json()) == 1
    assert len(api.get(f"/clients/{other['id']}/visits").json()) == 2


def test_history_for_unknown_client_returns_404(api: TestClient) -> None:
    response = api.get("/clients/999/visits")

    assert response.status_code == HTTPStatus.NOT_FOUND


def test_concurrent_visits_do_not_exceed_limit(
    api: TestClient, client: dict[str, Any]
) -> None:
    buy(api, client["id"], EIGHT_VISITS)

    with ThreadPoolExecutor(max_workers=20) as pool:
        codes = list(
            pool.map(lambda _: visit(api, client["id"]).status_code,
                     range(30))
        )

    assert codes.count(HTTPStatus.CREATED) == 8
    history = api.get(f"/clients/{client['id']}/visits").json()
    assert len(history) == 8
