from starlette.requests import Request
from starlette.middleware.base import BaseHTTPMiddleware
from fastapi.responses import JSONResponse

from db.models import User
from db.database import SessionLocal


class FetchUserMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        session = SessionLocal()
        token = request.query_params.get('token')
        try:
            user = session.query(User).filter(User.token == token).first()
        except:
            user = None
        if not user:
            return JSONResponse({'error': 'You have to pass token to access this app.'}, status_code=401)
        request.state.user = user
        request.state.session = session
        return await call_next(request)
