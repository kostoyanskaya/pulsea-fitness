from http import HTTPStatus

from fastapi.testclient import TestClient

from pulsea.main import create_app

EXPECTED_PLANS = [
    {
        "id": 1, "name": "Разовое", "visits_limit": 1,
        "duration_days": 7, "price": 1000,
    },
    {
        "id": 2, "name": "8 занятий", "visits_limit": 8,
        "duration_days": 30, "price": 6000,
    },
    {
        "id": 3, "name": "Безлимит", "visits_limit": None,
        "duration_days": 30, "price": 9000,
    },
]


def test_list_plans(api: TestClient) -> None:
    response = api.get("/plans")

    assert response.status_code == HTTPStatus.OK
    assert response.json() == EXPECTED_PLANS


def test_plans_are_not_duplicated_on_restart(tmp_path: object) -> None:
    url = f"sqlite:///{tmp_path}/restart.db"
    for _ in range(2):
        with TestClient(create_app(url)) as api:
            assert api.get("/plans").json() == EXPECTED_PLANS
