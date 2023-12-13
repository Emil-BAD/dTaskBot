from pydantic import BaseModel, ConfigDict
from typing import List

from db.models import *


class TaskUpdateSchema(BaseModel):
    id: int
    title: str | None = None
    description: str | None = None
    budget: int | None = None
    budget_from: int | None = None
    budget_to: int | None = None
    deadline_days: int | None = None
    tags: List[str] | None = None


class TaskGetSchema(TaskUpdateSchema):
    model_config = ConfigDict(from_attributes=True)

    author_id: int
    freelancer_id: int | None
    archived: bool
