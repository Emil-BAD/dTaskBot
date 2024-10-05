from aiogram import Router, F, types
from aiogram.fsm.context import FSMContext
from sqlalchemy.orm.session import Session
from datetime import timedelta
from db.crud import CommonCRUDOperations as crud
from bot.keyboards.start_keyboards import *
from bot.states.start_states import *
from bot.routers.subscribe_router import set_subscription
from db.models import *

r = Router(name='start_router')


@r.message(F.text.startswith('/start'))
async def start_handler(msg: types.Message, state: FSMContext, db_session: Session, user: User):
    """
    Приветствие и запрос телефона номера для регистрации. Если юзер уже в системе, просто главное меню.
    Если юзер в системе, но не заполнил свои данные (is_registered = False), предлагаем заполнить.
    """
    if not user or not user.is_registered:
        await state.update_data(open_task=None)
        if not user:
            user = User(
                telegram_id=msg.from_user.id,
                username=msg.from_user.username,
                full_name=msg.from_user.full_name,
            )
            db_session.add(user)
        if 'ref' in msg.text:  # проверяем, есть ли в команде старт айди реферера
            try:
                ref_id = int(msg.text.replace('/start ref', ''))
                # проверяем, существует ли он в базе
                ref = db_session.query(User).filter(User.telegram_id == ref_id).first()
                # если существует, добавляем его айди в reff_telegram_id юзера и продлеваем ему бесплатный период
                if ref:
                    user.reff_telegram_id = ref.telegram_id
                    if ref.free_task_period:
                        ref.free_task_period = max(ref.free_task_period + timedelta(days=5),
                                                   datetime.now() + timedelta(days=5))
                    else:
                        ref.free_task_period = datetime.now() + timedelta(days=5)
            except ValueError:
                pass
        elif 'task' in msg.text:
            try:
                task_id = int(msg.text.replace('/start task', ''))
                task = db_session.query(Task).filter(Task.id == task_id).first()
                if task:
                    await state.update_data(open_task=task.id)
            except ValueError:
                pass
        # добавляем минимальные данные юзера в базу
        db_session.commit()
        # состояние в ожидании номера
        await state.set_state(Registration.phone)
        await msg.answer(
            'Добро пожаловать в Deadline bot! Для продолжения вам нужно зарегистрироваться.\n'
            'Для регистрации отправьте ваш номер телефона и геолокацию.',
            reply_markup=send_phone_number_keyboard()
        )
    else:
        if 'task' in msg.text:  # проверяем открывает ли пользователь ссылку заказа
            try:
                task_id = int(msg.text.replace('/start task', ''))
                task = db_session.query(Task).filter(Task.id == task_id).first()
                if task:
                    await msg.answer(
                        f"<b>Задача</b>:  {task.title}\n\n"
                        f"<b>Описание задачи</b>: {task.description}\n\n"
                        f"<b>Бюджет</b>: {str(task.budget_from) + ' - ' + str(task.budget_to) + 'руб.' if task.budget_from else 'по договору'}\n"
                        f"<b>Срок в днях</b>: {task.deadline_days}\n"
                        f"<b>ТегиL</b>: {', '.join(task.tags)}\n",
                        reply_markup=open_task(task),

                    )
                else:
                    await msg.answer('Вы уже откликнулись')
            except ValueError:
                pass
        else:
            await msg.answer('Главное меню')


@r.message(Registration.phone, F.contact)
async def get_phone(msg: types.Message, state: FSMContext, db_session: Session, user: User):
    """Получение номера телефона и запрос геолокации"""
    user.phone = msg.contact.phone_number
    db_session.commit()
    await state.set_state(Registration.location)
    await msg.answer('Ваш номер записан.', reply_markup=types.ReplyKeyboardRemove())
    await msg.answer('Теперь отправьте вашу геолокацию.', reply_markup=send_location_keyboard())


@r.message(Registration.phone)
async def handle_unselected_phone(msg: types.Message):
    """
    Обработчик сообщений, который отвечает пользователю сообщением о необходимости выбора варианта из предложенных кнопок,
    если пользователь пытается отправить сообщение, не выбрав вариант.
    """
    await msg.answer('Пожалуйста, отправьте ваш номер телефона, используя кнопку ниже.')


@r.message(Registration.location)
async def get_location(msg: types.Message, state: FSMContext, db_session: Session, user: User):
    """Получение геолокации и предложение выбрать роль"""
    user.location_latitude = msg.location.latitude
    user.location_longitude = msg.location.longitude
    db_session.commit()
    m = await msg.answer(text='.', reply_markup=types.ReplyKeyboardRemove())
    await m.delete()
    await state.set_state(Registration.role)
    await msg.answer(
        'Вы успешно зарегистрированы. Пожалуйста, выберите базовую информацию о себе:',
        reply_markup=choose_role_keyboard(user.roles)
    )


from aiogram import Router, F, types
from aiogram.fsm.context import FSMContext
from sqlalchemy.orm.session import Session
from datetime import timedelta
from db.crud import CommonCRUDOperations as crud
from bot.keyboards.start_keyboards import *
from bot.states.start_states import *
from bot.routers.subscribe_router import set_subscription
from db.models import *

r = Router(name='start_router')


@r.message(F.text.startswith('/start'))
async def start_handler(msg: types.Message, state: FSMContext, db_session: Session, user: User):
    """
    Приветствие и запрос телефона номера для регистрации. Если юзер уже в системе, просто главное меню.
    Если юзер в системе, но не заполнил свои данные (is_registered = False), предлагаем заполнить.
    """
    if not user or not user.is_registered:
        await state.update_data(open_task=None)
        if not user:
            user = User(
                telegram_id=msg.from_user.id,
                username=msg.from_user.username,
                full_name=msg.from_user.full_name,
            )
            db_session.add(user)
        if 'ref' in msg.text:  # проверяем, есть ли в команде старт айди реферера
            try:
                ref_id = int(msg.text.replace('/start ref', ''))
                # проверяем, существует ли он в базе
                ref = db_session.query(User).filter(User.telegram_id == ref_id).first()
                # если существует, добавляем его айди в reff_telegram_id юзера и продлеваем ему бесплатный период
                if ref:
                    user.reff_telegram_id = ref.telegram_id
                    if ref.free_task_period:
                        ref.free_task_period = max(ref.free_task_period + timedelta(days=5),
                                                   datetime.now() + timedelta(days=5))
                    else:
                        ref.free_task_period = datetime.now() + timedelta(days=5)
            except ValueError:
                pass
        elif 'task' in msg.text:
            try:
                task_id = int(msg.text.replace('/start task', ''))
                task = db_session.query(Task).filter(Task.id == task_id).first()
                if task:
                    await state.update_data(open_task=task.id)
            except ValueError:
                pass
        # добавляем минимальные данные юзера в базу
        db_session.commit()
        # состояние в ожидании номера
        await state.set_state(Registration.phone)
        await msg.answer(
            'Добро пожаловать в Deadline bot! Для продолжения вам нужно зарегистрироваться.\n'
            'Для регистрации отправьте ваш номер телефона и геолокацию.',
            reply_markup=send_phone_number_keyboard()
        )
    else:
        if 'task' in msg.text:  # проверяем открывает ли пользователь ссылку заказа
            try:
                task_id = int(msg.text.replace('/start task', ''))
                task = db_session.query(Task).filter(Task.id == task_id).first()
                if task:
                    await msg.answer(
                        f"<b>Задача</b>:  {task.title}\n\n"
                        f"<b>Описание задачи</b>: {task.description}\n\n"
                        f"<b>Бюджет</b>: {str(task.budget_from) + ' - ' + str(task.budget_to) + 'руб.' if task.budget_from else 'по договору'}\n"
                        f"<b>Срок в днях</b>: {task.deadline_days}\n"
                        f"<b>ТегиL</b>: {', '.join(task.tags)}\n",
                        reply_markup=open_task(task),

                    )
                else:
                    await msg.answer('Вы уже откликнулись')
            except ValueError:
                pass
        else:
            await msg.answer('Главное меню')


@r.message(Registration.phone, F.contact)
async def get_phone(msg: types.Message, state: FSMContext, db_session: Session, user: User):
    """Получение номера телефона и запрос геолокации"""
    user.phone = msg.contact.phone_number
    db_session.commit()
    await state.set_state(Registration.location)
    await msg.answer('Ваш номер записан.', reply_markup=types.ReplyKeyboardRemove())
    await msg.answer('Теперь отправьте вашу геолокацию.', reply_markup=send_location_keyboard())


@r.message(Registration.phone)
async def handle_unselected_phone(msg: types.Message):
    """
    Обработчик сообщений, который отвечает пользователю сообщением о необходимости выбора варианта из предложенных кнопок,
    если пользователь пытается отправить сообщение, не выбрав вариант.
    """
    await msg.answer('Пожалуйста, отправьте ваш номер телефона, используя кнопку ниже.')


@r.message(Registration.location)
async def get_location(msg: types.Message, state: FSMContext, db_session: Session, user: User):
    """Получение геолокации и предложение выбрать роль"""
    user.location_latitude = msg.location.latitude
    user.location_longitude = msg.location.longitude
    db_session.commit()
    m = await msg.answer(text='.', reply_markup=types.ReplyKeyboardRemove())
    await m.delete()
    await state.set_state(Registration.role)
    await msg.answer(
        'Вы успешно зарегистрированы. Пожалуйста, выберите базовую информацию о себе:',
        reply_markup=choose_role_keyboard(user.roles)
    )


@r.message(Registration.location)
async def handle_unselected_location(msg: types.Message):
    """
    Обработчик сообщений, который отвечает пользователю сообщением о необходимости выбора варианта из предложенных кнопок,
    если пользователь пытается отправить сообщение, не выбрав вариант.
    """
    await msg.answer('Пожалуйста, отправьте вашу геолокацию, используя кнопку ниже.')


@r.callback_query(Registration.role)
async def get_role(cb: types.CallbackQuery, state: FSMContext, db_session: Session, user: User):
    """Выбор ролей. Если нажали далее, переходим далее (выбор страны).
    Если нажали другую кнопку, значит выбрали роль или отменили выбор"""
    if cb.data == 'next':
        if not user.roles:
            await cb.answer('⚠️Выберите хотя бы одну роль')
            return
        await state.set_state(Registration.country)
        await cb.message.edit_text(
            'Вы из России?',
            reply_markup=choose_country()
        )
    else:
        if RoleType[cb.data] in user.roles:
            user.roles.remove(RoleType[cb.data])
        else:
            user.roles.append(RoleType[cb.data])
        db_session.commit()
        await cb.message.edit_reply_markup(reply_markup=choose_role_keyboard(user.roles))

    # Удаляем клавиатуру после выбора
    await cb.message.edit_reply_markup(reply_markup=None)


@r.callback_query(Registration.country)
async def get_country(cb: types.CallbackQuery, state: FSMContext, db_session: Session, user: User):
    """Получение страны (из РФ или нет), предложение выбрать юр статус"""
    user.country = CountryType[cb.data]
    db_session.commit()
    await state.set_state(Registration.juridical_type)
    await cb.message.edit_text(
        'Выберите свой юридический статус:',
        reply_markup=choose_juridical_type()
    )

    # Удаляем клавиатуру после выбора
    await cb.message.edit_reply_markup(reply_markup=None)


@r.callback_query(Registration.juridical_type)
async def get_juridical_type(cb: types.CallbackQuery, state: FSMContext, db_session: Session, user: User):
    """Получение юр.статуса и выбор среди оплат. Так же как и при выборе ролей"""
    user.juridical_type = JuridicalType[cb.data]
    db_session.commit()
    await state.set_state(Registration.payment_types)
    await cb.message.edit_text(
        'Какие виды оплат вам доступны?',
        reply_markup=choose_payment_types(user.payment_types)
    )

    # Удаляем клавиатуру после выбора
    await cb.message.edit_reply_markup(reply_markup=None)


@r.callback_query(Registration.payment_types)
async def get_payments(cb: types.CallbackQuery, state: FSMContext, db_session: Session, user: User):
    """Закрепление способов оплаты и предложение выбрать проф. уровень"""
    if cb.data == 'next':
        if not user.payment_types:
            await cb.answer('⚠️Выберите хотя бы один способ оплаты')
            return
        await state.set_state(Registration.prof_level)
        await cb.message.edit_text(
            'Ваш уровень компетенций по вашему мнению?',
            reply_markup=choose_prof_level()
        )
    else:
        if PaymentType[cb.data] in user.payment_types:
            user.payment_types.remove(PaymentType[cb.data])
        else:
            user.payment_types.append(PaymentType[cb.data])
        db_session.commit()
        await cb.message.edit_reply_markup(reply_markup=choose_payment_types(user.payment_types))

    # Удаляем клавиатуру после выбора
    await cb.message.edit_reply_markup(reply_markup=None)


@r.callback_query(Registration.prof_level)
async def get_prof_level(cb: types.CallbackQuery, state: FSMContext, db_session: Session, user: User):
    """Получение проф. уровня и предложение отправить список навыков"""
    user.prof_level = ProfessionalLevelType[cb.data]
    db_session.commit()
    await state.set_state(Registration.skills)
    await cb.message.edit_text('А теперь пришлите через запятую навыки, которыми вы владеете👇', reply_markup=None)


@r.message(Registration.skills)
async def get_skills(msg: types.Message, state: FSMContext, db_session: Session, user: User):
    """Получение списка навыков и предложение дать описание"""
    skills = [skill.replace(' ', '') for skill in msg.text.split(',')]
    user.skills = skills
    db_session.commit()
    await state.set_state(Registration.bio)
    await msg.answer('Пришлите описание о себе из любого сервиса или напишите с нуля👇')


@r.message(Registration.bio)
async def get_bio(msg: types.Message, state: FSMContext, db_session: Session, user: User):
    """Получение описания и предложение выбрать тип уведомлений"""
    user.bio = msg.text
    db_session.commit()
    await state.set_state(Registration.notifications)
    await msg.answer(
        'Готово. Выберите оповещения, которые будут приходить из системы:',
        reply_markup=choose_notification_type(user.notification_types)
    )


async def new_user_notification(bot, user):
    """
    Уведомление админов о новом пользователе
    :param bot: инстанс бота
    :param user: пользователь
    """
    for admin in loader.ADMINS:
        await bot.send_message(
            admin,
            f'Новый пользователь в базе: <b>{user.full_name}</b>\n'
            f'Адрес: <b>{user.username}</b>\n'
            f'ID Telegram: <b>{user.telegram_id}</b>\n'
            f'ID в базе: <b>{user.id}</b>\n'
            f'Краткое описание: <i>{user.bio}</i>'
        )


@r.callback_query(Registration.notifications)
async def get_notifications(cb, state, db_session, user):
    """Получение типов уведомлений (такой же множественный выбор как при выборе ролей и оплат).
    Последний этап регистрации после которого уже функционал бота"""
    if cb.data == 'next':
        if not user.notification_types:
            await cb.answer('⚠️Выберите хотя бы один способ оплаты')
            return
        await cb.message.delete()
        if user.is_registered:
            # если пользователь не новичок а просто перезаполняет профиль
            await cb.bot.send_message(cb.from_user.id, 'Ваш профиль успешно заполнен.')
        else:
            # если новичок, отмечаем что уже зареган
            user.is_registered = True
            user.registered_at = datetime.now()
            db_session.commit()
            data = await state.get_data()
            if data['open_task']:
                task = db_session.query(Task).get(data['open_task'])
                message_text = f"<b>Заказ:</b> {task.title}\n\n" \
                               f"<b>Разместил:</b> {task.author.full_name + (' @' + task.author.username if task.author.username else '')}\n" \
                               f"<b>Описание:</b> {task.description}\n" \
                               f"<b>Бюджета:</b> {str(task.budget_from) + ' - ' + str(task.budget_to) + '₽' if task.budget_from else 'по договору'}\n" \
                               f"<b>Срок в днях:</b> {task.deadline_days}\n" \
                               f"<b>Теги</b>: {', '.join(task.tags)}"
                await cb.bot.send_message(cb.from_user.id, message_text, reply_markup=open_task(task))

            if RoleType.FREELANCER in user.roles:
                await state.clear()
                await set_subscription(cb, state)
            else:
                await state.clear()
                await cb.bot.send_message(
                    cb.from_user.id,
                    'Для создания нового заказа отправьте команду /newtask'
                )
            await new_user_notification(cb.bot, user)
    else:
        if NotificationType[cb.data] in user.notification_types:
            user.notification_types.remove(NotificationType[cb.data])
        else:
            user.notification_types.append(NotificationType[cb.data])
        db_session.commit()
        await cb.message.edit_reply_markup(reply_markup=choose_notification_type(user.notification_types))

    # Удаляем клавиатуру после выбора
    await cb.message.edit_reply_markup(reply_markup=None)


@r.message(Registration.role)
@r.message(Registration.country)
@r.message(Registration.juridical_type)
@r.message(Registration.payment_types)
@r.message(Registration.prof_level)
@r.message(Registration.notifications)
async def handle_unselected_message(msg: types.Message):
    """
    Обработчик сообщений, который отвечает пользователю сообщением о необходимости выбора варианта из предложенных кнопок,
    если пользователь пытается отправить сообщение, не выбрав вариант.
    """
    await msg.answer('Пожалуйста, выберите вариант из предложенных кнопок.')


@r.message(Registration.role)
@r.message(Registration.country)
@r.message(Registration.juridical_type)
@r.message(Registration.payment_types)
@r.message(Registration.prof_level)
@r.message(Registration.notifications)
async def handle_unselected_message(msg: types.Message):
    """
    Обработчик сообщений, который отвечает пользователю сообщением о необходимости выбора варианта из предложенных кнопок,
    если пользователь пытается отправить сообщение, не выбрав вариант.
    """
    await msg.answer('Пожалуйста, выберите вариант из предложенных кнопок.')