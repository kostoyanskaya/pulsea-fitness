from collections.abc import Sequence
from datetime import date, timedelta
from typing import Any, cast

from sqlalchemy import CursorResult, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from pulsea.exceptions import BadRequestError, ConflictError, NotFoundError
from pulsea.models import Client, Membership, Plan, Visit


def list_plans(session: Session) -> Sequence[Plan]:
    return session.scalars(select(Plan).order_by(Plan.id)).all()


def get_client(session: Session, client_id: int) -> Client:
    client = session.get(Client, client_id)
    if client is None:
        raise NotFoundError("Клиент не найден")
    return client


def list_clients(session: Session, phone: str | None) -> Sequence[Client]:
    query = select(Client).order_by(Client.id)
    if phone is not None:
        query = query.where(Client.phone == phone)
    return session.scalars(query).all()


def create_client(session: Session, name: str, phone: str) -> Client:
    client = Client(name=name, phone=phone)
    session.add(client)
    try:
        session.commit()
    except IntegrityError:
        session.rollback()
        raise ConflictError(
            "Клиент с таким телефоном уже существует"
        ) from None
    return client


def _lock_client(session: Session, client_id: int) -> None:
    locked = session.execute(
        update(Client).where(Client.id == client_id).values(id=Client.id)
    )
    if cast("CursorResult[Any]", locked).rowcount == 0:
        raise NotFoundError("Клиент не найден")


def sell_membership(
    session: Session, client_id: int, plan_id: int
) -> Membership:
    _lock_client(session, client_id)
    client = get_client(session, client_id)
    plan = session.get(Plan, plan_id)
    if plan is None:
        raise NotFoundError("Тариф не найден")
    if client.active_membership is not None:
        raise ConflictError("У клиента уже есть активный абонемент")
    today = date.today()
    membership = Membership(
        client_id=client.id,
        plan=plan,
        start_date=today,
        end_date=today + timedelta(days=plan.duration_days),
        visits_left=plan.visits_limit,
    )
    session.add(membership)
    session.commit()
    return membership


def register_visit(session: Session, client_id: int) -> Visit:
    membership = get_client(session, client_id).active_membership
    if membership is None:
        raise BadRequestError("Нет активного абонемента")
    if membership.visits_left is not None:

        stmt = (
            update(Membership)
            .where(
                Membership.id == membership.id,
                Membership.visits_left > 0,
            )
            .values(visits_left=Membership.visits_left - 1)
        )
        spent = cast("CursorResult[Any]", session.execute(stmt))
        if spent.rowcount == 0:
            session.rollback()
            raise BadRequestError("Нет активного абонемента")
        session.refresh(membership)
    visit = Visit(client_id=client_id, membership=membership)
    session.add(visit)
    session.commit()
    return visit


def list_visits(session: Session, client_id: int) -> Sequence[Visit]:
    get_client(session, client_id)
    query = select(Visit).where(Visit.client_id == client_id)
    return session.scalars(query.order_by(Visit.id.desc())).all()
