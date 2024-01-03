from pydantic import BaseModel
from typing import List
from datetime import datetime

from db.models import OfferStatusType, TaskStatusType
from api.routers.users.freelancer.schemas import FreelancerSchema


class MyTasksSchema(BaseModel):
    id: int
    status: TaskStatusType
    author_id: int
    author: FreelancerSchema
    title: str
    description: str
    budget: int | None
    budget_from: int | None
    budget_to: int | None
    deadline_days: int | None
    tags: List[str]
    archived: bool | None
    work_started_at: datetime | None
    work_stopped_at: datetime | None
    created_at: datetime | None
    updated_at: datetime | None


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
