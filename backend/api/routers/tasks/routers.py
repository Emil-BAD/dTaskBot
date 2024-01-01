from fastapi import APIRouter, Request, Response, status
from fastapi.responses import JSONResponse
from typing import List

from api.routers.tasks.schemas import TaskGetSchema, TaskUpdateSchema
from api.routers.task_events.routers import router as TaskEventRouter

from db.models import Task

router = APIRouter(tags=['tasks'])

# готовый ответ в случае, если заказа не существует
task_not_found_response = JSONResponse({'error': 'Task with such id not found.'}, status_code=404)


@router.get('/my', response_model=List[TaskGetSchema])
async def my_tasks(request: Request, token: str, tags: str | None = None, archived: bool | None = False):
    """
    Получить мои задачи
    \f
    :param token: Токен для авторизации
    :param request: Запрос пользователя
    :param tags: необязательные теги для фильтрации
    :param archived: необязательный параметр, по умолчанию false
    :return: список заказов
    """
    q = request.state.session.query(Task).filter(Task.author_id == request.state.user.id)
    if tags:
        q = q.filter(Task.tags.contains([tags.split(',')]))
    if archived:
        q = q.filter(Task.archived.is_(True))
    else:
        q = q.filter(Task.archived.is_(False))
    return q.all()


@router.patch('/archive')
async def archive_task(request: Request, token: str, task_id: int):
    """
    Архивировать заказ
    \f
    :param token: Токен для авторизации
    :param request: Запрос пользователя
    :param task_id: Айди заказа
    :return: 200 or 404
    """
    task = request.state.session.query(Task).filter(
        Task.id == task_id).filter(Task.author_id == request.state.user.id).first()
    if not task:
        return task_not_found_response
    task.archived = True
    request.state.session.commit()
    return JSONResponse({'ok': 'Task archived'})


@router.patch('/change')
async def change_task(request: Request, token: str, updated_task: TaskUpdateSchema):
    """
    Изменить данные заказа
    \f
    :param token: Токен для авторизации
    :param request: Запрос пользователя
    :param updated_task: Новые параметры заказа
    :return: Обновленный заказ
    """
    task = request.state.session.query(Task).filter(Task.id == updated_task.id).filter(
        Task.author_id == request.state.user.id
    )
    if not task.first():
        return task_not_found_response
    task.update(
        {
            'title': updated_task.title or Task.title,
            'description': updated_task.description or Task.description,
            'budget': updated_task.budget or Task.budget,
            'budget_from': updated_task.budget_from if updated_task.budget_from and updated_task.budget_to else Task.budget_from,
            'budget_to': updated_task.budget_to if updated_task.budget_from and updated_task.budget_to else Task.budget_to,
            'deadline_days': updated_task.deadline_days or Task.deadline_days,
            'tags': updated_task.tags or Task.tags
        }
    )
    request.state.session.commit()
    return {'ok': updated_task.dict(exclude_none=True)}

# добавляем роутер событий
router.include_router(
    TaskEventRouter,
    prefix='/events'
)
