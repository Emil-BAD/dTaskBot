from fastapi import Request
from sqlalchemy import and_, or_

from db.models import Task


async def task_event_parameter(request: Request, task_id: int):
    """
    Прикрепляет автоматически заказ для методов по событиям в заказе.
    \f
    :param request: запрос
    :param task_id: айди заказа
    :return: объект заказа
    """
    return request.state.session.query(Task).filter(
        and_(
            Task.id == task_id,
            or_(
                Task.freelancer_id == request.state.user.id,
                Task.author_id == request.state.user.id
            ).self_group()
        )
    ).first()
