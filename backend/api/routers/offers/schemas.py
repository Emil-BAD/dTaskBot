import datetime

from pydantic import BaseModel, ConfigDict, Field

from api.routers.tasks.schemas import TaskGetSchema
from api.routers.users.schemas import FreelancerSchema

from db.models import OfferStatusType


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
    author: FreelancerSchema
    task: TaskGetSchema
    created_at: datetime.datetime | None
    edited_at: datetime.datetime | None = Field(alias='updated_at')
