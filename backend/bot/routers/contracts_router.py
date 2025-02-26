from html import escape
import pytz
from aiogram import Router, F, types
from aiogram.filters import Command
from datetime import datetime
from aiogram.fsm.context import FSMContext
from sqlalchemy.orm import Session

from bot.keyboards.contract_keyboard import (
    contract_executor_keyboard, 
    contract_customer_keyboard,
    contract_customer_comment_keyboard
)
from bot.states.contract_states import ContractStates, ContractComment
from bot.states.unban_states import UnbanState
from db.crud import CommonCRUDOperations as crud
from db.models import User, ContractStatusType, RaitingChangeDirection, TaskStatusType
from bot.constants.rating import (
    FINISH_WORK_RATING_INCREASE,
    FINISH_WORK_RATING_INCREASE_COMMENT
)
from bot.services.rating_services import RatingService
from bot.services.services_manager import service_manager
from bot.keyboards.unban_keyboards import (
    unban_contract_keyboard,
    myblocks_unban_contract_keyboard
)

r = Router()
user_services = service_manager.get_user_services()
scheduler_services = service_manager.get_scheduler_services()


@r.message(Command('contracts'))
async def active_contract(msg: types.Message, db_session: Session, user: User):
    """
    Команда управления контрактами, пока выдает только последний активный контракт.
    """
    contracts = crud.get_contracts_by_user_id(session=db_session, user_id=user.id)
    contracts_active_flags = False

    # Текущее время в Москве
    use_tz = pytz.timezone("Europe/Moscow")
    now = datetime.now(pytz.utc).astimezone(use_tz)

    for contract in contracts:
        if contract.status == ContractStatusType.ATWORK:
            contracts_active_flags = True

            if contract.deadline_at:
                time_left = datetime.strptime(str(contract.deadline_at), "%Y-%m-%d %H:%M:%S.%f").astimezone(tz=use_tz) - now
                days_left = time_left.days
                hours_left, remain_min = divmod(time_left.seconds, 3600)
                minutes_left, seconds_left = divmod(remain_min, 60)

                time_out = ".".join([
                    f"{days_left}дн" if days_left else "",
                    f"{hours_left:02}ч" if hours_left else "",
                    f"{minutes_left:02}м" if minutes_left else "00м",
                    f"{seconds_left:02}с" if seconds_left else "00с"
                ])
            else:
                time_out = "Не установлено."

            await msg.answer("\n".join([
                f"<b>Текущая задача</b>:  {contract.task.title}\n",
                f"<b>Описание задачи</b>:  {escape(contract.task.description) if contract.task.description else ''}\n",
                f"Заказчик: {contract.task.author.full_name} @{contract.task.author.username}\n",
                f"Согласованная сумма договора: {contract.budget} руб.\n",
                f"Осталось: {time_out}.\n",
                f"Комментарий исполнителя: {contract.comment_freelancer}" if contract.comment_freelancer else '',
            ]),
                reply_markup=contract_executor_keyboard(contract),
            )

    if not contracts_active_flags:
        await msg.answer('Нет активных задач.')


@r.callback_query(F.data.startswith('executor_contract_event:'))
async def executor_contract_callback(cb: types.CallbackQuery, db_session: Session, user: User, state):
    """
    Коллбэк хэндлер исполнителя, сдать контракт заказчику или отказаться от контракта.
    """
    contract_id = int(cb.data.split(':')[1])
    status = cb.data.split(':')[2]
    contract = crud.get_contract_by_id(session=db_session, contract_id=contract_id)
    await state.update_data(contract_id=contract_id)

    text_comment_freelancer = f"Комментарий исполнителя: {contract.comment_freelancer}" if contract.comment_freelancer else ""


    if status == "pass":
        if not text_comment_freelancer:
            await cb.message.answer(
                "Пожалуйста, сначала добавьте ссылку на Ваш MR нажав на кнопку 'Добавить комментарий'.")
            return
        await cb.message.edit_text(
            f"<b>Задача отправлена на проверку заказчику... Ожидайте</b>\n\n"
            f"<b>Название задачи</b>:  {escape(contract.task.title)}\n\n"
            f"<b>Описание задачи</b>:  {escape(contract.task.description) if contract.task.description else ''}\n\n"
            f"Исполнитель: {contract.freelancer.full_name} @{contract.freelancer.username}\n"
            f"Заказчик: {contract.task.author.full_name} @{contract.task.author.username}\n\n"
            f"Согласованная сумма договора: {contract.budget} руб.\n\n"
            f'{text_comment_freelancer}',
        )
        if user:
            db_session.refresh(user)
            if user.is_blocked:
                await user_services.block_user(user_id=user.id, block_time=7)
                block_time = await user_services.block_time(user_id=user.id)
                await cb.bot.send_message(
                    contract.freelancer.telegram_id,
                    f'Пожалуйста, не срывайте дедлайны на будущих задачах и берите в запас чуть больше времени при отклике.\n\n'
                    f'<b>До конца блокировки осталось: {block_time}</b>\nАпелляция: @natfullin'
                )

        # Сообщение заказчику
        await cb.bot.send_message(
            contract.task.author.telegram_id,
            f"<b>Задача выполнена</b>.\n\n"
            f"<b>Название задачи</b>:  {escape(contract.task.title)}\n\n"
            f"<b>Описание задачи</b>:  {escape(contract.task.description) if contract.task.description else ''}\n\n"
            f"Исполнитель: {contract.freelancer.full_name} @{contract.freelancer.username}\n"
            f"Заказчик: {contract.task.author.full_name} @{contract.task.author.username}\n\n"
            f"Согласованная сумма договора: {contract.budget} руб.\n\n"
            f'{text_comment_freelancer}',
            reply_markup=contract_customer_keyboard(contract),
        )
    if status == "cancel":
        await cb.bot.send_message(
            contract.task.author.telegram_id,
            f"<b>Исполнитель отклонил задачу</b>.\n\n"
            f"<b>Название задачи</b>:  {escape(contract.task.title)}\n"
            f"<b>Описание задачи</b>:  {escape(contract.task.description) if contract.task.description else ''}\n\n"
            f"Исполнитель: {contract.freelancer.full_name} @{contract.freelancer.username}\n"
            f"Заказчик: {contract.task.author.full_name} @{contract.task.author.username}\n\n"
            f"Согласованная сумма договора: {contract.budget} руб.\n\n"
            f'{text_comment_freelancer}',
        )


        await cb.message.edit_text(
            f"<b>Текущая задача</b>:  {escape(contract.task.title)}\n\n"
            f"<b>Описание задачи</b>:  {escape(contract.task.description) if contract.task.description else ''}\n\n"
            f"Заказчик: {contract.task.author.full_name} @{contract.task.author.username}\n\n"
            f"Согласованная сумма договора: {contract.budget} руб.\n\n"
            f"{text_comment_freelancer}",
        )


        contract.status = ContractStatusType.CANCELLED
        contract.cancelled_by_freelancer = True

        try:
            await scheduler_services.remove_job(contract_id=contract_id)
        except Exception as e:
            print(f'Не удалось удалить джоб {e}')

        db_session.commit()

    if status == 'comment':
        await state.set_state(ContractComment.comment)
        msg = await cb.message.answer('<b>Напишите ваш комментарий заказчику.</b>')
        await state.update_data(comment_msg_to_delete=msg.message_id)
        await cb.message.delete()



@r.message(ContractComment.comment)
async def executor_contract_handle_comment(msg, state, db_session):

    data = await state.get_data()

    contract = crud.get_contract_by_id(session=db_session, contract_id=data['contract_id'])

    comment_text = msg.text

    contract.comment_freelancer = comment_text

    db_session.commit()

    await msg.bot.delete_message(chat_id=msg.chat.id, message_id=data['comment_msg_to_delete'])
    await msg.bot.delete_message(chat_id=msg.chat.id, message_id=msg.message_id)
    await msg.bot.send_message(
        contract.freelancer.telegram_id,
        f"<b>Текущая задача</b>: {escape(contract.task.title)}\n\n"
        f"<b>Описание задачи</b>: {escape(contract.task.description) if contract.task.description else ''}\n\n"
        f"Заказчик: {contract.task.author.full_name} @{contract.task.author.username}\n\n"
        f"Согласованная сумма договора: {contract.budget} руб.\n\n"
        f'{f"Ваш комментарий: {contract.comment_freelancer}" if contract.comment_freelancer else ""}',
        reply_markup=contract_executor_keyboard(contract),
    )

    await state.clear()

# Новые обработчики для разблокировки
@r.callback_query(F.data.startswith('unban_event:'))
async def handle_unban_event(cb: types.CallbackQuery, db_session: Session):
    data = cb.data.split(':')
    user_id = int(data[1])
    action = data[2]

    if action == "unban":
        crud.unban_user_by_id(db_session, user_id=user_id)
        await cb.message.edit_text("✅ Пользователь успешно разблокирован")
        await cb.answer()
    elif action == "skip":
        await cb.message.edit_text("⏩ Действие пропущено")
        await cb.answer()
    
    db_session.commit()

@r.callback_query(F.data.startswith('myblocks_unban_event:'))
async def handle_myblocks_unban_event(call: types.CallbackQuery, db_session: Session):
    user_id = int(call.data.split(':')[1])
    crud.unban_user_by_id(db_session, user_id=user_id)
    await call.message.edit_text("✅ Пользователь успешно разблокирован")
    await call.answer()
    db_session.commit()


@r.callback_query(F.data.startswith('customer_contract_event:'))
async def customer_contract_callback(cb: types.CallbackQuery, state: FSMContext, db_session: Session):
    contract_id = int(cb.data.split(':')[1])
    status = cb.data.split(':')[2]
    contract = crud.get_contract_by_id(session=db_session, contract_id=contract_id)

    if status == "accept":
        time_for_work = datetime.now() - contract.work_started_at
        await cb.message.delete()
        await state.update_data(contract_id=contract_id)
        await cb.message.answer(
            f"Название задачи: {escape(contract.task.title)}\n"
            f"Вы приняли работу у: {contract.freelancer.full_name} @{contract.freelancer.username}\n"
            f"ID задачи: {contract.task.id}\n"
            f"Согласованная сумма договора: {contract.budget} руб.\n"
            f"Время на реализацию задачи (план): {contract.deadline_days} д.\n"
            f"Время на реализацию задачи (факт): {time_for_work.days*24 + time_for_work.seconds//3600} ч., "
            f"{time_for_work.seconds%3600//60} м.\n"
            f"Сорван дедлайн: {'Да' if contract.deadline_at<str(datetime.now()) else 'Нет'}\n"
            f"Комментарий исполнителя: {contract.comment_freelancer if contract.comment_freelancer else 'Нет'}"
        )

        await RatingService.user_rating_change(
            session=db_session,
            users_id=contract.client_id,
            change_direction=RaitingChangeDirection.PLUS,
            score=FINISH_WORK_RATING_INCREASE,
            comment=FINISH_WORK_RATING_INCREASE_COMMENT

        )

        user_data = crud.get_user_by_id(session=db_session, user_id=contract.freelancer_id)
        if user_data.is_blocked:
            # Отправляем клавиатуру для разблокировки
            msg = await cb.message.answer(
                text=f'Исполнитель: {contract.freelancer.full_name}\n'
                     'Был заблокирован за срыв дедлайна. Выберите действие:',
                reply_markup=unban_contract_keyboard(contract.freelancer.id)
            )
            await state.update_data(
                user_id=contract.freelancer.id,
                msg_id=msg.message_id
            )
            await state.set_state(UnbanState.unban_or_not)
        else:
            await cb.message.answer('Оцените работу от 0 до 10')
            await state.set_state(ContractStates.work_evaluate)


        contract.status = ContractStatusType.COMPLETED
        contract.task.status = TaskStatusType.COMPLETED
        contract.work_stopped_at = datetime.now()

        try:
            await scheduler_services.remove_job(contract_id=contract_id)
        except Exception as e:
            print(f'Не удалось удалить джоб {e}')

        db_session.commit()


    # Если заказчик вернул задачу, переключает клавиатуру
    if status == 'return':
        await cb.message.edit_text(
            f"<b>Задача выполнена</b>.\n\n"
            f"<b>Название задачи</b>:  {escape(contract.task.title)}\n\n"
            f"<b>Описание задачи</b>:  {escape(contract.task.description) if contract.task.description else ''}\n\n"
            f"Исполнитель: {contract.freelancer.full_name} @{contract.freelancer.username}\n"
            f"Заказчик: {contract.task.author.full_name} @{contract.task.author.username}\n\n"
            f"Согласованная сумма договора: {contract.budget} руб.\n\n"
            f"Комментарий исполнителя: {contract.comment_freelancer if contract.comment_freelancer else 'Нет'}",
            reply_markup=contract_customer_comment_keyboard(contract),
        )

    # Если заказчик оставляет комментарий
    if status == 'comment':
        await cb.message.delete()
        await state.update_data(contract_id=contract_id)
        await cb.message.answer('Сообщение комментария.')
        await state.set_state(ContractStates.contract_return_comment)

    # Если заказчик не оставляет комментарий
    if status == 'no_comment':
        await cb.message.delete()
        await cb.message.answer('Задача возвращена исполнителю...')
        await cb.bot.send_message(
            chat_id=contract.freelancer.telegram_id,
            text=
            f"<b>Заказчик вернул задачу</b>.\n\n"
            f"<b>Название задачи</b>:  {escape(contract.task.title)}\n\n"
            f"<b>Описание задачи</b>:  {escape(contract.task.description) if contract.task.description else ''}\n\n"
            f"Исполнитель: {contract.freelancer.full_name} @{contract.freelancer.username}\n"
            f"Заказчик: {contract.task.author.full_name} @{contract.task.author.username}\n\n"
            f"Согласованная сумма договора: {contract.budget} руб.\n\n"
            f'Комментарий заказчика: без комментариев.\n\n'
            f"Комментарий исполнителя: {contract.comment_freelancer if contract.comment_freelancer else 'Нет'}",
            reply_markup=contract_executor_keyboard(contract),
        )

# Обработчик для текстовых команд в состоянии UnbanState
@r.message(UnbanState.unban_or_not)
async def handle_unban_decision(msg: types.Message, state: FSMContext, db_session: Session):
    data = await state.get_data()
    user_id = data.get('user_id')
    
    if msg.text == "Разблокировать":
        await user_services.unban_user(user_id)
        await msg.answer("✅ Пользователь успешно разблокирован")
    else:
        await msg.answer("⏩ Действие пропущено")

    # Очистка состояния
    await msg.bot.delete_message(chat_id=msg.chat.id, message_id=data['msg_id'])
    await state.clear()

@r.message(ContractStates.work_evaluate)
async def contract_work_evaluate(msg, state: FSMContext, db_session: Session):
    """Стэйт получения оценки и отправки ответа исполнителю"""

    try:
        if 10 >= int(msg.text) >= 0:
            await state.update_data(evaluate=int(msg.text))
    except ValueError:
        return await msg.answer(
            'Неправильный формат. Число должно быть ЦЕЛЫМ, БЕЗ ПРОБЕЛОВ, ЗАПЯТЫХ И ТОЧЕК, от 0 до 10'
        )

    data = await state.get_data()

    contract_id = data.get('contract_id')
    evaluate = data.get("evaluate")
    contract = crud.get_contract_by_id(session=db_session, contract_id=contract_id)

    await msg.answer('Результат отправлен исполнителю.')
    await msg.bot.send_message(
        chat_id=contract.freelancer.telegram_id,
        text=
        f"<b>Заказчик принял задачу</b>.\n\n"
        f"<b>Название задачи</b>:  {escape(contract.task.title)}\n\n"
        f"<b>Описание задачи</b>:  {escape(contract.task.description) if contract.task.description else ''}\n\n"
        f"Исполнитель: {contract.freelancer.full_name} @{contract.freelancer.username}\n"
        f"Заказчик: {contract.task.author.full_name} @{contract.task.author.username}\n\n"
        f"Согласованная сумма договора: {contract.budget} руб.\n\n"
        f"Комментарий исполнителя: {contract.comment_freelancer if contract.comment_freelancer else 'Нет'}",
    )
    await RatingService.user_rating_change(
        session=db_session,
        users_id=contract.freelancer_id,
        change_direction=RaitingChangeDirection.PLUS,
        score=FINISH_WORK_RATING_INCREASE,
        comment=FINISH_WORK_RATING_INCREASE_COMMENT

    )


    contract.evaluate = evaluate

    db_session.commit()
    await state.clear()


@r.message(ContractStates.contract_return_comment)
async def contract_return_comment(msg: types.Message, state: FSMContext, db_session: Session):
    """Стэйт получения и отправки комментария заказчика"""

    await state.update_data(comment=msg.text)
    data = await state.get_data()

    contract_id = data.get('contract_id')
    contract = crud.get_contract_by_id(session=db_session, contract_id=contract_id)
    comment = data.get("comment")

    if comment:
        await msg.answer('Задача вернулась исполнителю.')
        await msg.bot.send_message(
            chat_id=contract.freelancer.telegram_id,
            text=
            f"<b>Заказчик вернул задачу</b>.\n\n"
            f"<b>Название задачи</b>:  {escape(contract.task.title)}\n"
            f"<b>Описание задачи</b>:  {escape(contract.task.description) if contract.task.description else ''}\n\n"
            f"Исполнитель: {contract.freelancer.full_name} @{contract.freelancer.username}\n"
            f"Заказчик: {contract.task.author.full_name} @{contract.task.author.username}\n\n"
            f"Согласованная сумма договора: {contract.budget} руб.\n\n"
            f"Комментарий исполнителя: {contract.comment_freelancer if contract.comment_freelancer else 'Нет'}\n\n"
            f'Комментарий заказчика: {comment}\n',
            reply_markup=contract_executor_keyboard(contract),
        )
    await state.clear()
