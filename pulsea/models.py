from datetime import date, datetime

from sqlalchemy import ForeignKey
from sqlalchemy.orm import (
    DeclarativeBase,
    Mapped,
    mapped_column,
    relationship,
)


class Base(DeclarativeBase):
    pass


class Plan(Base):
    __tablename__ = "plans"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str]
    visits_limit: Mapped[int | None]
    duration_days: Mapped[int]
    price: Mapped[int]


class Membership(Base):
    __tablename__ = "memberships"

    id: Mapped[int] = mapped_column(primary_key=True)
    client_id: Mapped[int] = mapped_column(
        ForeignKey("clients.id"), index=True
    )
    plan_id: Mapped[int] = mapped_column(ForeignKey("plans.id"))
    start_date: Mapped[date]
    end_date: Mapped[date]
    visits_left: Mapped[int | None]  # None — безлимит
    plan: Mapped[Plan] = relationship(lazy="joined")

    @property
    def is_active(self) -> bool:
        return (
            self.end_date >= date.today()
            and (
                self.visits_left is None
                or self.visits_left > 0
            )
        )


class Client(Base):
    __tablename__ = "clients"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str]
    phone: Mapped[str] = mapped_column(unique=True)
    memberships: Mapped[list[Membership]] = relationship(
        order_by=Membership.id
    )

    @property
    def active_membership(self) -> Membership | None:
        return next((m for m in self.memberships if m.is_active), None)


class Visit(Base):
    __tablename__ = "visits"

    id: Mapped[int] = mapped_column(primary_key=True)
    client_id: Mapped[int] = mapped_column(
        ForeignKey("clients.id"), index=True
    )
    membership_id: Mapped[int] = mapped_column(
        ForeignKey("memberships.id")
    )
    visited_at: Mapped[datetime] = mapped_column(default=datetime.now)
    membership: Mapped[Membership] = relationship()

    @property
    def visits_left(self) -> int | None:
        return self.membership.visits_left
