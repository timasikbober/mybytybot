from aiogram import Router

from .start import router as start_router
from .booking import router as booking_router
from .cancel import router as cancel_router
from .admin import router as admin_router
from .prices import router as prices_router
from .portfolio import router as portfolio_router


def setup_routers() -> Router:
    root = Router()
    root.include_router(start_router)
    root.include_router(booking_router)
    root.include_router(cancel_router)
    root.include_router(admin_router)
    root.include_router(prices_router)
    root.include_router(portfolio_router)
    return root
