from aiogram.fsm.state import State, StatesGroup


class CreateTaskState(StatesGroup):
    """
    Состояния для формы создания заказа
    Attributes:
        title (State): заголовок заказа
        description (State): описание заказа
        tags (State): теги заказа
        price (State): бюджет заказа
        deadline (State): срок заказа
        confirm (State): подтверждение заказа
        number_of_reminders (State): количество напоминаний для хардтаска
    """
    title = State()
    description = State()
    tags = State()
    price = State()
    deadline = State()
    number_of_reminders = State()
    lite_tags = State()
    confirm = State()
    private_content = State()


class CreateLiteTaskState(StatesGroup):
    lite_tags = State()
    confirm = State()