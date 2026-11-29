from datetime import date, datetime
from typing import Annotated

from pydantic import (
    AfterValidator,
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
)

PHONE_PATTERN = r"^\+?[0-9]{10,15}$"

Name = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1, max_length=100),
]


def normalize_phone(phone: str) -> str:
    """Канонический вид номера: «+» и цифры (79991234567 -> +79991234567)."""
    return phone if phone.startswith("+") else f"+{phone}"


Phone = Annotated[
    str, Field(pattern=PHONE_PATTERN), AfterValidator(normalize_phone)
]


class ORMModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class PlanOut(ORMModel):
    id: int
    name: str
    visits_limit: int | None = Field(description="null — безлимит")
    duration_days: int
    price: int = Field(description="Цена в рублях")


class MembershipOut(ORMModel):
    id: int
    plan: PlanOut
    start_date: date
    end_date: date
    visits_left: int | None = Field(description="null — безлимит")


class MembershipCreate(BaseModel):
    plan_id: int


class ClientCreate(BaseModel):
    name: Name
    phone: Phone


class ClientOut(ORMModel):
    id: int
    name: str
    phone: str


class ClientDetail(ClientOut):
    active_membership: MembershipOut | None


class VisitOut(ORMModel):
    id: int
    visited_at: datetime


class VisitCreated(VisitOut):
    visits_left: int | None = Field(description="null — безлимит")
