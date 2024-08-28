import datetime
from datetime import datetime
from typing import Annotated

from api.routers.tasks.client_tasks.dependencies import client_task_parameter
from api.routers.tasks.client_tasks.schemas import *
from db.models import Task, TaskStatusType
from fastapi import APIRouter, Request, Depends
from fastapi.encoders import jsonable_encoder
from fastapi.responses import JSONResponse

router = APIRouter(tags=['Client tasks'])

task_not_found_response = JSONResponse({'error': 'Task not found'})


@router.post('')
async def create_my_task(request: Request, token: str, task: TaskCreateSchema):
    task_dict = dict(task)
    task_db = Task(
        author_id=request.state.user.id,
        deadline_days=task.deadline,
        **{d: task_dict[d] for d in task_dict if d != 'deadline'})
    request.state.session.add(task_db)
    request.state.session.commit()
    return JSONResponse(
        {'ok': 'Task created successfully.', 'task': jsonable_encoder(dict(TaskGetSchema.model_validate(task_db)))})


@router.get('', response_model=List[TaskGetSchema])
async def my_tasks(
        request: Request,
        token: str,
        tags: str | None = None,
        archived: bool | None = False,
        offset: int | None = None,
        limit: int | None = None):
    """
    Получить мои задачи
    \f
    :param token: Токен для авторизации
    :param request: Запрос пользователя
    :param tags: необязательные теги для фильтрации
    :param archived: необязательный параметр, по умолчанию false
    :param offset: оффсет
    :param limit: лимит результата
    :return: список заказов
    """
    q = request.state.session.query(Task).filter(Task.author_id == request.state.user.id)
    if tags:
        q = q.filter(Task.tags.contains([tags.split(',')]))
    if not archived:
        q = q.filter(Task.archived.is_(False))
    if limit:
        q = q.limit(limit)
    if offset:
        q = q.offset(offset)
    return q.all()


@router.post('/{task_id}/accept')
async def accept_work(request: Request, token: str, task: Annotated[Task, Depends(client_task_parameter)]):
    if not task:
        return task_not_found_response
    if task.status == TaskStatusType.SUBMITTED:
        task.status = TaskStatusType.COMPLETED
        task.contract.work_stopped_at = datetime.now()
        task.contract.status = ContractStatusType.COMPLETED
        request.state.session.commit()
        return JSONResponse({'ok': 'Work accepted, task is completed!'})
    return JSONResponse({'error': f'Freelancer did not submit work. Current task status: {task.status.value}'})


@router.post('/{task_id}/archive')
async def archive_task(request: Request, token: str, task: Annotated[Task, Depends(client_task_parameter)]):
    """
    Архивировать заказ
    \f
    :param token: Токен для авторизации
    :param request: Запрос пользователя
    :param task: заказ
    :return: 200 or 404
    """
    if not task:
        return task_not_found_response
    task.archived = True
    task.status = TaskStatusType.ARCHIVED
    request.state.session.commit()
    return JSONResponse({'ok': 'Task archived'})


@router.post('/{task_id}/cancel')
async def cancel_task(request: Request, token: str, task: Annotated[Task, Depends(client_task_parameter)]):
    """
    Отмена заказа заказчиком
    :param request: запрос
    :param token: токен атворизации
    :param task: объект заказа
    :return: 409 или 200
    """
    if not task:
        return task_not_found_response
    if task.status == TaskStatusType.ATWORK or task.status == TaskStatusType.SUBMITTED:
        contract = request.state.session.query(Contract).where(
            and_(
                Contract.freelancer_id == task.freelancer_id,
                Contract.task_id == task.id,
                Contract.status == ContractStatusType.ATWORK
            )
        ).first()
        contract.status = ContractStatusType.CANCELLED
        contract.work_stopped_at = datetime.now()
        task.status = TaskStatusType.CANCELLED
        request.state.session.commit()
        return {'ok': 'You cancelled this task.'}
    return JSONResponse({'error': f'You can\'t cancel this task. This task has status {task.status.name}'},
                        status_code=409)


@router.patch('/{task_id}')
async def change_task(request: Request, token: str, task: Annotated[Task, Depends(client_task_parameter)],
                      updated_task: TaskUpdateSchema):
    """
    Изменить данные заказа
    \f
    :param token: Токен для авторизации
    :param request: Запрос пользователя
    :param task: изменяемый заказ
    :param updated_task: Новые параметры заказа
    :return: Обновленный заказ
    """
    if not task:
        return task_not_found_response
    task.update(
        {
            'title': updated_task.title or Task.title,
            'description': updated_task.description or Task.description,
            'budget_from': updated_task.budget_from if updated_task.budget_from and updated_task.budget_to else Task.budget_from,
            'budget_to': updated_task.budget_to if updated_task.budget_from and updated_task.budget_to else Task.budget_to,
            'deadline_days': updated_task.deadline or Task.deadline_days,
            'tags': updated_task.tags or Task.tags
        }
    )
    request.state.session.commit()
    updated_task = {k: v for k, v in dict(updated_task).items() if v is not None}
    updated_task['id'] = task.id
    return {'ok': updated_task}


@router.post('/{task_id}/republish')
async def republish_task(request: Request, token: str, task: Annotated[Task, Depends(client_task_parameter)]):
    if not task:
        return task_not_found_response
    if task.status in [TaskStatusType.ARCHIVED, TaskStatusType.CANCELLED]:
        task.status = TaskStatusType.ACCEPTSOFFERS
        task.contract_id = None
        task.archived = False
        task.freelancer_id = None
        request.state.session.commit()
        return {'ok': 'Task republished.', 'task': TaskGetSchema.model_validate(task)}
    else:
        return JSONResponse({'error': f'Task cannot be republished now. It\'s current status: {task.status}'},
                            status_code=409)
