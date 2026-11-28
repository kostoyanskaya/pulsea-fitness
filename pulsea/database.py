from collections.abc import Iterator
from typing import Annotated

from fastapi import Depends, Request
from sqlalchemy import Engine
from sqlalchemy.orm import Session

from pulsea.models import Base, Plan


def init_db(engine: Engine) -> None:
    """Создаёт таблицы и тарифы клуба."""
    Base.metadata.create_all(engine)
    plans = [
        Plan(
            id=1, name="Разовое", visits_limit=1,
            duration_days=7, price=1000,
        ),
        Plan(
            id=2, name="8 занятий", visits_limit=8,
            duration_days=30, price=6000,
        ),
        Plan(
            id=3, name="Безлимит", visits_limit=None,
            duration_days=30, price=9000,
        ),
    ]
    with Session(engine) as session:
        for plan in plans:
            session.merge(plan)
        session.commit()


def get_session(request: Request) -> Iterator[Session]:
    with Session(request.app.state.engine, expire_on_commit=False) as s:
        yield s


SessionDep = Annotated[Session, Depends(get_session)]
