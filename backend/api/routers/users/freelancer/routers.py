from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse

from api.routers.users.freelancer.schemas import UpdateFreelancerBioSchema
from api.routers.users.freelancer.freelancer_tasks.routers import router as freelancer_tasks_router

router = APIRouter()


@router.post('/bio')
async def update_bio(request: Request, token: str, update_freelancer_bio: UpdateFreelancerBioSchema):
    """
    Изменить био
    \f
    :param request: запрос
    :param token: токен авторизации
    :param update_freelancer_bio: форма изменения био
    :return:
    """
    request.state.user.bio = update_freelancer_bio.new_bio
    request.state.session.commit()
    return JSONResponse({'ok': 'Your bio changed.'})

# вложение роутера по заказам фрилансера
router.include_router(freelancer_tasks_router, prefix='/tasks')
