from datetime import datetime

import loader
from aiogram import Router, F, types, Bot
from bot.keyboards.task_offer_keyboards import task_offer_keyboard_for_author, task_offer_apply
from bot.keyboards.contract_keyboard import contract_executor_keyboard
from bot.states.task_offer_states import *
from db.crud import CommonCRUDOperations as crud
from db.models import Message, MessageContextType, MessageSourceType, MessageType, OfferStatusType, \
    TaskStatusType, Contract, User, ContractStatusType

r = Router()


@r.callback_query(F.data.startswith('make_offer'))
async def make_offer_handler(cb, state, db_session, user):

    task_id = int(cb.data.replace('make_offer:', ''))
    offers = crud.get_offer_by_task_id(session=db_session, task_id=task_id)

    if not offers or offers.task.author.telegram_id != user.telegram_id:
        await state.update_data(task_id=task_id)
        await state.set_state(MakeOfferState.description)
        await cb.message.edit_reply_markup(None)
        await cb.message.answer('Напишите описание вашему отклику на проект')
    else:
        await cb.message.answer('Вы уже откликнулись')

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

        pfp = await msg.from_user.get_profile_photos(limit=1)

        # Определение формата "день", "дня", "дней"
        if data["deadline_days"] % 10 == 1 and data["deadline_days"] % 100 != 11:
            days_word = "день"
        elif data["deadline_days"] % 10 in {2, 3, 4} and not (data["deadline_days"] % 100 in {12, 13, 14}):
            days_word = "дня"
        else:
            days_word = "дней"

        await msg.bot.send_message(
            offer.task.chat_id,
            f'<b>У вас новый отклик на задачу!</b>\n\n'
            f'<b>Название задачи</b>:  {offer.task.title}\n\n'
            f'<b>Описание задачи</b>: {data["description"]}\n\n'
            f'Исполнитель: {user.full_name} @{user.username}\n'
            f'Фото: {"есть" if pfp else "нет"}\n'
            f'Дата регистрации: {user.created_at}\n\n'
            f'<b>Срок</b>: {data["deadline_days"]} {days_word}\n'
            f'<b>Бюджет</b>: {data["budget"]} руб.\n\n'
            f'Отклики по данной задаче: {loader.URL}/offers?token={offer.task.author.token}&task_id={offer.task_id}\n\n'
            f'Отклик по всем задачам: <a href="{loader.URL}/offers?token={offer.task.author.token}">тут</a>\n'
            f'Все ваши задачи: <a href="{loader.URL}/tasks?token={offer.task.author.token}">тут</a>\n'
            f'API-документация: <a href="{loader.URL}/docs">тут</a>\n\n'
            f'Ваш токен: <code>{offer.task.author.token}</code>\n\n',
            reply_markup=task_offer_keyboard_for_author(offer),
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

        await cb.message.edit_text(
            f"<b>Текущая задача</b>:  {contract.task.title}\n\n"
            f"<b>Описание задачи</b>:  {contract.task.description}\n\n"
            f"Заказчик: {contract.task.author.full_name} @{contract.task.author.username}\n\n"
            f"Согласованная сумма договора: {contract.budget} руб.",
            reply_markup=contract_executor_keyboard(contract),
        )

        await cb.message.answer(
            "Ваш договор успешно подписан, приступайте к задаче, как сделаете задачу, нажмите по кнопке сдать работу. Ваша задача уже появилась в вашем windows-приложении как новая задача. Нажмите на запуск в приложении, когда начнете делать задачу.")
        await bot.send_message(
            offer.task.chat_id,
            f'Договор подписан {offer.task.title}'
        )
from datetime import datetime

import loader
from aiogram import Router, F, types, Bot
from bot.keyboards.task_offer_keyboards import task_offer_keyboard_for_author, task_offer_apply
from bot.keyboards.contract_keyboard import contract_executor_keyboard
from bot.states.task_offer_states import *
from db.crud import CommonCRUDOperations as crud
from db.models import Message, MessageContextType, MessageSourceType, MessageType, OfferStatusType, \
    TaskStatusType, Contract, User, ContractStatusType

r = Router()


@r.callback_query(F.data.startswith('make_offer'))
async def make_offer_handler(cb, state, db_session):
    context = 'chat' if cb.message.chat.type == 'group' else 'private'
    user = db_session.query(User).filter(User.telegram_id == cb.from_user.id, User.context == context).first()

    task_id = int(cb.data.replace('make_offer:', ''))
    offers = crud.get_offer_by_task_id(session=db_session, task_id=task_id)

    if not offers or offers.task.author.telegram_id != user.telegram_id:
        await state.update_data(task_id=task_id)
        await state.set_state(MakeOfferState.description)
        await cb.message.edit_reply_markup(None)
        await cb.message.answer('Напишите описание вашему отклику на проект')
    else:
        await cb.message.answer('Вы уже откликнулись')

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


@r.message(MakeOfferState.deadline)
async def get_deadline(msg: types.Message, state, db_session):
    context = 'chat' if msg.chat.type == 'group' else 'private'
    user = db_session.query(User).filter(User.telegram_id == msg.from_user.id, User.context == context).first()

    try:
        await state.update_data(deadline_days=int(msg.text))
    except ValueError:
        await msg.answer('Неправильный формат. Напишите целое число дней.')
    else:
        await msg.answer('Создаем и отправляем ваш отклик...')
        data = await state.get_data()
        offer = crud.create_offer(db_session, author_id=user.id, **data)

        pfp = await msg.from_user.get_profile_photos(limit=1)

        # Определение формата "день", "дня", "дней"
        if data["deadline_days"] % 10 == 1 and data["deadline_days"] % 100 != 11:
            days_word = "день"
        elif data["deadline_days"] % 10 in {2, 3, 4} and not (data["deadline_days"] % 100 in {12, 13, 14}):
            days_word = "дня"
        else:
            days_word = "дней"

        await msg.bot.send_message(
            offer.task.chat_id,
            f'<b>У вас новый отклик на задачу!</b>\n\n'
            f'<b>Название задачи</b>:  {offer.task.title}\n\n'
            f'<b>Описание задачи</b>: {data["description"]}\n\n'
            f'Исполнитель: {user.full_name} @{user.username}\n'
            f'Фото: {"есть" if pfp else "нет"}\n'
            f'Дата регистрации: {user.created_at}\n\n'
            f'<b>Срок</b>: {data["deadline_days"]} {days_word}\n'
            f'<b>Бюджет</b>: {data["budget"]} руб.\n\n'
            f'Отклики по данной задаче: {loader.URL}/offers?token={offer.task.author.token}&task_id={offer.task_id}\n\n'
            f'Отклик по всем задачам: <a href="{loader.URL}/offers?token={offer.task.author.token}">тут</a>\n'
            f'Все ваши задачи: <a href="{loader.URL}/tasks?token={offer.task.author.token}">тут</a>\n'
            f'API-документация: <a href="{loader.URL}/docs">тут</a>\n\n'
            f'Ваш токен: <code>{offer.task.author.token}</code>\n\n',
            reply_markup=task_offer_keyboard_for_author(offer),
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

        await cb.message.edit_text(from datetime import datetime

import loader
from aiogram import Router, F, types, Bot
from bot.keyboards.task_offer_keyboards import task_offer_keyboard_for_author, task_offer_apply
from bot.keyboards.contract_keyboard import contract_executor_keyboard
from bot.states.task_offer_states import *
from db.crud import CommonCRUDOperations as crud
from db.models import Message, MessageContextType, MessageSourceType, MessageType, OfferStatusType, \
    TaskStatusType, Contract, User, ContractStatusType

r = Router()


@r.callback_query(F.data.startswith('make_offer'))
async def make_offer_handler(cb, state, db_session):
    context = 'chat' if cb.message.chat.type == 'group' else 'private'
    user = db_session.query(User).filter(User.telegram_id == cb.from_user.id, User.context == context).first()

    task_id = int(cb.data.replace('make_offer:', ''))
    offers = crud.get_offer_by_task_id(session=db_session, task_id=task_id)

    if not offers or offers.task.author.telegram_id != user.telegram_id:
        await state.update_data(task_id=task_id)
        await state.set_state(MakeOfferState.description)
        await cb.message.edit_reply_markup(None)
        await cb.message.answer('Напишите описание вашему отклику на проект')
    else:
        await cb.message.answer('Вы уже откликнулись')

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


@r.message(MakeOfferState.deadline)
async def get_deadline(msg: types.Message, state, db_session):
    context = 'chat' if msg.chat.type == 'group' else 'private'
    user = db_session.query(User).filter(User.telegram_id == msg.from_user.id, User.context == context).first()

    try:
        await state.update_data(deadline_days=int(msg.text))
    except ValueError:
        await msg.answer('Неправильный формат. Напишите целое число дней.')
    else:
        await msg.answer('Создаем и отправляем ваш отклик...')
        data = await state.get_data()
        offer = crud.create_offer(db_session, author_id=user.id, **data)

        pfp = await msg.from_user.get_profile_photos(limit=1)

        # Определение формата "день", "дня", "дней"
        if data["deadline_days"] % 10 == 1 and data["deadline_days"] % 100 != 11:
            days_word = "день"
        elif data["deadline_days"] % 10 in {2, 3, 4} and not (data["deadline_days"] % 100 in {12, 13, 14}):
            days_word = "дня"
        else:
            days_word = "дней"

        await msg.bot.send_message(
            offer.task.chat_id,
            f'<b>У вас новый отклик на задачу!</b>\n\n'
            f'<b>Название задачи</b>:  {offer.task.title}\n\n'
            f'<b>Описание задачи</b>: {data["description"]}\n\n'
            f'Исполнитель: {user.full_name} @{user.username}\n'
            f'Фото: {"есть" if pfp else "нет"}\n'
            f'Дата регистрации: {user.created_at}\n\n'
            f'<b>Срок</b>: {data["deadline_days"]} {days_word}\n'
            f'<b>Бюджет</b>: {data["budget"]} руб.\n\n'
            f'Отклики по данной задаче: {loader.URL}/offers?token={offer.task.author.token}&task_id={offer.task_id}\n\n'
            f'Отклик по всем задачам: <a href="{loader.URL}/offers?token={offer.task.author.token}">тут</a>\n'
            f'Все ваши задачи: <a href="{loader.URL}/tasks?token={offer.task.author.token}">тут</a>\n'
            f'API-документация: <a href="{loader.URL}/docs">тут</a>\n\n'
            f'Ваш токен: <code>{offer.task.author.token}</code>\n\n',
            reply_markup=task_offer_keyboard_for_author(offer),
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

        await cb.message.edit_text(
            f"<b>Текущая задача</b>:  {contract.task.title}\n\n"
            f"<b>Описание задачи</b>:  {contract.task.description}\n\n"
            f"Заказчик: {contract.task.author.full_name} @{contract.task.author.username}\n\n"
            f"Согласованная сумма договора: {contract.budget} руб.",
            reply_markup=contract_executor_keyboard(contract),
        )

        await cb.message.answer(
            "Ваш договор успешно подписан, приступайте к задаче, как сделаете задачу, нажмите по кнопке сдать работу. Ваша задача уже появилась в вашем windows-приложении как новая задача. Нажмите на запуск в приложении, когда начнете делать задачу.")
        await bot.send_message(
            offer.task.chat_id,
            f'Договор подписан {offer.task.title}'
        )
            f"<b>Текущая задача</b>:  {contract.task.title}\n\n"
            f"<b>Описание задачи</b>:  {contract.task.description}\n\n"
            f"Заказчик: {contract.task.author.full_name} @{contract.task.author.username}\n\n"
            f"Согласованная сумма договора: {contract.budget} руб.",
            reply_markup=contract_executor_keyboard(contract),
        )

        await cb.message.answer(
            "Ваш договор успешно подписан, приступайте к задаче, как сделаете задачу, нажмите по кнопке сдать работу. Ваша задача уже появилась в вашем windows-приложении как новая задача. Нажмите на запуск в приложении, когда начнете делать задачу.")
        await bot.send_message(
            offer.task.chat_id,
            f'Договор подписан {offer.task.title}'
        )