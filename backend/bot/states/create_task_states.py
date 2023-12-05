from aiogram.fsm.state import State, StatesGroup


class CreateTaskState(StatesGroup):
    title = State()
    description = State()
    tags = State()
    price = State()
    deadline = State()
    confirm = State()
