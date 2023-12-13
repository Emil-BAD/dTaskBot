from fastapi import FastAPI, Depends

from api.routers.tasks.routers import router as tasks_router
from api.middlewares import FetchUserMiddleware

app = FastAPI()
app.include_router(
    tasks_router,
    prefix='/tasks',
    responses={401: {'erorr': 'You have to provide your user token to use this endpoing.'}}
)
app.add_middleware(FetchUserMiddleware)


@app.get('/')
async def simple_get():
    return {'ok': 'API works'}
