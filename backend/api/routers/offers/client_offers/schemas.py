import datetime

from sqlalchemy import and_
from pydantic import BaseModel, Field

from api.routers.tasks.client_tasks.schemas import TaskGetSchema
from api.routers.users.freelancer.schemas import FreelancerSchema

from db.models import OfferStatusType, Task, TaskStatusType


class OfferFreelancerSchema(FreelancerSchema):
    has_windows_client: bool

    # def __init__(self, session, **data):
        # super().__init__(completed_tasks=session.query(Task).where(and_(Task.freelancer_id == data['id'], Task.status == TaskStatusType.COMPLETED)).count(), **data)


class GetOffersSchema(BaseModel):
    """
    Схема отклика

    Attributes:
        id (int): айди отклика
        status (OfferStatusType): статус отклика (принят, отказано)
        description (str): описание отклика
        budget (int): бюджет отклика
        deadline_days (int): срок отклика
        author (FreelancerSchema): автор отклика
        task: (TaskGetSchema): заказ на который сделан отклик
        created_at (datetime.datetime): дата создания отклика
        edited_at (datetime.datetime): дата последнего изменения
    """
    id: int
    status: OfferStatusType
    description: str
    budget: int | None
    deadline_days: int
    author: OfferFreelancerSchema
    completed_tasks: int = 0
    task: TaskGetSchema
    created_at: datetime.datetime | None
    edited_at: datetime.datetime | None = Field(alias='updated_at')
