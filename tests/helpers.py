from datetime import date

from fastapi import FastAPI
from fastapi.testclient import TestClient
from httpx2 import Response
from sqlalchemy import update
from sqlalchemy.orm import Session

from pulsea.models import Membership

ONE_TIME, EIGHT_VISITS, UNLIMITED = 1, 2, 3


def buy(api: TestClient, client_id: int, plan_id: int) -> Response:
    response: Response = api.post(
        f"/clients/{client_id}/memberships", json={"plan_id": plan_id}
    )
    return response


def visit(api: TestClient, client_id: int) -> Response:
    response: Response = api.post(f"/clients/{client_id}/visits")
    return response


def set_end_date(app: FastAPI, client_id: int, end_date: date) -> None:
    with Session(app.state.engine) as session:
        session.execute(
            update(Membership)
            .where(Membership.client_id == client_id)
            .values(end_date=end_date)
        )
        session.commit()
