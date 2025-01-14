from datetime import datetime, timedelta
from html import escape

import loader
from aiogram import Router, F, types, Bot
from bot.keyboards.task_offer_keyboards import task_offer_keyboard_for_author, task_offer_apply, task_offer_keyboard_for_freelancer
from bot.keyboards.contract_keyboard import contract_executor_keyboard
from bot.states.task_offer_states import *
from db.crud import CommonCRUDOperations as crud
from db.models import Message, MessageContextType, MessageSourceType, MessageType, OfferStatusType, \
    TaskStatusType, Contract, User, ContractStatusType, CountryType, PaymentType, JuridicalType

from bot.services.services_manager import service_manager

user_services = service_manager.get_user_services()
deadline_services = service_manager.get_deadline_services()
r = Router()

@r.callback_query(F.data.startswith('make_offer'))
async def make_offer_handler(cb, state, db_session, user):
    await state.clear()

    task_id = int(cb.data.replace('make_offer:', ''))
    offers = crud.get_offer_by_task_id(session=db_session, task_id=task_id)

    await user_services.unblock_user(user_id=user.id)
    if not user.is_blocked:
        await cb.message.answer('<b>За срыв сроков:</b>\n'
                                'Вам будут заблокированы отклики до сдачи текущей задачи.\n'
                                'После сдачи вы будете заблокированы еще на 7 дней.')

    if user:
        db_session.refresh(user)
        if user.is_blocked:
            block_time = await user_services.block_time(user_id=user.id)
            if user.banned_until:
                return await cb.message.answer(
                    f'Пожалуйста, не срывайте дедлайны на будущих задачах и берите в запас чуть больше времени при отклике.\n\n'
                    f'<b>До конца блокировки осталось: {block_time}</b>\nАпелляция: @natfullin')
            else:
                return await cb.message.answer(
                    f'Вы были заблокированы и не можете больше откликаться пока не сдадите текущую задачу.\n\nАпелляция: @natfullin')
    if not offers or offers.author.telegram_id != user.telegram_id:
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

        # проверяем на автоприем откликов
        if offer.task.all_auto_responses:
            await state.clear()
            return await msg.answer('Ваш отклик будет принят автоматически.',
                             reply_markup=task_offer_keyboard_for_freelancer(offer))


        if offer.task.auto_responses:
            auto_resp = offer.task.auto_responses[0]
            count_contracts = len([c for c in offer.task.contracts])
            if count_contracts < auto_resp.qty_freelancers \
                and auto_resp.budget_from <= offer.budget <= auto_resp.budget_to \
                and auto_resp.deadline_days >= offer.deadline_days:
                await state.clear()
                return await msg.answer('Ваш отклик будет принят автоматически.',
                                 reply_markup=task_offer_keyboard_for_freelancer(offer))

            else:
                await state.clear()
                return await msg.answer('Ваш отклик не подходит под условия задачи.')


        pfp = await msg.from_user.get_profile_photos(limit=1)

        # Определение формата "день", "дня", "дней"
        if data["deadline_days"] % 10 == 1 and data["deadline_days"] % 100 != 11:
            days_word = "день"
        elif data["deadline_days"] % 10 in {2, 3, 4} and not (data["deadline_days"] % 100 in {12, 13, 14}):
            days_word = "дня"
        else:
            days_word = "дней"


        user_country = user.country if user.country else ''
        location = (
            f"Россия" if user_country == CountryType.RUSSIA.value else "Другое"
        ) if user_country else ''

        user_payment_types = user.payment_types if user.payment_types else []

        payment_types = ', '.join(
            [
                "Сбербанк" if pt == PaymentType.SBER.value else ''
                "Самозанятый" if pt == PaymentType.SELF_EMPLOYED.value else ''
                "Криптовалюта" if pt == PaymentType.CRYPTO.value else ''
                "Безналичный расчет" if pt == PaymentType.NONCASH.value else ''
                for pt in user_payment_types
            ]
        ).strip(', ')

        user_juridical_type = user.juridical_type if user.juridical_type else []
        juridical_type = ', '.join(
            [
                'Индивидуальный предприниматель' if user_juridical_type == JuridicalType.IP.value else ''
                'Самозанятый' if user_juridical_type == JuridicalType.SELF_EMPLOYED.value else ''
                'ООО' if user_juridical_type == JuridicalType.OOO.value else ''
                'Физическое лицо' if user_juridical_type == JuridicalType.PHYSICAL.value else ''
            ]

        ).strip(', ')

        await msg.bot.send_message(
            offer.task.author.telegram_id,
            f'<b>У вас новый отклик на задачу!</b>\n\n'
            f'<b>Название задачи</b>:  {escape(offer.task.title)}\n\n'
            f'<b>Описание задачи</b>: {escape(data["description"])}\n\n'
            f'<b>Исполнитель</b>: {user.full_name} @{user.username}\n'
            f'<b>Фото</b>: {"есть" if pfp else "нет"}\n'
            f'<b>Локация</b>: {location}\n'
            f'<b>Тип оплаты</b>: {payment_types or "Тип оплаты не указан"}\n'
            f'<b>Тип лица</b>: {juridical_type or "Тип лица не указан"}\n'
            f'<b>Количество договоров</b>: {crud.get_contract_count_by_user_id(db_session, user.id)}\n'
            f'<b>Количество откликов</b>: {crud.get_offer_count_by_user_id(db_session, user.id)}\n'
            f'<b>Сделал задач для вас</b>: {crud.get_contract_count_by_user_and_client(db_session, user.id, offer.task.author_id)}\n'
            f'<b>Сделал задач для вас на сумму</b>: {crud.get_contract_sum_by_user_and_client(db_session, user.id, offer.task.author_id)}\n\n'
            f'Дата регистрации: {user.created_at.strftime("%d.%m.%Y")}\n\n'
            f'<b>Срок</b>: {data["deadline_days"]} {days_word}\n'
            f'<b>Бюджет</b>: {data["budget"]} руб.\n\n'
            f'Статистика:\n'
            f'{offer.task.emoji_status}\n\n'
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
        f"{escape(offer.description)}\n"
        f"На заказ:\n"
        f"{escape(offer.task.title)}\n"
        f"От заказчика:\n"
        f"{offer.task.author.full_name}\n"
        f"Создан новый договор!\n\n"
        f"Согласованная сумма договора. {data['budget']}руб.",
        reply_markup=task_offer_apply(offer)
    )
    await msg.answer("Отправлено исполнителю!")
    await state.clear()


@r.callback_query(F.data.startswith('finish_apply_offer:'))
async def apply_offer_handler(cb, db_session, user, bot):
    offer_id = int(cb.data.split(':')[1])
    status = cb.data.split(':')[2]
    if status == "apply" or status == "fast":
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
            deadline_at=datetime.now() + timedelta(days=offer.deadline_days),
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

        await deadline_services.set_deadline(
            contract_id=contract.id,
            task_name='contract',
            deadline_date=contract.deadline_at,
            method_name='trigger_deadline_actions'
        )

        if offer.task.number_of_reminders and offer.task.number_of_reminders > 0:
            await deadline_services.set_deadline_notification(contract_id=contract.id, task_id= offer.task.id, task_name='notification', method_name='deadline_notification_message')

        if status == "fast":
                await bot.edit_message_reply_markup(
                    chat_id=cb.message.chat.id,
                    message_id=cb.message.message_id,
                    reply_markup=None
                )
                if offer.task.is_hard:
                    await bot.send_message(
                        contract.freelancer.telegram_id,
                        f"<b>Текущая задача</b>: {escape(contract.task.title)}\n\n"
                        f"<b>Описание задачи</b>: {escape(contract.task.description)}\n\n"
                        f"Заказчик: {contract.task.author.full_name} @{contract.task.author.username}\n\n"
                        f"Согласованная сумма договора: {contract.budget} руб.",
                        reply_markup=contract_executor_keyboard(contract),
                    )
                    await bot.send_message(
                        contract.freelancer.telegram_id,
                        f"<b>Приватный контент</b>: {offer.task.private_content}\n\n"
                    )
                else:
                    await bot.send_message(
                        contract.freelancer.telegram_id,
                        f"<b>Текущая задача</b>: {escape(contract.task.title)}\n\n"
                        f"<b>Описание задачи</b>: {escape(contract.task.description)}\n\n"
                        f"Заказчик: {contract.task.author.full_name} @{contract.task.author.username}\n\n"
                        f"Согласованная сумма договора: {contract.budget} руб.",
                        reply_markup=contract_executor_keyboard(contract),
                    )
                await bot.send_message(
                    contract.freelancer.telegram_id,
                    "Ваш договор успешно подписан, приступайте к задаче, как сделаете задачу, нажмите по кнопке сдать работу. Ваша задача уже появилась в вашем windows-приложении как новая задача. Нажмите на запуск в приложении, когда начнете делать задачу.")
                await bot.send_message(
                    offer.task.author.telegram_id,
                    f'<b>Договор подписан</b>: {offer.task.title}\n'
                    f'<b>Исполнитель:</b> {contract.freelancer.full_name} @{contract.freelancer.username}'
                )
        else:
            if offer.task.is_hard:
                await cb.message.edit_text(
                    f"<b>Текущая задача</b>: {escape(contract.task.title)}\n\n"
                    f"<b>Описание задачи</b>: {escape(contract.task.description)}\n\n"
                    f"Заказчик: {contract.task.author.full_name} @{contract.task.author.username}\n\n"
                    f"Согласованная сумма договора: {contract.budget} руб.",
                    reply_markup=contract_executor_keyboard(contract),
                )
                await bot.send_message(
                    contract.freelancer.telegram_id,
                    f"<b>Приватный контент</b>: {offer.task.private_content}\n\n"
                )
            else:
                await cb.message.edit_text(
                    f"<b>Текущая задача</b>: {escape(contract.task.title)}\n\n"
                    f"<b>Описание задачи</b>: {escape(contract.task.description)}\n\n"
                    f"Заказчик: {contract.task.author.full_name} @{contract.task.author.username}\n\n"
                    f"Согласованная сумма договора: {contract.budget} руб.",
                    reply_markup=contract_executor_keyboard(contract),
                )

            await cb.message.answer(
                "Ваш договор успешно подписан, приступайте к задаче, как сделаете задачу, нажмите по кнопке сдать работу. Ваша задача уже появилась в вашем windows-приложении как новая задача. Нажмите на запуск в приложении, когда начнете делать задачу.")
            await bot.send_message(
                offer.task.author.telegram_id,
                f'<b>Договор подписан</b>: {offer.task.title}\n'
                f'<b>Исполнитель:</b> {contract.freelancer.full_name} @{contract.freelancer.username}'
            )