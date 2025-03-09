from fastapi import APIRouter
from fastapi.responses import JSONResponse
# from sqlalchemy import and_, func, case
# from typing import List
# from db.database import SessionLocal
# from db.models import Task, TaskStatusType, Offer, OfferStatusType
# from .schemas import PublicTaskSchema

from api.routers.tasks.freelancer_tasks.routers import router as freelancer_tasks_router
from api.routers.tasks.client_tasks.routers import router as client_tasks_router

router = APIRouter(prefix='/tasks')

# готовый ответ в случае, если заказа не существует
task_not_found_response = JSONResponse({'error': 'Task with such id not found.'}, status_code=404)

# добавляем роутер событий
router.include_router(
    freelancer_tasks_router,
    prefix='/freelancer'
)
router.include_router(
    client_tasks_router,
    prefix='/client'
)

# @router.get('/available', response_model=List[PublicTaskSchema])
# async def get_available_tasks():
#     """
#     Get all available tasks that are accepting offers
#     """
#     session = SessionLocal()
#     try:
#         tasks = (
#             session.query(
#                 Task,
#                 func.count(Offer.id).label('offers_count'),
#                 func.count(
#                     case(
#                         (Offer.status == OfferStatusType.PENDING, 1)
#                     )
#                 ).label('pending_offers_count')
#             )
#             .outerjoin(Offer, Task.id == Offer.task_id)
#             .filter(
#                 and_(
#                     Task.status == TaskStatusType.ACCEPTSOFFERS,
#                     Task.archived == False
#                 )
#             )
#             .group_by(Task.id)
#             .all()
#         )
        
#         # Преобразуем результаты запроса в нужный формат
#         return [
#             {
#                 **{
#                     k: v for k, v in task[0].__dict__.items() 
#                     if not k.startswith('_')
#                 },
#                 'offers_count': task[1],
#                 'pending_offers_count': task[2]
#             }
#             for task in tasks
#         ]
#     finally:
#         session.close()
