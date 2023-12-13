import datetime

from pydantic import BaseModel, ConfigDict, Field

from api.routers.tasks.schemas import TaskGetSchema

from db.models import OfferStatusType


class FreelancerSchema(BaseModel):
    """
    Схема с краткой информацией фрилансера. Скоро перенесем на отдельный апи по фрилансерам мб

    Attributes:
        id (int): айди фрилансера
        username (str): имя пользователя
        full_name (str): полное имя
        bio (str): описание о себе
        phone (str): номер телефона
    """
    id: int
    username: str | None
    full_name: str
    bio: str | None
    phone: str | None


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
