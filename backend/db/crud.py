from typing import Type, List

from sqlalchemy import or_, and_
from sqlalchemy.orm import Session

from .models import *
from .models import Contract, Task, Offer


class CommonCRUDOperations:
    @staticmethod
    def create_offer(session: Session, **kwargs) -> Offer:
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
    def get_offer_by_id(session: Session, offer_id) -> Type[Offer] | None:
        return session.query(Offer).where(Offer.id == offer_id).first()

    @staticmethod
    def get_offer_by_task_id(session: Session, task_id) -> Type[Offer] | None:
        return session.query(Offer).where(Offer.task_id == task_id).first()

    @staticmethod
    def get_contract_by_offer_id(session: Session, offer_id) -> Type[Contract] | None:
        return session.query(Contract).where(Contract.offer_id == offer_id).first()

    @staticmethod
    def get_offer_any_participant_by_id(session: Session, user, offer_id) -> Type[Offer] | None:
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
    def get_task_any_participant_by_id(session: Session, user, task_id) -> Type[Task] | None:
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
    def create_message(session: Session, **kwargs) -> Message:
        msg = Message(**kwargs)
        session.add(msg)
        session.commit()

        return msg

    @staticmethod
    def get_my_message_by_id(session, user, message_id) -> Message:
        return session.query(Message).where(
            and_(
                Message.author_id == user.id,
                Message.id == message_id
            )
        ).where(Message.is_deleted != True).first()

    @staticmethod
    def create_message_file(session: Session, **kwargs) -> MessageFile:
        msg_file = MessageFile(**kwargs)
        session.add(msg_file)
        session.commit()

        return msg_file

    @staticmethod
    def get_contracts_by_user_id(session: Session, user_id) -> list[Type[Contract]]:
        return session.query(Contract).where(Contract.freelancer_id == user_id).all()

    @staticmethod
    def get_contract_by_id(session: Session, contract_id) -> Type[Contract] | None:
        return session.query(Contract).where(Contract.id == contract_id).first()

    @staticmethod
    def get_user_by_telegram_id_and_context(session: Session, telegram_id: int, context: str) -> Type[User] | None:
        return session.query(User).where(
            and_(
                User.telegram_id == telegram_id,
                User.context == context
            )
        ).first()

    @staticmethod
    def create_task(session: Session, **kwargs) -> Task:
        task = Task(**kwargs)
        session.add(task)
        session.commit()

        return task

    @staticmethod
    def get_task_by_id(session: Session, task_id) -> Type[Task] | None:
        return session.query(Task).where(Task.id == task_id).first()

    @staticmethod
    def get_tasks_by_user_id(session: Session, user_id) -> list[Type[Task]]:
        return session.query(Task).where(Task.author_id == user_id).all()

    @staticmethod
    def get_tasks_by_context(session: Session, context: str) -> list[Type[Task]]:
        return session.query(Task).where(Task.context == context).all()

    @staticmethod
    def get_offers_by_context(session: Session, context: str) -> list[Type[Offer]]:
        return session.query(Offer).join(Task).where(Task.context == context).all()

    @staticmethod
    def get_contracts_by_context(session: Session, context: str) -> list[Type[Contract]]:
        return session.query(Contract).join(Task).where(Task.context == context).all()