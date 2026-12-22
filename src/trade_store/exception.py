class TradeStoreError(Exception):
    """Base exception for trade store domain errors."""


class LowerVersionTradeError(TradeStoreError):
    """Raised when an incoming trade has a lower version than existing versions."""


class PastMaturityDateError(TradeStoreError):
    """Raised when an incoming trade has a maturity date earlier than today."""


class TradeNotFoundError(TradeStoreError):
    """Raised when a requested trade cannot be found."""
