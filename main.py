from contextlib import asynccontextmanager

from fastapi import FastAPI, status

from app import routers as r
from app.core import get_settings
from app.database import create_db_and_tables

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    await create_db_and_tables()
    yield


app = FastAPI(
    title=settings.PROJECT_TITLE,
    description=settings.PROJECT_DESCRIPTION,
    version=settings.PROJECT_VERSION,
    lifespan=lifespan,
)

app.include_router(r.auth_router)
app.include_router(r.rooms_router)
app.include_router(r.slots_router)
app.include_router(r.schedules_router)
app.include_router(r.bookings_router)


@app.get("/_info", status_code=status.HTTP_200_OK)
async def info():
    return {"status": "ok"}
