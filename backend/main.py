import loader

from fastapi import FastAPI, Depends

from api.routers.tasks.routers import router as task_router
from api.routers.offers.routers import router as offer_router
from api.middlewares import FetchUserMiddleware

app = FastAPI(openapi_tags=loader.FASTAPI_TAGS)
app.add_middleware(FetchUserMiddleware)
# роутер по заказам
app.include_router(task_router, prefix='/tasks', tags=['tasks'])
# роутер по откликам
app.include_router(offer_router, prefix='/offers', tags=['offers'])

