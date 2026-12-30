from fastapi import APIRouter

from .routers import health
from .routers import investments
from .routers import bank
from .routers import categories
from .routers import mastery
from .routers import salary
from .routers import uploads

api_router = APIRouter()

api_router.include_router(health.router, tags=["health"])
api_router.include_router(investments.router, tags=["investments"])
api_router.include_router(bank.router, tags=["bank"])
api_router.include_router(categories.router, tags=["bank"])
api_router.include_router(mastery.router, tags=["mastery"])
api_router.include_router(salary.router, tags=["salary"])
api_router.include_router(uploads.router, tags=["uploads"])
