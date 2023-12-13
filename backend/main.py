from fastapi import FastAPI, Depends

from api.apps.tasks import task_app
from api.middlewares import FetchUserMiddleware

app = FastAPI()
app.mount(
    '/tasks',
    task_app
)
app.add_middleware(FetchUserMiddleware)


@app.get('/')
async def simple_get():
    return {'ok': 'API works'}
