from fastapi.responses import JSONResponse
from fastapi.encoders import jsonable_encoder
from fastapi import UploadFile
from sqlalchemy import or_, and_, case, select

from .schemas import CreateMessageSchema, GetMessageSchema
from .crud import get_last_message_crud, get_interlocutors_crud

from db.crud import CommonCRUDOperations
from db.models import Task, Message, Offer, MessageContextType, MessageFile

import aioboto3
import loader
import datetime
import io

s3_session = aioboto3.Session()
s3_data = {
    'service_name': 's3',
    'endpoint_url': 'https://storage.clo.ru',
    "aws_access_key_id": loader.S3_KEY_ID,
    "aws_secret_access_key": loader.S3_SECRET_KEY
}


def get_dialogs_service(session, user):
    interlocutor_ids = get_interlocutors_crud(session, user)
    dialogs = []
    for inter in interlocutor_ids:
        last_msg = get_last_message_crud(session, user, inter[0])
        if last_msg.author_id == user.id:
            last_msg.interlocutor_id = last_msg.receiver_id
            last_msg.interlocutor = last_msg.receiver
        else:
            last_msg.interlocutor_id = last_msg.author_id
            last_msg.interlocutor = last_msg.author
        dialogs.append(
            dict(GetMessageSchema.model_validate(last_msg))
        )
    return dialogs


def send_message_service(session, user, message: CreateMessageSchema):
    if message.context == MessageContextType.TASK:
        if not message.task_id:
            return JSONResponse({'error': 'Id of task for which you send message, must be included.'}, status_code=400)
        # elif message.offer_id is not None:
            # return JSONResponse({'error': 'If context is for task, offer_id must be null.'}, status_code=400)
        task = CommonCRUDOperations.get_task_any_participant_by_id_crud(session, user, message.task_id)
        if not task:
            return JSONResponse({'error': 'Task not found.'}, status_code=400)
    elif message.context == MessageContextType.OFFER:
        if not message.offer_id:
            return JSONResponse({'error': 'Id of offer for which you send message, must be included.'}, status_code=400)
        # elif message.task_id is not None:
            # return JSONResponse({'error': 'If context is for offer, task_id must be null.'}, status_code=400)
        offer = CommonCRUDOperations.get_offer_any_participant_by_id_crud(session, user, message.offer_id)
        if not offer:
            return JSONResponse({'error': 'Offer not found.'}, status_code=400)
    msg = CommonCRUDOperations.create_message_crud(session, author_id=user.id, **dict(message))
    msg.interlocutor_id = msg.receiver_id
    msg.interlocutor = msg.receiver
    return JSONResponse({'ok': f'Message sent.', 'message': jsonable_encoder(dict(GetMessageSchema.model_validate(msg)))}, status_code=201)


async def send_attachment_service(session, user, message_id, files: list[UploadFile]):
    message = CommonCRUDOperations.get_my_message_by_id_crud(session, user, message_id)
    if not message:
        return JSONResponse({'error': 'Message not found!'}, status_code=404)
    async with s3_session.client(**s3_data) as s3:
        time = int(datetime.datetime.now().timestamp())
        j = 0
        for file in files:
            j += 1
            file_bytes = await file.read()
            msg_file = CommonCRUDOperations.create_message_file_crud(
                session,
                key=f'{message.id}_{time}_{j}',
                bucket_name='deadlinetaskbot-default-bucket',
                path=file.filename,
                message_id=message.id
            )
            await s3.upload_fileobj(io.BytesIO(file_bytes), 'deadlinetaskbot-default-bucket', msg_file.key)
            msg_file.is_uploaded = True
        session.commit()
        await s3.close()
    return JSONResponse({'ok': 'Files uploaded'})


def get_messages_service(session, user, **kwargs):
    if kwargs['context'] == MessageContextType.TASK:
        if not kwargs['task_id']:
            return JSONResponse({'error': 'Task id must be provided.'}, status_code=400)
        task = CommonCRUDOperations.get_task_any_participant_by_id_crud(session, user, kwargs['task_id'])
        if not task:
            return JSONResponse({'error': 'Task not found.'}, status_code=404)
        msg_q = session.query(Message).where(
            and_(
                Message.task_id == task.id,
                or_(
                    and_(
                        Message.author_id == kwargs['interlocutor_id'],
                        Message.receiver_id == user.id
                    ).self_group(),
                    and_(
                        Message.receiver_id == kwargs['interlocutor_id'],
                        Message.author_id == user.id
                    ).self_group()
                ).self_group()
            )
        )
    else:
        if not kwargs['offer_id']:
            return JSONResponse({'error': 'Offer id must be provided.'}, status_code=400)
        offer = CommonCRUDOperations.get_offer_any_participant_by_id_crud(session, user, kwargs['offer_id'])
        if not offer:
            return JSONResponse({'error': 'Offer not found.'}, status_code=404)
        msg_q = session.query(Message).where(
            and_(
                Message.offer_id == offer.id,
                or_(
                    and_(
                        Message.author_id == kwargs['interlocutor_id'],
                        Message.receiver_id == user.id
                    ).self_group(),
                    and_(
                        Message.receiver_id == kwargs['interlocutor_id'],
                        Message.author_id == user.id
                    ).self_group()
                ).self_group()
            )
        )
    if kwargs['ids'] != 'all':
        try:
            msg_q = msg_q.where(
                Message.id.in_([int(s) for s in kwargs['ids'].split(',')])
            )
        except ValueError:
            return JSONResponse({'error': 'Wrong ids syntax. Ids must contain integers separated by comma'}, status_code=422)
    msg_q = msg_q.where(Message.is_deleted != True)
    if kwargs['author_id']:
        msg_q = msg_q.where(Message.author_id == kwargs['author_id'])
    if kwargs['message_type']:
        msg_q = msg_q.where(Message.type == kwargs['message_type'])
    if kwargs['source_type']:
        msg_q = msg_q.where(Message.source_type == kwargs['source_type'])
    if kwargs['offset']:
        msg_q = msg_q.offset(kwargs['offset'])
    if kwargs['limit']:
        msg_q = msg_q.limit(kwargs['limit'])
    res = []
    for msg in msg_q.all():
        if msg.author_id == user.id:
            msg.interlocutor_id = msg.receiver_id
            msg.interlocutor = msg.receiver
        else:
            msg.interlocutor_id = msg.author_id
            msg.interlocutor = msg.author
        res.append(msg)
    return res


def delete_message_service(session, user, message_id):
    message = session.query(Message).filter(
        and_(
            Message.id == message_id,
            Message.author_id == user.id
        )
    ).first()
    if not message:
        return JSONResponse({'error': 'Task event not found.'}, status_code=404)
    message.is_deleted = True
    session.commit()
    return JSONResponse({'ok': 'Message deleted.'}, status_code=200)
