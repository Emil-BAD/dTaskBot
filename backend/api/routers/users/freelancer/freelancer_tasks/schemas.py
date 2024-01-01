from pydantic import BaseModel

from db.models import OfferStatusType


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
