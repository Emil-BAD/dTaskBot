from pydantic import BaseModel, ConfigDict, Field
from typing import List

from db.models import *


class TaskEventFileSchema(BaseModel):
    """
    Схема для возвращения JSON объекта файла события
    \f
    Attributes:
        id (int): айди файла
        key (str): ключ файла в хранилище S3
        bucket_name (str): название бакета
        path (str): название файла
        is_uploaded (bool): загружен или нет
    """
    id: int
    key: str
    bucket_name: str
    path: str
    is_uploaded: bool


class PostTaskEventSchema(BaseModel):
    """
    Схема для отправки события
    \f
    Attributes:
        event_type (TaskEventType): тип события
        source_type (TaskEventSourceType): тип источника события
        message (str): текстовое сообщение
    """
    event_type: TaskEventType
    source_type: TaskEventSourceType
    message: str | None = None


class RetrieveTaskEventIdSchema(BaseModel):
    """
    Класс для полей с айди от событий заказа. Нужен чтобы сохранить порядок полей
    Attributes:
        id (int): айди события
        author_id (int): айди автора события
        task_id (int): айди заказа события
    """
    id: int
    author_id: int
    task_id: int


class RetrieveTaskEventSchema(PostTaskEventSchema, RetrieveTaskEventIdSchema):
    """
    Наследует от схемы для отправки события. Добавляет аттачменты
    \f
    Attributes:
        attachments (list[TaskEventFileSchema]): файлы события
    """
    model_config = ConfigDict(from_attributes=True)

    attachments: List[TaskEventFileSchema] = []
