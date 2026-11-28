from collections.abc import Sequence

from fastapi import APIRouter

from pulsea import services
from pulsea.database import SessionDep
from pulsea.models import Plan
from pulsea.schemas import PlanOut

router = APIRouter(prefix="/plans", tags=["plans"])


@router.get("", response_model=list[PlanOut])
def list_plans(session: SessionDep) -> Sequence[Plan]:
    return services.list_plans(session)
