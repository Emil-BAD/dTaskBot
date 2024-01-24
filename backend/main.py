import loader

from fastapi import FastAPI, Depends
from fastapi.middleware.cors import CORSMiddleware

from api.routers.tasks.routers import router as task_router
from api.routers.offers.routers import router as offer_router
from api.routers.users.routers import router as users_router
from api.routers.messages.routers import router as message_router
from api.middlewares import FetchUserMiddleware

app = FastAPI(openapi_tags=loader.FASTAPI_TAGS)
app.add_middleware(FetchUserMiddleware)
app.add_middleware(
    CORSMiddleware,
    allow_origins=['*'],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
# роутер по заказам
app.include_router(task_router, prefix='/api/v1/tasks')
# роутер по откликам
app.include_router(offer_router, prefix='/api/v1/offers')

app.include_router(users_router, prefix='/api/v1/users')

app.include_router(message_router, prefix='/api/v1/messages')
