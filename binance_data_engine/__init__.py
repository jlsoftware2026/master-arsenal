"""MASTER ARSENAL public read-only Binance data engine."""
from .client import BinanceAPIError, BinancePublicClient, PaginationMetadata
from .engine import CORE_SYMBOLS, acquire_derivatives_context, analyze_candles, build_snapshot
from .evidence import EvidenceBundle, persist_evidence_bundle, verify_evidence_bundle, write_json_atomic
from .futures import (
    BasisRecord, FundingRateRecord, FuturesDataSchemaError, FuturesPriceKline,
    GlobalLongShortAccountRatioRecord, OpenInterestHistoryRecord,
    OpenInterestSnapshot, PremiumIndexSnapshot,
    normalize_basis_history, normalize_funding_history,
    normalize_global_long_short_ratio, normalize_open_interest,
    normalize_open_interest_history, normalize_premium_index,
    normalize_price_klines,
)
from .models import Candle, ValidationIssue, utc_datetime
from .validation import interval_milliseconds, require_valid_candles, validate_candles

__version__ = "0.4.0"
__all__ = [
    "BinanceAPIError", "BinancePublicClient", "PaginationMetadata", "CORE_SYMBOLS",
    "acquire_derivatives_context", "analyze_candles", "build_snapshot",
    "EvidenceBundle", "persist_evidence_bundle", "verify_evidence_bundle", "write_json_atomic",
    "Candle", "ValidationIssue", "utc_datetime",
    "BasisRecord", "FundingRateRecord", "FuturesDataSchemaError", "FuturesPriceKline",
    "GlobalLongShortAccountRatioRecord", "OpenInterestHistoryRecord", "OpenInterestSnapshot",
    "PremiumIndexSnapshot", "normalize_basis_history", "normalize_funding_history",
    "normalize_global_long_short_ratio", "normalize_open_interest", "normalize_open_interest_history",
    "normalize_premium_index", "normalize_price_klines",
    "interval_milliseconds", "require_valid_candles", "validate_candles",
]
