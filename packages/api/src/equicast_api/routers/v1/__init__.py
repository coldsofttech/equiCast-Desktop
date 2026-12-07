"""Version 1 of the API, served under ``/api/v1``."""

from fastapi import APIRouter

from equicast_api.routers.v1 import auth, logs, market, settings, users, whoami
from equicast_api.routers.v1.users import isin, ticker_mappings
from equicast_api.routers.v1.users.accounts import (
    account_allocation,
    account_history,
    accounts,
    holdings,
    imports,
    pie_allocation,
    pie_history,
    pies,
    scope_transactions,
    transactions,
)

router = APIRouter(tags=["v1"])
router.include_router(auth.router)
router.include_router(users.router)
router.include_router(settings.router)
router.include_router(logs.router)
router.include_router(accounts.router)
router.include_router(holdings.router)
router.include_router(transactions.router)
router.include_router(scope_transactions.router)
router.include_router(imports.router)
router.include_router(isin.router)
router.include_router(ticker_mappings.router)
router.include_router(account_history.router)
router.include_router(account_allocation.router)
router.include_router(pies.router)
router.include_router(pie_history.router)
router.include_router(pie_allocation.router)
router.include_router(market.router, prefix="/users/{user_id}")
router.include_router(market.public_router)
router.include_router(whoami.router)

__all__ = ["router"]
