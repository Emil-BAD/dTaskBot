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
    """
    title = State()
    description = State()
    tags = State()
    price = State()
    deadline = State()
    confirm = State()
