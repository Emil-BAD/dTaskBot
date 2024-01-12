from fastapi import APIRouter, Request, UploadFile, Depends, Response
from fastapi.responses import JSONResponse
from typing import Annotated
from sqlalchemy import and_, or_

import aioboto3
import io
import loader
import datetime

from api.routers.tasks.task_events.schemas import PostTaskEventSchema, RetrieveTaskEventSchema
from api.routers.tasks.task_events.dependencies import task_event_parameter

from db.models import TaskEvent, Task, TaskEventFile, TaskEventType, TaskEventSourceType

router = APIRouter(tags=['Task events'])

# подготовка сессии с3 для хранения файлов
s3_session = aioboto3.Session()
s3_data = {
    'service_name': 's3',
    'endpoint_url': 'https://storage.clo.ru',
    "aws_access_key_id": loader.S3_KEY_ID,
    "aws_secret_access_key": loader.S3_SECRET_KEY

}


@router.post('')
async def send_task_event(
        request: Request,
        token: str,
        task: Annotated[Task, Depends(task_event_parameter)],
        task_event: PostTaskEventSchema):
    """
    Создать/отправить событие по заказу.
    \f
    :param request: запрос
    :param token: токен
    :param task: объект заказа
    :param task_event: тело запроса, аргументы события
    :return: 201 или 404
    """
    if not task:
        return Response(content='Task not found.', status_code=404)
    task_event = TaskEvent(author_id=request.state.user.id, task_id=task.id, **dict(task_event))
    request.state.session.add(task_event)
    request.state.session.commit()
    return JSONResponse({'ok': 'Event created.', 'event': dict(RetrieveTaskEventSchema.model_validate(task_event))}, status_code=201)
    # return Response(content='Event created', status_code=201)


@router.post('/{task_event_id}/files')
async def add_file_to_event(request: Request, token: str, task_event_id: int, files: list[UploadFile]):
    """
    Загрузка файлов события
    \f
    :param request: запрос
    :param token: токен
    :param task_event_id: айди события, файлы которого загружаются
    :param files: собственно файлы
    :return: 404 или 200
    """
    # проверяем наличие события
    task_event = request.state.session.query(TaskEvent).filter(
        and_(TaskEvent.author_id == request.state.user.id,
        TaskEvent.id == task_event_id)
    ).filter(TaskEvent.is_deleted != True).first()
    if not task_event:
        return Response(content='Task event not found.', status_code=404)
    async with s3_session.client(**s3_data) as s3:
        # соединяемся с с3 и загружаем файлы
        time = int(datetime.datetime.now().timestamp())
        j = 0
        for file in files:
            j += 1
            file_bytes = await file.read()
            task_event_file = TaskEventFile(
                key=f'{task_event.id}_{time}_{j}',
                bucket_name='deadlinetaskbot-default-bucket',
                path=file.filename,
                task_event_id=task_event.id
            )
            await s3.upload_fileobj(io.BytesIO(file_bytes), 'deadlinetaskbot-default-bucket', task_event_file.key)
            task_event_file.is_uploaded = True
            request.state.session.add(task_event_file)
        request.state.session.commit()
        await s3.close()
    return Response(content='Files uploaded.')


@router.get('', response_model=list[RetrieveTaskEventSchema])
async def get_task_events(
        request: Request,
        token: str,
        task: Annotated[Task, Depends(task_event_parameter)],
        ids: str | None = 'all',
        author_id: int | None = None,
        event_type: TaskEventType | None = None,
        source_type: TaskEventSourceType | None = None,
        created_at: datetime.datetime | None = None,
        updated_at: datetime.datetime | None = None,
        offset: int | None = None,
        limit: int | None = None
):
    """
    Получение списка событий. Есть несколько возможностей фильтрации
    \f
    :param request: запрос
    :param token: токен
    :param task: объект заказа
    :param ids: айдишки, по которым берутся события
    :param author_id: айди автора событий
    :param event_type: тип событий
    :param source_type: тип источника событий
    :param created_at: дата создания
    :param updated_at: дата последнего изменения
    :param offset: offset
    :param limit: result limit
    :return: 422 or 200
    """
    if not task:
        return Response(content='Task not found.', status_code=404)
    if ids == 'all':
        q = request.state.session.query(TaskEvent).filter(
            and_(
                TaskEvent.task.has(id=task.id),
                or_(
                    TaskEvent.author_id == request.state.user.id,
                    or_(
                        TaskEvent.task.has(author_id=request.state.user.id),
                        TaskEvent.task.has(freelancer_id=request.state.user.id)
                    ).self_group()
                ).self_group()
            )
        )
    else:
        try:
            q = request.state.session.query(TaskEvent).filter(
                TaskEvent.id.in_([int(s) for s in ids.split(',')])
            )
        except ValueError:
            return Response(content='Wrong ids syntax. Ids must contain integers separated by ,', status_code=422)
    q = q.filter(TaskEvent.is_deleted != True)
    if author_id:
        q = q.filter(TaskEvent.author_id == author_id)
    if event_type:
        q = q.filter(TaskEvent.event_type == event_type)
    if source_type:
        q = q.filter(TaskEvent.source_type == source_type)
    if created_at:
        q = q.filter(TaskEvent.created_at == created_at)
    if updated_at:
        q = q.filter(TaskEvent.updated_at == updated_at)
    if offset:
        q = q.offset(offset)
    if limit:
        q = q.limit(limit)
    return q.all()


@router.delete('/{task_event_id}')
async def delete_task_event(request: Request, token: str, task_event_id: int):
    """
    Удалить событие
    \f
    :param request: запрос
    :param token: токен авторизации
    :param task_event_id: айди события
    :return: 404 or 200
    """
    task_event = request.state.session.query(TaskEvent).filter(
        and_(
            TaskEvent.id == task_event_id,
            TaskEvent.author_id == request.state.user.id
        )
    ).first()
    if not task_event:
        return Response(content='Task event not found.', status_code=404)
    task_event.is_deleted = True
    # request.state.session.delete(task_event)
    request.state.session.commit()
    return Response(content='Event deleted.')
