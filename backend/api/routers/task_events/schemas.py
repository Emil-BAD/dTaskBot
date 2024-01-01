from pydantic import BaseModel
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
        author_id (int): автор события
        task_id (int): айди заказа
        event_type (TaskEventType): тип события
        source_type (TaskEventSourceType): тип источника события
        message (str): текстовое сообщение
    """
    author_id: int | None = None
    task_id: int
    event_type: TaskEventType
    source_type: TaskEventSourceType
    message: str | None = None


class RetrieveTaskEventSchema(PostTaskEventSchema):
    """
    Наследует от схемы для отправки события. Добавляет аттачменты
    \f
    Attributes:
        attachments (list[TaskEventFileSchema]): файлы события
    """
    attachments: List[TaskEventFileSchema] = []
