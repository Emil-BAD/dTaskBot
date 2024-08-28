from datetime import datetime

from aiogram import Router, F, types

import loader
from bot.states.task_offer_states import *
from db.models import Offer, Task, Message, MessageContextType, MessageSourceType, MessageType, OfferStatusType, \
    TaskStatusType, Contract
from db.crud import CommonCRUDOperations as crud
from bot.keyboards.task_offer_keyboards import task_offer_keyboard_for_author, task_offer_apply

r = Router()


@r.callback_query(F.data.startswith('make_offer'))
async def make_offer_handler(cb, state):
    await state.update_data(task_id=int(cb.data.replace('make_offer:', '')))
    await state.set_state(MakeOfferState.description)
    await cb.message.edit_reply_markup(None)
    await cb.message.answer('Напишите описание вашему отклику на проект')


@r.message(MakeOfferState.description)
async def get_description(msg, state):
    await state.update_data(description=msg.text)
    await state.set_state(MakeOfferState.budget)
    await msg.answer(
        'Укажите бюджет вашего предложения в рублях. Напишите ЦЕЛОЕ число БЕЗ ПРОБЕЛОВ, ЗАПЯТЫХ И ТОЧЕК.'
    )


@r.message(MakeOfferState.budget)
async def get_budget(msg, state):
    try:
        await state.update_data(budget=int(msg.text))
    except:
        await msg.answer('Неправильный формат. Число должно быть ЦЕЛЫМ, БЕЗ ПРОБЕЛОВ, ЗАПЯТЫХ И ТОЧЕК')
    else:
        await state.set_state(MakeOfferState.deadline)
        await msg.answer('Укажите срок в днях, в течении которого вы собираетесь сделать проект')


async def get_deadline_msg_text(user, pfp, offer, data):
    text = (
        f'У вас новый отклик на заказ {offer.task.title}\n\n'
        f'Исполнитель: {user.full_name}\n'
        f'Фото: {"есть" if pfp else "нет"}\n'
        f'Дата регистрации: {user.created_at}\n\n'
        f'Отклики по данной задаче: {loader.URL}/offers/client?token={offer.task.author.token}&task_id={offer.task_id}\n\n'
        f'Отклик по всем задачам: <a href="{loader.URL}/offers/client?token={offer.task.author.token}">тут</a>\n'
        f'Все ваши задачи: <a href="{loader.URL}/tasks/client?token={offer.task.author.token}">тут</a>\n'
        f'API-документация: <a href="{loader.URL}/docs">тут</a>\n\n'
        f'Ваш токен: <code>{offer.task.author.token}</code>\n\n'
        f'Срок: {data["deadline_days"]}\n'
        f'Бюджет: {data["budget"]}\n'
        f'Описание: {data["description"]}\n')
    return text


@r.message(MakeOfferState.deadline)
async def get_deadline(msg: types.Message, state, db_session, user):
    try:
        await state.update_data(deadline_days=int(msg.text))
    except ValueError:
        await msg.answer('Неправильный формат. Напишите целое число дней.')
    else:
        await msg.answer('Создаем и отправляем ваш отклик...')
        data = await state.get_data()
        offer = crud.create_offer(db_session, author_id=user.id, **data)
        task = db_session.query(Task).filter(Task.id == offer.task.id).first()
        if task.chat_id:
            pfp = await msg.from_user.get_profile_photos(limit=1)
            msg_text = await get_deadline_msg_text(user, pfp, offer, data)
            await msg.bot.send_message(
                offer.task.chat_id,
                text=msg_text,
                disable_web_page_preview=True,
                reply_markup=task_offer_keyboard_for_author(offer)
            )
            await msg.answer('Ваш отклик успешно отправлен.')
            await state.clear()
        else:
            pfp = await msg.from_user.get_profile_photos(limit=1)
            msg_text = await get_deadline_msg_text(user, pfp, offer, data)
            await msg.bot.send_message(
                offer.task.author.telegram_id,
                text=msg_text,
                disable_web_page_preview=True,
                reply_markup=task_offer_keyboard_for_author(offer)
            )
            await msg.answer('Ваш отклик успешно отправлен.')
            await state.clear()


@r.callback_query(F.data.startswith('apply_offer:'))
async def apply_offer_handler(cb, state, db_session):
    offer_id = int(cb.data.split(':')[1])
    offer = crud.get_offer_by_id(db_session, offer_id=offer_id)
    if offer.status == OfferStatusType.ACCEPTED:
        return await cb.answer("Вы уже отреагировали на этот отклик", show_alert=True)
    status = cb.data.split(':')[2]
    if status == "apply":
        await state.update_data(offer_id=offer_id)
        await cb.message.answer("Пожалуйста введите сумму договора")
        await state.set_state(ApplyOfferState.budget)
    else:
        await cb.message.delete()
    await cb.answer()


@r.message(ApplyOfferState.budget)
async def get_budget(msg, state, db_session, bot):
    try:
        await state.update_data(budget=int(msg.text))
    except:
        return await msg.answer('Неправильный формат. Число должно быть ЦЕЛЫМ, БЕЗ ПРОБЕЛОВ, ЗАПЯТЫХ И ТОЧЕК')
    data = await state.get_data()
    offer = crud.get_offer_by_id(db_session, offer_id=data['offer_id'])
    offer.status = OfferStatusType.ACCEPTED
    offer.budget = data['budget']
    db_session.commit()
    await bot.send_message(
        offer.author.telegram_id,
        "По вашему отклику:\n"
        f"{offer.description}\n"
        f"На заказ:\n"
        f"{offer.task.title}\n"
        f"От заказчика:\n"
        f"{offer.task.author.full_name}\n"
        f"Создан новый договор!\n\n"
        f"Согласованная сумма договора. {data['budget']}руб.",
        reply_markup=task_offer_apply(offer)
    )
    await msg.answer("Отправлено исполнителю!")
    await state.clear()


@r.callback_query(F.data.startswith('finish_apply_offer:'))
async def apply_offer_handler(cb, state, db_session, user, bot):
    offer_id = int(cb.data.split(':')[1])
    status = cb.data.split(':')[2]
    if status == "apply":
        contract = crud.get_contract_by_offer_id(db_session, offer_id=offer_id)
        if contract:
            return await cb.answer("Договор уже создан!", show_alert=True)

        offer = crud.get_offer_by_id(db_session, offer_id=offer_id)
        offer.status = OfferStatusType.ACCEPTED
        offer_task = offer.task
        # остальным откликам по задаче меняем статус на ОТКАЗАНО
        for o in offer_task.offers:
            if o.id != offer.id:
                o.status = OfferStatusType.REJECTED

        # меняем статус задачи на В РАБОТЕ и устанавливаем соответствующие значения
        offer_task.status = TaskStatusType.ATWORK
        offer_task.freelancer_id = offer.author_id

        contract = Contract(
            freelancer_id=offer.author_id,
            client_id=offer_task.author_id,
            offer_id=offer.id,
            task_id=offer_task.id,
            budget=offer.budget,
            deadline_days=offer.deadline_days,
            work_started_at=datetime.now()
        )

        message = Message(
            author_id=user.id,
            receiver_id=offer.author_id,
            type=MessageType.ACCEPTOFFER,
            context=MessageContextType.TASK,
            task_id=offer_task.id,
            source=MessageSourceType.BOT
        )
        db_session.add(contract)
        db_session.add(message)
        db_session.commit()

        await cb.message.answer(
            "Ваш договор успешно подписан, приступайте к задаче, как сделаете задачу, нажмите по кнопке сдать работу. Ваша задача уже появилась в вашем windows-приложении как новая задача. Нажмите на запуск в приложении, когда начнете делать задачу.")

        task = db_session.query(Task).filter(Task.id == offer.task.id).first()
        if task.chat_id:
            await bot.send_message(
                offer.task.chat_id,
                f'Договор подписан {offer.task.title}'
            )
        else:
            await bot.send_message(
                offer.task.author.id,
                f'Договор подписан {offer.task.title}'
            )