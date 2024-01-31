from db.models import *
from sqlalchemy import or_


def get_interlocutors_crud(session, user):
    return session.query(
        case(
            (
                (Message.author_id == user.id, Message.receiver_id)
            ),
            else_=Message.author_id
        )
    ).distinct().all()


def get_last_message_crud(session, user, inter_id):
    return session.query(Message).where(
        or_(
            and_(
                Message.author_id == user.id,
                Message.receiver_id == inter_id
            ).self_group(),
            and_(
                Message.receiver_id == user.id,
                Message.author_id == inter_id
            ).self_group()
        )
    ).order_by(Message.id.desc()).first()
