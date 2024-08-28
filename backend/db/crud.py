from .models import *

from sqlalchemy import or_


class CommonCRUDOperations:
    @staticmethod
    def create_offer(session, **kwargs):
        offer = Offer(**kwargs)
        session.add(offer)
        session.commit()

        CommonCRUDOperations.create_message(
            session,
            author_id=offer.author_id,
            receiver_id=offer.task.author_id,
            context=MessageContextType.OFFER,
            source=MessageSourceType.BOT,
            type=MessageType.MESSAGE,
            text=f"{offer.description}\n\nБюджет: {offer.budget}₽\nСрок: {offer.deadline_days}",
            offer_id=offer.id
        )

        return offer

    @staticmethod
    def get_offer_by_id(session, offer_id):
        return session.query(Offer).where(Offer.id == offer_id).first()

    @staticmethod
    def get_contract_by_offer_id(session, offer_id):
        return session.query(Contract).where(Contract.offer_id == offer_id).first()

    @staticmethod
    def get_offer_any_participant_by_id(session, user, offer_id):
        return session.query(Offer).where(
            and_(
                or_(
                    Offer.author_id == user.id,
                    Offer.task.has(author_id=user.id)
                ).self_group(),
                Offer.id == offer_id
            )
        ).first()

    @staticmethod
    def get_task_any_participant_by_id(session, user, task_id):
        return session.query(Task).where(
            and_(
                or_(
                    Task.author_id == user.id,
                    Task.freelancer_id == user.id
                ).self_group(),
                Task.id == task_id
            )
        ).first()

    @staticmethod
    def create_message(session, **kwargs):
        msg = Message(**kwargs)
        session.add(msg)
        session.commit()

        return msg

    @staticmethod
    def get_my_message_by_id(session, user, message_id):
        return session.query(Message).where(
            and_(
                Message.author_id == user.id,
                Message.id == message_id
            )
        ).where(Message.is_deleted != True).first()

    @staticmethod
    def create_message_file(session, **kwargs):
        msg_file = MessageFile(**kwargs)
        session.add(msg_file)
        session.commit()

        return msg_file
