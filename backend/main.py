from fastapi import FastAPI

app = FastAPI()


@app.get('/')
async def simple_get():
    return {'ok': 'API works'}
