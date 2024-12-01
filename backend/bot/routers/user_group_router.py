from bot.keyboards.create_task_keyboards import *
from db.models import User, Task, RoleType, NotificationType

async def user_group_registration(event, db_session , group_user: User, owner, state):
    if not group_user or not group_user.is_registered:
        if not group_user:
            user = User(
                telegram_id=event.chat.id,
                username=event.chat.username,
                full_name=event.chat.title,
                is_registered=True,
                roles=[RoleType.CLIENT],
                owner_id=owner.telegram_id,
            )
            db_session.add(user)
            db_session.commit()
            await event.answer(
                "Группа успешно зарегистрирована.",
            )
            await state.clear()

