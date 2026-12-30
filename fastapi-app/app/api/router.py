from fastapi import APIRouter, Depends

from app.api import auth, chunk, document, eval, kb
from app.api.deps import get_current_user

api_router = APIRouter()
api_router.include_router(auth.router)

protected = [kb.router, document.router, chunk.router, eval.router]
for r in protected:
    api_router.include_router(r, dependencies=[Depends(get_current_user)])
