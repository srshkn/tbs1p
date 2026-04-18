from .auth import router as auth_router
from .bookings import router as bookings_router
from .rooms import router as rooms_router
from .schedules import router as schedules_router
from .slots import router as slots_router

__all__ = [
    "auth_router",
    "rooms_router",
    "schedules_router",
    "slots_router",
    "bookings_router",
]
