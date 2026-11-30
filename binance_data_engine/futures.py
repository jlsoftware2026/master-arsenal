"""Typed normalization for public USDⓈ-M Futures market data.

All numeric strings remain Decimal until JSON serialization. All Binance
millisecond timestamps become timezone-aware UTC datetimes.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from typing import Any, Mapping

from .models import decimal_value, utc_datetime


class FuturesDataSchemaError(ValueError):
    """Raised when a public Futures response does not match its documented schema."""


def _json_value(value: Any) -> Any:
    if isinstance(value, Decimal):
        return str(value)
    if isinstance(value, datetime):
        return value.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")
    if isinstance(value, dict):
        return {key: _json_value(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_json_value(item) for item in value]
    return value


class _Serializable:
    def to_dict(self) -> dict[str, Any]:
        return _json_value(asdict(self))


def _mapping(value: Any, endpoint: str) -> Mapping[str, Any]:
    if not isinstance(value, Mapping):
        raise FuturesDataSchemaError(f"{endpoint}: expected an object response")
    return value


def _required(row: Mapping[str, Any], key: str, endpoint: str) -> Any:
    if key not in row or row[key] is None:
        raise FuturesDataSchemaError(f"{endpoint}: required field {key!r} is missing")
    return row[key]


def _decimal(value: Any, endpoint: str, field: str, optional: bool = False) -> Decimal | None:
    if optional and (value is None or (isinstance(value, str) and not value.strip())):
        return None
    if value is None:
        raise FuturesDataSchemaError(f"{endpoint}: required numeric field {field!r} is missing")
    try:
        result = decimal_value(value)
    except (InvalidOperation, TypeError, ValueError) as exc:
        raise FuturesDataSchemaError(f"{endpoint}: invalid decimal in {field!r}") from exc
    if not result.is_finite():
        raise FuturesDataSchemaError(f"{endpoint}: non-finite decimal in {field!r}")
    return result


def _timestamp(value: Any, endpoint: str, field: str) -> datetime:
    try:
        return utc_datetime(int(value))
    except (TypeError, ValueError, OverflowError) as exc:
        raise FuturesDataSchemaError(f"{endpoint}: invalid millisecond timestamp in {field!r}") from exc


def _symbol(row: Mapping[str, Any], key: str, endpoint: str) -> str:
    value = str(_required(row, key, endpoint)).strip().upper()
    if not value:
        raise FuturesDataSchemaError(f"{endpoint}: empty {key!r}")
    return value


@dataclass(frozen=True, slots=True)
class PremiumIndexSnapshot(_Serializable):
    symbol: str
    mark_price: Decimal
    index_price: Decimal
    estimated_settle_price: Decimal | None
    last_funding_rate: Decimal
    interest_rate: Decimal
    next_funding_time_utc: datetime
    observed_at_utc: datetime
    source_endpoint: str = "/fapi/v1/premiumIndex"


@dataclass(frozen=True, slots=True)
class OpenInterestSnapshot(_Serializable):
    symbol: str
    open_interest: Decimal
    observed_at_utc: datetime
    source_endpoint: str = "/fapi/v1/openInterest"


@dataclass(frozen=True, slots=True)
class FundingRateRecord(_Serializable):
    symbol: str
    funding_rate: Decimal
    funding_time_utc: datetime
    mark_price: Decimal | None
    rate_type: str
    source_endpoint: str = "/fapi/v1/fundingRate"


@dataclass(frozen=True, slots=True)
class OpenInterestHistoryRecord(_Serializable):
    symbol: str
    sum_open_interest: Decimal
    sum_open_interest_value: Decimal
    cmc_circulating_supply: Decimal | None
    period_end_utc: datetime
    source_endpoint: str = "/futures/data/openInterestHist"


@dataclass(frozen=True, slots=True)
class GlobalLongShortAccountRatioRecord(_Serializable):
    symbol: str
    long_short_ratio: Decimal
    long_account_fraction: Decimal
    short_account_fraction: Decimal
    period_end_utc: datetime
    population: str = "all_traders_global_accounts"
    source_endpoint: str = "/futures/data/globalLongShortAccountRatio"


@dataclass(frozen=True, slots=True)
class BasisRecord(_Serializable):
    pair: str
    contract_type: str
    index_price: Decimal
    futures_price: Decimal
    basis_rate: Decimal
    annualized_basis_rate: Decimal | None
    basis: Decimal
    period_start_utc: datetime
    source_endpoint: str = "/futures/data/basis"


@dataclass(frozen=True, slots=True)
class FuturesPriceKline(_Serializable):
    instrument: str
    interval: str
    series_type: str
    open_time_utc: datetime
    close_time_utc: datetime
    open: Decimal
    high: Decimal
    low: Decimal
    close: Decimal
    source_endpoint: str = ""


def normalize_premium_index(payload: Any) -> PremiumIndexSnapshot:
    endpoint = "/fapi/v1/premiumIndex"
    row = _mapping(payload, endpoint)
    return PremiumIndexSnapshot(
        symbol=_symbol(row, "symbol", endpoint),
        mark_price=_decimal(_required(row, "markPrice", endpoint), endpoint, "markPrice"),
        index_price=_decimal(_required(row, "indexPrice", endpoint), endpoint, "indexPrice"),
        estimated_settle_price=_decimal(row.get("estimatedSettlePrice"), endpoint, "estimatedSettlePrice", True),
        last_funding_rate=_decimal(_required(row, "lastFundingRate", endpoint), endpoint, "lastFundingRate"),
        interest_rate=_decimal(_required(row, "interestRate", endpoint), endpoint, "interestRate"),
        next_funding_time_utc=_timestamp(_required(row, "nextFundingTime", endpoint), endpoint, "nextFundingTime"),
        observed_at_utc=_timestamp(_required(row, "time", endpoint), endpoint, "time"),
    )


def normalize_open_interest(payload: Any) -> OpenInterestSnapshot:
    endpoint = "/fapi/v1/openInterest"
    row = _mapping(payload, endpoint)
    return OpenInterestSnapshot(
        symbol=_symbol(row, "symbol", endpoint),
        open_interest=_decimal(_required(row, "openInterest", endpoint), endpoint, "openInterest"),
        observed_at_utc=_timestamp(_required(row, "time", endpoint), endpoint, "time"),
    )


def normalize_funding_history(rows: Any) -> list[FundingRateRecord]:
    endpoint = "/fapi/v1/fundingRate"
    if not isinstance(rows, list):
        raise FuturesDataSchemaError(f"{endpoint}: expected an array response")
    records = []
    for row in rows:
        item = _mapping(row, endpoint)
        records.append(FundingRateRecord(
            symbol=_symbol(item, "symbol", endpoint),
            funding_rate=_decimal(_required(item, "fundingRate", endpoint), endpoint, "fundingRate"),
            funding_time_utc=_timestamp(_required(item, "fundingTime", endpoint), endpoint, "fundingTime"),
            mark_price=_decimal(item.get("markPrice"), endpoint, "markPrice", True),
            rate_type=str(item.get("rateType") or "Regular"),
        ))
    return sorted(records, key=lambda item: item.funding_time_utc)


def normalize_open_interest_history(rows: Any) -> list[OpenInterestHistoryRecord]:
    endpoint = "/futures/data/openInterestHist"
    if not isinstance(rows, list):
        raise FuturesDataSchemaError(f"{endpoint}: expected an array response")
    records = []
    for row in rows:
        item = _mapping(row, endpoint)
        records.append(OpenInterestHistoryRecord(
            symbol=_symbol(item, "symbol", endpoint),
            sum_open_interest=_decimal(_required(item, "sumOpenInterest", endpoint), endpoint, "sumOpenInterest"),
            sum_open_interest_value=_decimal(_required(item, "sumOpenInterestValue", endpoint), endpoint, "sumOpenInterestValue"),
            cmc_circulating_supply=_decimal(item.get("CMCCirculatingSupply"), endpoint, "CMCCirculatingSupply", True),
            period_end_utc=_timestamp(_required(item, "timestamp", endpoint), endpoint, "timestamp"),
        ))
    return sorted(records, key=lambda item: item.period_end_utc)


def normalize_global_long_short_ratio(rows: Any) -> list[GlobalLongShortAccountRatioRecord]:
    endpoint = "/futures/data/globalLongShortAccountRatio"
    if not isinstance(rows, list):
        raise FuturesDataSchemaError(f"{endpoint}: expected an array response")
    records = []
    for row in rows:
        item = _mapping(row, endpoint)
        long_fraction = _decimal(_required(item, "longAccount", endpoint), endpoint, "longAccount")
        short_fraction = _decimal(_required(item, "shortAccount", endpoint), endpoint, "shortAccount")
        if not Decimal("0") <= long_fraction <= Decimal("1") or not Decimal("0") <= short_fraction <= Decimal("1"):
            raise FuturesDataSchemaError(f"{endpoint}: account fractions must be between 0 and 1")
        records.append(GlobalLongShortAccountRatioRecord(
            symbol=_symbol(item, "symbol", endpoint),
            long_short_ratio=_decimal(_required(item, "longShortRatio", endpoint), endpoint, "longShortRatio"),
            long_account_fraction=long_fraction,
            short_account_fraction=short_fraction,
            period_end_utc=_timestamp(_required(item, "timestamp", endpoint), endpoint, "timestamp"),
        ))
    return sorted(records, key=lambda item: item.period_end_utc)


def normalize_basis_history(rows: Any) -> list[BasisRecord]:
    endpoint = "/futures/data/basis"
    if not isinstance(rows, list):
        raise FuturesDataSchemaError(f"{endpoint}: expected an array response")
    records = []
    for row in rows:
        item = _mapping(row, endpoint)
        records.append(BasisRecord(
            pair=_symbol(item, "pair", endpoint),
            contract_type=str(_required(item, "contractType", endpoint)),
            index_price=_decimal(_required(item, "indexPrice", endpoint), endpoint, "indexPrice"),
            futures_price=_decimal(_required(item, "futuresPrice", endpoint), endpoint, "futuresPrice"),
            basis_rate=_decimal(_required(item, "basisRate", endpoint), endpoint, "basisRate"),
            annualized_basis_rate=_decimal(item.get("annualizedBasisRate"), endpoint, "annualizedBasisRate", True),
            basis=_decimal(_required(item, "basis", endpoint), endpoint, "basis"),
            period_start_utc=_timestamp(_required(item, "timestamp", endpoint), endpoint, "timestamp"),
        ))
    return sorted(records, key=lambda item: item.period_start_utc)


def normalize_price_klines(rows: Any, instrument: str, interval: str,
                           series_type: str) -> list[FuturesPriceKline]:
    endpoint_by_type = {
        "mark_price": "/fapi/v1/markPriceKlines",
        "index_price": "/fapi/v1/indexPriceKlines",
    }
    if series_type not in endpoint_by_type:
        raise ValueError("series_type must be mark_price or index_price")
    endpoint = endpoint_by_type[series_type]
    if not isinstance(rows, list):
        raise FuturesDataSchemaError(f"{endpoint}: expected an array response")
    records = []
    seen = set()
    for row in rows:
        if not isinstance(row, (list, tuple)) or len(row) < 7:
            raise FuturesDataSchemaError(f"{endpoint}: expected at least 7 fields per kline")
        opened = _timestamp(row[0], endpoint, "openTime")
        closed = _timestamp(row[6], endpoint, "closeTime")
        if opened in seen:
            raise FuturesDataSchemaError(f"{endpoint}: duplicate open time {opened.isoformat()}")
        seen.add(opened)
        opening = _decimal(row[1], endpoint, "open")
        high = _decimal(row[2], endpoint, "high")
        low = _decimal(row[3], endpoint, "low")
        close = _decimal(row[4], endpoint, "close")
        if high < max(opening, close, low) or low > min(opening, close, high):
            raise FuturesDataSchemaError(f"{endpoint}: invalid OHLC relationship")
        if min(opening, high, low, close) <= 0 or closed < opened:
            raise FuturesDataSchemaError(f"{endpoint}: non-positive price or invalid candle times")
        records.append(FuturesPriceKline(
            instrument=instrument.upper(), interval=interval, series_type=series_type,
            open_time_utc=opened, close_time_utc=closed,
            open=opening, high=high, low=low, close=close,
            source_endpoint=endpoint,
        ))
    return sorted(records, key=lambda item: item.open_time_utc)
