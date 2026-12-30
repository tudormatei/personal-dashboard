from contextlib import asynccontextmanager
import os
from fastapi import FastAPI

from .constants.config import DB_PATH

from .repositories.health import init_health_tables
from .repositories.bank import init_bank_table
from .repositories.categories import init_category_tables
from .repositories.mastery import init_mastery_tables
from .repositories.salary import init_salary_tables
from .repositories.xtb import init_xtb_table
from .services.bank import recalculate_unified_balances
from .api.router import api_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    init_health_tables()
    init_bank_table()
    init_category_tables()
    init_mastery_tables()
    init_salary_tables()
    init_xtb_table()
    recalculate_unified_balances()
    yield


app = FastAPI(title="Personal Dashboard", lifespan=lifespan)

app.include_router(api_router, prefix="/api")
