import datetime

from fastapi import APIRouter, Depends, Request
from fastapi.responses import JSONResponse
from typing import Annotated
from sqlalchemy import and_, or_

from db.models import *
from api.routers.tasks.freelancer_tasks.dependencies import freelancer_task_parameter
from api.routers.tasks.freelancer_tasks.schemas import MakeOfferSchema, MyTasksSchema

import loader

router = APIRouter(tags=['Freelancer tasks'])
# ответ на запрос если не найден заказ
task_not_found = JSONResponse({'error': 'Task not found.'}, status_code=404)


@router.get('', response_model=list[MyTasksSchema])
async def get_my_tasks(request: Request, token: str, offset: int | None = None, limit: int | None = None):
    """
    Получение заказов фрилансера
    :param request: запрос
    :param token: токен авторизации
    :param offset: оффсет
    :param limit: лимит
    :return: список заказов
    """
    q = request.state.session.query(Task).filter(Task.freelancer_id == request.state.user.id)
    if offset:
        q = q.offset(offset)
    if limit:
        q = q.limit(limit)
    return q.all()


@router.post('/{task_id}/cancel')
async def cancel_task(request: Request, token: str, task: Annotated[Task, Depends(freelancer_task_parameter)]):
    """
    Отменить текущую задачу фрилансера
    \f
    :param request: запрос
    :param token: токен атворизации
    :param task: заказ
    :return: 404 or 409 or 200
    """
    if not task:
        return task_not_found
    if task.status == TaskStatusType.ATWORK or task.status == TaskStatusType.SUBMITTED:
        contract = request.state.session.query(Contract).where(
            and_(
                Contract.task_id == task.id,
                Contract.status == ContractStatusType.ATWORK
            )
        ).first()
        contract.status = ContractStatusType.CANCELLED
        contract.cancelled_by_freelancer = True
        contract.work_stopped_at = datetime.now()
        task.status = TaskStatusType.CANCELLED
        request.state.session.commit()
        return JSONResponse({'ok': 'You cancelled this task.'})
    else:
        return JSONResponse({'error': f'You can\'t cancel this task. This task has status {task.status.name}'}, status_code=409)


@router.post('/{task_id}/offer')
async def make_offer(request: Request, token: str, task_id: int, offer_body: MakeOfferSchema):
    """
    Отправить отклик на заказ
    \f
    :param request: запрос
    :param token: токен атворизации
    :param task_id: айди заказа
    :param offer_body: форма отклика
    :return: 404 or 410 or 403 or 409 or 200
    """
    task = request.state.session.query(Task).get(task_id)
    if not task:
        return task_not_found
    if task.status != TaskStatusType.ACCEPTSOFFERS:
        return JSONResponse({'error': 'This task does not accept offers anymore.'}, status_code=410)
    user_relations = request.state.session.query(UserRelation).filter(
        or_(
            and_(
                UserRelation.user_id == request.state.user.id,
                UserRelation.related_user_id == task.author_id
            ).self_group(),
            and_(
                UserRelation.user_id == task.author_id,
                UserRelation.related_user_id == request.state.user.id
            ).self_group()
        )
    ).first()
    if user_relations and (user_relations.status == UserRelationStatusType.BLOCKED or user_relations.status == UserRelationStatusType.DISALLOW_OFFERS):
        return JSONResponse({'error': 'You are not allowed to make offers to this users\' tasks.'}, status_code=403)
    offer = request.state.session.query(Offer).filter(and_(Offer.task_id == task.id, Offer.author_id == request.state.user.id)).first()
    if offer:
        return JSONResponse({'error': 'You already made offer to this task.'}, status_code=409)
    offer_body = dict(offer_body)
    offer_body.update(
        author_id=request.state.user.id,
        task_id=task.id,
        status=OfferStatusType.PENDING
    )
    offer = Offer(**offer_body)
    request.state.session.add(offer)
    request.state.session.commit()

    message = Message(
        author_id=request.state.user.id,
        receiver_id=task.author_id,
        context=MessageContextType.OFFER,
        source=MessageSourceType.WEB,
        type=MessageType.MESSAGE,
        text=f"{offer_body['description']}\n\nБюджет: {offer_body['budget']}₽\nСрок: {offer_body['deadline_days']}",
        offer_id=offer.id
    )
    request.state.session.add(message)
    request.state.session.commit()

    await loader.bot.send_message(
        task.author.telegram_id,
        f'У вас новый отклик на заказ {task.title}\n\n'
        f'Исполнитель: {request.state.user.full_name}\n'
        f'Дата регистрации: {request.state.user.created_at}\n\n'
        f'Отклики по данной задаче: {loader.URL}/offers?token={task.author.token}&task_id={task.id}\n\n'
        f'Отклик по всем задачам: <a href="{loader.URL}/offers?token={task.author.token}">тут</a>\n'
        f'Все ваши задачи: <a href="{loader.URL}/tasks/my?token={task.author.token}">тут</a>\n'
        f'API-документация: <a href="{loader.URL}/docs">тут</a>\n\n'
        f'Ваш токен: <b>{task.author.token}</b>',
        disable_web_page_preview=True
    )
    return JSONResponse({'ok': 'Offer sent.'})


@router.post('/{task_id}/submit')
async def submit_task(request: Request, token: str, task: Annotated[Task, Depends(freelancer_task_parameter)]):
    """
    Сдать работу по заказу на проверку
    \f
    :param request: запрос
    :param token: токен авторизации
    :param task: заказ
    :return: 404 or 200
    """
    if not task:
        return task_not_found
    if task.status == TaskStatusType.ATWORK:
        request.state.session.add(Message(
            author_id=request.state.user.id,
            receiver_id=task.author_id,
            context=MessageContextType.TASK,
            task_id=task.id,
            type=MessageType.SUBMITWORK,
            source=MessageSourceType.WINDOWSCLIENT
        ))
        task.status = TaskStatusType.SUBMITTED
        request.state.session.commit()
        return JSONResponse({'ok': 'Work submitted. Client will check and accept your work.'})
    else:
        return JSONResponse({'error': f'You can\'t submit this task. This task has status {task.status.name}'})
