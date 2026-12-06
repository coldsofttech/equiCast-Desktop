"""Models for version 1 of the API."""

from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from equicast_api.schemas.v1.auth import (
        AuthStatusResponse,
        Credentials,
        PasswordReset,
        ProfileTile,
        RecoveryCheck,
        RecoveryChoice,
        RecoveryPromptResponse,
        RecoveryQuestionsResponse,
        Registration,
    )
    from equicast_api.schemas.v1.market import InstrumentResponse
    from equicast_api.schemas.v1.market.instruments.events import (
        DividendResponse,
        DividendsResponse,
        EarningsEventResponse,
        EventResponse,
        EventsResponse,
        RatingEventResponse,
        SplitEventResponse,
    )
    from equicast_api.schemas.v1.market.instruments.instrument import (
        InstrumentDetailsResponse,
        OfficerResponse,
        ProfileResponse,
    )
    from equicast_api.schemas.v1.market.instruments.metrics import (
        CagrResponse,
        PressureResponse,
        RangeResponse,
        StatsResponse,
    )
    from equicast_api.schemas.v1.market.instruments.news import NewsArticleResponse, NewsResponse
    from equicast_api.schemas.v1.market.instruments.price import (
        CloseResponse,
        HistoryResponse,
        IntradayResponse,
        LiveQuoteResponse,
        MarketStatusResponse,
    )
    from equicast_api.schemas.v1.market.scope import (
        ScopeFieldResponse,
        ScopeImpactResponse,
        ScopeOptionsResponse,
        ScopeRequest,
        ScopeResponse,
        ScopeRuleModel,
        ScopeValueResponse,
    )
    from equicast_api.schemas.v1.market.screener import (
        ExchangeResponse,
        GroupResponse,
        RefreshModeRequest,
        ScreenerResponse,
        ScreenerRowResponse,
        ScreenerStatusResponse,
        ThreadsRequest,
        TickerRequestResponse,
    )
    from equicast_api.schemas.v1.settings import (
        ChoiceResponse,
        CurrencyResponse,
        IncomeTaxBandResponse,
        NewsWindowResponse,
        SettingsOptionsResponse,
    )
    from equicast_api.schemas.v1.users.accounts.accounts import (
        AccountCreate,
        AccountDetailResponse,
        AccountResponse,
    )
    from equicast_api.schemas.v1.users.accounts.holdings import HoldingCreate, HoldingResponse
    from equicast_api.schemas.v1.users.accounts.imports import (
        ImportCommit,
        ImportCommitResponse,
        ImportCorporateActionResponse,
        ImportInstrumentResponse,
        ImportInvalidRowResponse,
        ImportPieResponse,
        ImportPositionResponse,
        ImportPreviewRequest,
        ImportPreviewResponse,
        ImportRemap,
        ImportRunHoldingResponse,
        ImportRunPage,
        ImportRunResponse,
        ImportRunTradeResponse,
        ImportTradeResponse,
    )
    from equicast_api.schemas.v1.users.accounts.allocation import (
        AllocationResponse,
        SectorAllocationResponse,
        SectorWeightResponse,
        WeightResponse,
    )
    from equicast_api.schemas.v1.users.accounts.pie_history import (
        PieHistoryResponse,
        PieIntradayResponse,
        PieSummaryResponse,
    )
    from equicast_api.schemas.v1.users.accounts.pies import (
        PieAllocation,
        PieAllocationsReplace,
        PieCreate,
        PieHoldingResponse,
        PieMove,
        PieResponse,
        PieUpdate,
    )
    from equicast_api.schemas.v1.users.password import PasswordChange
    from equicast_api.schemas.v1.users.recovery import RecoveryStatusResponse, RecoveryUpdate
    from equicast_api.schemas.v1.users.settings import SettingsUpdate
    from equicast_api.schemas.v1.users.ticker_mappings import (
        TickerMappingResponse,
        TickerMappingUpdate,
    )
    from equicast_api.schemas.v1.users.users import AccountDelete, ProfileUpdate, UserResponse
    from equicast_api.schemas.v1.whoami import WhoAmIResponse

# Each model is imported from its module on first use, so importing the package loads none of them.
_EXPORTS = {
    "equicast_api.schemas.v1.auth": (
        "AuthStatusResponse",
        "Credentials",
        "PasswordReset",
        "ProfileTile",
        "RecoveryCheck",
        "RecoveryChoice",
        "RecoveryPromptResponse",
        "RecoveryQuestionsResponse",
        "Registration",
    ),
    "equicast_api.schemas.v1.market": ("InstrumentResponse",),
    "equicast_api.schemas.v1.market.instruments.events": (
        "DividendResponse",
        "DividendsResponse",
        "EarningsEventResponse",
        "EventResponse",
        "EventsResponse",
        "RatingEventResponse",
        "SplitEventResponse",
    ),
    "equicast_api.schemas.v1.market.instruments.instrument": (
        "InstrumentDetailsResponse",
        "OfficerResponse",
        "ProfileResponse",
    ),
    "equicast_api.schemas.v1.market.instruments.metrics": (
        "CagrResponse",
        "PressureResponse",
        "RangeResponse",
        "StatsResponse",
    ),
    "equicast_api.schemas.v1.market.instruments.news": (
        "NewsArticleResponse",
        "NewsResponse",
    ),
    "equicast_api.schemas.v1.market.instruments.price": (
        "CloseResponse",
        "HistoryResponse",
        "IntradayResponse",
        "LiveQuoteResponse",
        "MarketStatusResponse",
    ),
    "equicast_api.schemas.v1.market.screener": (
        "ExchangeResponse",
        "GroupResponse",
        "RefreshModeRequest",
        "ScreenerResponse",
        "ScreenerRowResponse",
        "ScreenerStatusResponse",
        "ThreadsRequest",
        "TickerRequestResponse",
    ),
    "equicast_api.schemas.v1.market.scope": (
        "ScopeFieldResponse",
        "ScopeImpactResponse",
        "ScopeOptionsResponse",
        "ScopeRequest",
        "ScopeResponse",
        "ScopeRuleModel",
        "ScopeValueResponse",
    ),
    "equicast_api.schemas.v1.settings": (
        "ChoiceResponse",
        "CurrencyResponse",
        "IncomeTaxBandResponse",
        "NewsWindowResponse",
        "SettingsOptionsResponse",
    ),
    "equicast_api.schemas.v1.users.password": ("PasswordChange",),
    "equicast_api.schemas.v1.users.recovery": ("RecoveryStatusResponse", "RecoveryUpdate"),
    "equicast_api.schemas.v1.users.settings": ("SettingsUpdate",),
    "equicast_api.schemas.v1.users.ticker_mappings": (
        "TickerMappingResponse",
        "TickerMappingUpdate",
    ),
    "equicast_api.schemas.v1.users.users": ("AccountDelete", "ProfileUpdate", "UserResponse"),
    "equicast_api.schemas.v1.users.accounts.accounts": (
        "AccountCreate",
        "AccountDetailResponse",
        "AccountDetailResponse",
    "AccountResponse",
    ),
    "equicast_api.schemas.v1.users.accounts.holdings": (
        "HoldingCreate",
        "HoldingResponse",
    ),
    "equicast_api.schemas.v1.users.accounts.imports": (
        "ImportCommit",
        "ImportCommitResponse",
        "ImportCorporateActionResponse",
        "ImportInstrumentResponse",
        "ImportInvalidRowResponse",
        "ImportPieResponse",
        "ImportPositionResponse",
        "ImportPreviewRequest",
        "ImportPreviewResponse",
        "ImportRemap",
    "ImportRunHoldingResponse",
    "ImportRunPage",
    "ImportRunResponse",
    "ImportRunTradeResponse",
        "ImportRunHoldingResponse",
        "ImportRunPage",
        "ImportRunResponse",
        "ImportRunTradeResponse",
        "ImportTradeResponse",
    ),
    "equicast_api.schemas.v1.users.accounts.allocation": (
        "AllocationResponse",
        "SectorAllocationResponse",
        "SectorWeightResponse",
        "WeightResponse",
    ),
    "equicast_api.schemas.v1.users.accounts.pie_history": (
        "PieHistoryResponse",
        "PieIntradayResponse",
    "PieSummaryResponse",
        "PieSummaryResponse",
    ),
    "equicast_api.schemas.v1.users.accounts.pies": (
        "PieAllocation",
        "PieAllocationsReplace",
        "PieCreate",
        "PieHoldingResponse",
        "PieMove",
        "PieResponse",
        "PieUpdate",
    ),
    "equicast_api.schemas.v1.whoami": ("WhoAmIResponse",),
}
_MODULE_OF = {name: module for module, names in _EXPORTS.items() for name in names}


def __getattr__(name: str) -> Any:
    from importlib import import_module

    module = _MODULE_OF.get(name)
    if module is None:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    value = getattr(import_module(module), name)
    globals()[name] = value
    return value


__all__ = [
    "AccountCreate",
    "AccountDelete",
    "AccountResponse",
    "AuthStatusResponse",
    "CagrResponse",
    "ChoiceResponse",
    "Credentials",
    "CurrencyResponse",
    "DividendResponse",
    "DividendsResponse",
    "EarningsEventResponse",
    "EventResponse",
    "EventsResponse",
    "ExchangeResponse",
    "GroupResponse",
    "CloseResponse",
    "HistoryResponse",
    "HoldingCreate",
    "HoldingResponse",
    "ImportCommit",
    "ImportCommitResponse",
    "ImportCorporateActionResponse",
    "ImportInstrumentResponse",
    "ImportInvalidRowResponse",
    "ImportPieResponse",
    "ImportPositionResponse",
    "ImportPreviewRequest",
    "ImportPreviewResponse",
    "ImportRemap",
    "ImportTradeResponse",
    "IncomeTaxBandResponse",
    "InstrumentDetailsResponse",
    "InstrumentResponse",
    "IntradayResponse",
    "LiveQuoteResponse",
    "MarketStatusResponse",
    "NewsArticleResponse",
    "NewsResponse",
    "NewsWindowResponse",
    "OfficerResponse",
    "PasswordChange",
    "PasswordReset",
    "PieAllocation",
    "PieAllocationsReplace",
    "PieCreate",
    "PieHistoryResponse",
    "PieHoldingResponse",
    "PieIntradayResponse",
    "AllocationResponse",
    "SectorAllocationResponse",
    "SectorWeightResponse",
    "WeightResponse",
    "PieMove",
    "PieResponse",
    "PieUpdate",
    "PressureResponse",
    "ProfileResponse",
    "ProfileTile",
    "ProfileUpdate",
    "RangeResponse",
    "RatingEventResponse",
    "RecoveryCheck",
    "RecoveryChoice",
    "RecoveryPromptResponse",
    "RecoveryQuestionsResponse",
    "RecoveryStatusResponse",
    "RecoveryUpdate",
    "RefreshModeRequest",
    "Registration",
    "ScopeFieldResponse",
    "ScopeImpactResponse",
    "ScopeOptionsResponse",
    "ScopeRequest",
    "ScopeResponse",
    "ScopeRuleModel",
    "ScopeValueResponse",
    "ScreenerResponse",
    "ScreenerRowResponse",
    "ScreenerStatusResponse",
    "SettingsOptionsResponse",
    "SettingsUpdate",
    "SplitEventResponse",
    "StatsResponse",
    "ThreadsRequest",
    "TickerMappingResponse",
    "TickerMappingUpdate",
    "TickerRequestResponse",
    "UserResponse",
    "WhoAmIResponse",
]
