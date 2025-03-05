from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime

from db.models import OfferStatusType, TaskStatusType
from api.routers.users.freelancer.schemas import FreelancerSchema


class MyOffersSchema(BaseModel):
    id: int
    status: TaskStatusType
    author: FreelancerSchema
    title: str
    description: Optional[str] = None
    budget: int | None
    budget_from: int | None
    budget_to: int | None
    deadline: int | None
    tags: List[str]
    archived: bool | None
    created_at: datetime | None
    updated_at: datetime | None


class MyContractsSchema(BaseModel):
    id: int
    freelancer_id: int | None
    client_id: int
    offer_id: int | None
    task_id: int
    budget: int | None
    deadline_days: int | None
    cancelled_by_freelancer: bool | None
    status: TaskStatusType
    work_started_at: Optional[datetime] = None
    work_stopped_at: Optional[datetime] = None
    created_at: datetime | None
    updated_at: datetime | None
    task: MyOffersSchema


class MakeOfferSchema(BaseModel):
    """
    Форма заполнения отклика
    \f
    Attributes:
        description (str): описание отклика
        budget (int): бюджет отклика
        deadline_days (int): срок отклика
    """
    description: str
    budget: int
    deadline_days: int
