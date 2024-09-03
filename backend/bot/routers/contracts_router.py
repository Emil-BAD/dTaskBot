from aiogram import Router, F, types
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from bot.keyboards.contract_keyboard import contract_executor_keyboard, contract_customer_keyboard, \
    contract_customer_comment_keyboard
from bot.states.contract_states import *
from db.crud import CommonCRUDOperations as crud
from db.models import User, ContractStatusType
from sqlalchemy.orm import Session

r = Router()

# TODO запретить подписание одного и того же договора несколько раз

@r.message(Command('contracts'))
async def active_contract(msg: types.Message, db_session: Session, user: User):
    """
    Команда управления контрактами, пока выдает только последний активный контракт.
    """
    contracts = crud.get_contracts_by_user_id(session=db_session, user_id=user.id)
    contracts_active_flags = False
    for contract in contracts:
        if contract.status == ContractStatusType.ATWORK:
            contracts_active_flags = True
            await msg.answer(
                f"*Текущая задача*:  {contract.task.title}\n\n"
                f"*Описание задачи*:  {contract.task.description}\n"
                f'\n'
                f"Заказчик: {contract.task.author.full_name} @{contract.task.author.username}\n"
                f'\n'
                f"Согласованная сумма договора: {contract.budget} руб.",
                reply_markup=contract_executor_keyboard(contract),
                parse_mode='Markdown',
            )
    if not contracts_active_flags:
        await msg.answer('Нет активных задач.')


@r.callback_query(F.data.startswith('executor_contract_event:'))
async def executor_contract_callback(cb: types.CallbackQuery, db_session: Session):
    """
    Коллбэк хэндлер исполнителя, сдать контракт заказчику или отказаться от контракта.
    """
    contract_id = int(cb.data.split(':')[1])
    status = cb.data.split(':')[2]
    contract = crud.get_contract_by_id(session=db_session, contract_id=contract_id)

    if status == "pass":
        await cb.message.edit_text(
            f"*Задача отправлена на проверку заказчику... Ожидайте*\n"
            f'\n'
            f"*Название задачи*:  {contract.task.title}\n\n"
            f"*Описание задачи*:  {contract.task.description}\n"
            f'\n'
            f"Исполнитель: {contract.freelancer.full_name} @{contract.freelancer.username}\n"
            f"Заказчик: {contract.task.author.full_name} @{contract.task.author.username}\n"
            f'\n'
            f"Согласованная сумма договора: {contract.budget} руб.",
            parse_mode='Markdown',
        )

        # Сообщение заказчику
        await cb.bot.send_message(
            contract.task.chat_id,
            f"*Задача выполнена*.\n"
            f'\n'
            f"*Название задачи*:  {contract.task.title}\n\n"
            f"*Описание задачи*:  {contract.task.description}\n"
            f'\n'
            f"Исполнитель: {contract.freelancer.full_name} @{contract.freelancer.username}\n"
            f"Заказчик: {contract.task.author.full_name} @{contract.task.author.username}\n"
            f'\n'
            f"Согласованная сумма договора: {contract.budget} руб.",
            reply_markup=contract_customer_keyboard(contract),
            parse_mode='Markdown'
        )
    if status == "cancel":
        await cb.bot.send_message(
            contract.task.chat_id,
            f"*Исполнитель отклонил задачу*.\n"
            f'\n'
            f"*Название задачи*:  {contract.task.title}\n"
            f"*Описание задачи*:  {contract.task.description}\n"
            f'\n'
            f"Исполнитель: {contract.freelancer.full_name} @{contract.freelancer.username}\n"
            f"Заказчик: {contract.task.author.full_name} @{contract.task.author.username}\n"
            f'\n'
            f"Согласованная сумма договора:  {contract.budget} руб.",
            parse_mode='Markdown'
        )
        contract.status = ContractStatusType.CANCELLED
        db_session.commit()


@r.callback_query(F.data.startswith('customer_contract_event:'))
async def customer_contract_callback(cb: types.CallbackQuery, state: FSMContext, db_session: Session):
    """
    Коллбэк хэндлер заказчика, принять работу по контракту или отправить на доработку исполнителю.
    """
    contract_id = int(cb.data.split(':')[1])
    status = cb.data.split(':')[2]
    contract = crud.get_contract_by_id(session=db_session, contract_id=contract_id)

    # Если заказчик принял задачу, запускает стэйт оценки
    if status == "accept":
        await cb.message.delete()
        await state.update_data(contract_id=contract_id)
        await cb.message.answer('Оцените работу от 0 до 10')
        await state.set_state(ContractStates.work_evaluate)

    # Если заказчик вернул задачу, переключает клавиатуру
    if status == 'return':
        await cb.message.edit_text(
            f"*Задача выполнена*.\n"
            f'\n'
            f"*Название задачи*:  {contract.task.title}\n\n"
            f"*Описание задачи*:  {contract.task.description}\n"
            f'\n'
            f"Исполнитель: {contract.freelancer.full_name} @{contract.freelancer.username}\n"
            f"Заказчик: {contract.task.author.full_name} @{contract.task.author.username}\n"
            f'\n'
            f"Согласованная сумма договора: {contract.budget} руб.",
            reply_markup=contract_customer_comment_keyboard(contract),
            parse_mode='Markdown'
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
            chat_id=contract.task.freelancer.telegram_id,
            text=
            f"*Заказчик вернул задачу*.\n"
            f'\n'
            f"*Название задачи*:  {contract.task.title}\n\n"
            f"*Описание задачи*:  {contract.task.description}\n"
            f'\n'
            f"Исполнитель: {contract.freelancer.full_name} @{contract.freelancer.username}\n"
            f"Заказчик: {contract.task.author.full_name} @{contract.task.author.username}\n"
            f'\n'
            f"Согласованная сумма договора: {contract.budget} руб."
            f'\n'
            f'Комментарий заказчика: без комментариев.\n',
            reply_markup=contract_executor_keyboard(contract),
            parse_mode='Markdown'
        )

@r.message(ContractStates.work_evaluate)
async def contract_work_evaluate(msg, state: FSMContext, db_session: Session):
    """Стэйт получения оценки и отправки ответа исполнителю"""

    try:
        if 10 >= int(msg.text) >= 0:
            await state.update_data(evaluate=int(msg.text))
    except ValueError:
        return await msg.answer(
            'Неправильный формат. Число должно быть ЦЕЛЫМ, БЕЗ ПРОБЕЛОВ, ЗАПЯТЫХ И ТОЧЕК, от 0 до 10')

    data = await state.get_data()

    contract_id = data.get('contract_id')
    evaluate = data.get("evaluate")
    contract = crud.get_contract_by_id(session=db_session, contract_id=contract_id)

    await msg.answer('Результат отправлен исполнителю.')
    await msg.bot.send_message(
        chat_id=contract.task.freelancer.telegram_id,
        text=
        f"*Заказчик принял задачу*.\n"
        f'\n'
        f"*Название задачи*:  {contract.task.title}\n\n"
        f"*Описание задачи*:  {contract.task.description}\n"
        f'\n'
        f"Исполнитель: {contract.freelancer.full_name} @{contract.freelancer.username}\n"
        f"Заказчик: {contract.task.author.full_name} @{contract.task.author.username}\n"
        f'\n'
        f"Согласованная сумма договора: {contract.budget} руб.",
        parse_mode='Markdown'
    )

    contract.status = ContractStatusType.COMPLETED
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
            chat_id=contract.task.freelancer.telegram_id,
            text=
            f"*Заказчик вернул задачу*.\n"
            f'\n'
            f"*Название задачи*:  {contract.task.title}\n"
            f"*Описание задачи*:  {contract.task.description}\n"
            f'\n'
            f"Исполнитель: {contract.freelancer.full_name} @{contract.freelancer.username}\n"
            f"Заказчик: {contract.task.author.full_name} @{contract.task.author.username}\n"
            f'\n'
            f"Согласованная сумма договора: {contract.budget} руб."
            f'\n'
            f'Комментарий заказчика: {comment}\n',
            reply_markup=contract_executor_keyboard(contract),
            parse_mode='Markdown'
        )
    await state.clear()
