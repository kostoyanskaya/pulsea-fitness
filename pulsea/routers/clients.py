from collections.abc import Sequence
from typing import Annotated

from fastapi import APIRouter, Query, status

from pulsea import services
from pulsea.database import SessionDep
from pulsea.models import Client, Membership, Visit
from pulsea.schemas import (
    ClientCreate,
    ClientDetail,
    ClientOut,
    MembershipCreate,
    MembershipOut,
    Phone,
    VisitCreated,
    VisitOut,
)

router = APIRouter(prefix="/clients", tags=["clients"])


@router.post(
    "", status_code=status.HTTP_201_CREATED, response_model=ClientOut
)
def create_client(data: ClientCreate, session: SessionDep) -> Client:
    return services.create_client(session, data.name, data.phone)


@router.get("", response_model=list[ClientOut])
def list_clients(
    session: SessionDep, phone: Annotated[Phone | None, Query()] = None
) -> Sequence[Client]:
    return services.list_clients(session, phone)


@router.get("/{client_id}", response_model=ClientDetail)
def get_client(client_id: int, session: SessionDep) -> Client:
    return services.get_client(session, client_id)


@router.post(
    "/{client_id}/memberships",
    status_code=status.HTTP_201_CREATED,
    response_model=MembershipOut,
)
def sell_membership(
    client_id: int, data: MembershipCreate, session: SessionDep
) -> Membership:
    return services.sell_membership(session, client_id, data.plan_id)


@router.post(
    "/{client_id}/visits",
    status_code=status.HTTP_201_CREATED,
    response_model=VisitCreated,
)
def register_visit(client_id: int, session: SessionDep) -> Visit:
    return services.register_visit(session, client_id)


@router.get("/{client_id}/visits", response_model=list[VisitOut])
def list_visits(client_id: int, session: SessionDep) -> Sequence[Visit]:
    return services.list_visits(session, client_id)
