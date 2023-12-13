from fastapi import FastAPI
from api.middlewares import FetchUserMiddleware
from .routers import router


task_app = FastAPI(
    title='Tasks',
    description='This section is for task methods of API.',
    summary='From this api you can get your tasks, archive your task, or update task parameters.',
    version='0.1'
)
task_app.include_router(
    router
)
