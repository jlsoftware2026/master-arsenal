"""Orchestration for reproducible Binance market snapshots."""
from __future__ import annotations
from datetime import datetime, timezone
from typing import Any
from .client import BinancePublicClient
from .indicators import atr, bollinger, ema, macd, rsi, sma
from .futures import (
    normalize_basis_history, normalize_funding_history,
    normalize_global_long_short_ratio, normalize_open_interest,
    normalize_open_interest_history, normalize_premium_index,
    normalize_price_klines,
)
from .validation import validate_candles

CORE_SYMBOLS = ("BTCUSDT", "ETHUSDT")

def _last(values):
    return values[-1] if values else None

def _capture(client, operation):
    try:
        value = operation()
        return {"status":"ok","data":value,"response_metadata":dict(client.last_response_metadata)}
    except Exception as exc:
        return {"status":"unavailable","error":f"{type(exc).__name__}: {exc}",
                "response_metadata":dict(client.last_response_metadata)}

def analyze_candles(candles) -> dict[str, Any]:
    closes=[x.close for x in candles]
    highs=[x.high for x in candles]
    lows=[x.low for x in candles]
    volumes=[x.volume for x in candles]
    m=macd(closes)
    bands=bollinger(closes)
    return {"ema_20":_last(ema(closes,20)),"ema_50":_last(ema(closes,50)),
            "ema_200":_last(ema(closes,200)),"rsi_14":_last(rsi(closes,14)),
            "macd":{k:_last(v) for k,v in m.items()},"atr_14":_last(atr(highs,lows,closes,14)),
            "bollinger_20":{k:_last(v) for k,v in bands.items()},
            "volume_sma_20":_last(sma(volumes,20)),
            "indicator_specification":{
                "ema":{"periods":[20,50,200],"seed":"simple_moving_average"},
                "rsi":{"period":14,"smoothing":"Wilder"},
                "macd":{"fast":12,"slow":26,"signal":9,"ema_seed":"simple_moving_average"},
                "atr":{"period":14,"smoothing":"Wilder","first_true_range":"high_minus_low"},
                "bollinger":{"period":20,"deviations":2.0,"standard_deviation":"population"},
                "volume_sma":{"period":20}},
            "warmup_note":"Null means insufficient candles for the indicator warm-up."}

def _capture_normalized(client, operation, normalizer):
    """Retain the original payload and attach a typed, JSON-safe normalization."""
    result = _capture(client, operation)
    if result["status"] != "ok":
        return result
    try:
        normalized = normalizer(result["data"])
        if isinstance(normalized, list):
            normalized = [item.to_dict() if hasattr(item, "to_dict") else item
                          for item in normalized]
        elif hasattr(normalized, "to_dict"):
            normalized = normalized.to_dict()
        result["normalized"] = normalized
        result["normalization_status"] = "ok"
    except Exception as exc:
        result["normalization_status"] = "invalid_schema"
        result["normalization_error"] = f"{type(exc).__name__}: {exc}"
    return result


def acquire_derivatives_context(client, symbol: str, interval: str = "1h",
                                period: str = "1h", history_limit: int = 30,
                                funding_limit: int = 100,
                                price_kline_limit: int = 250) -> dict[str, Any]:
    """Capture and normalize public USD-M Futures context independently per endpoint."""
    if not 1 <= history_limit <= 500:
        raise ValueError("history_limit must be 1..500")
    if not 1 <= funding_limit <= 1000:
        raise ValueError("funding_limit must be 1..1000")
    if not 1 <= price_kline_limit <= 1500:
        raise ValueError("price_kline_limit must be 1..1500")
    symbol = symbol.upper()
    # USDⓈ-M basis and index-price endpoints accept the trading pair itself.
    pair = symbol
    return {
        "premium_index": _capture_normalized(
            client, lambda: client.get_premium_index(symbol), normalize_premium_index),
        "open_interest_current": _capture_normalized(
            client, lambda: client.get_open_interest(symbol), normalize_open_interest),
        "open_interest_history_1h": _capture_normalized(
            client, lambda: client.get_open_interest_history(symbol, period, history_limit),
            normalize_open_interest_history),
        "funding_rate_history": _capture_normalized(
            client, lambda: client.get_funding_rate_history(symbol, funding_limit),
            normalize_funding_history),
        "global_long_short_account_ratio_1h": _capture_normalized(
            client, lambda: client.get_global_long_short_ratio(symbol, period, history_limit),
            normalize_global_long_short_ratio),
        "basis_1h": _capture_normalized(
            client, lambda: client.get_basis(pair, "PERPETUAL", period, history_limit),
            normalize_basis_history),
        "mark_price_klines": _capture_normalized(
            client, lambda: client.get_mark_price_klines(symbol, interval, price_kline_limit),
            lambda rows: normalize_price_klines(rows, symbol, interval, "mark_price")),
        "index_price_klines": _capture_normalized(
            client, lambda: client.get_index_price_klines(pair, interval, price_kline_limit),
            lambda rows: normalize_price_klines(rows, pair, interval, "index_price")),
        "liquidations": {
            "status": "unavailable",
            "reason": "No complete historical liquidation series is integrated from public REST data; aggregate liquidation totals are not inferred.",
        },
    }

def build_snapshot(client: BinancePublicClient, symbols=CORE_SYMBOLS, interval: str="1h",
                   limit: int=250, market: str="spot", include_derivatives: bool=True):
    requested=[s.upper() for s in symbols]
    missing=[s for s in CORE_SYMBOLS if s not in requested]
    if missing: raise ValueError("Core symbols are mandatory and missing: "+", ".join(missing))
    if len(set(requested)) != len(requested): raise ValueError("symbols must be unique")
    server_time=client.get_server_time(market)
    result={"schema_version":"1.0","market":market,"interval":interval,"requested_limit":limit,
            "generated_at_utc":datetime.now(timezone.utc).isoformat().replace("+00:00","Z"),
            "binance_server_time_utc":server_time.isoformat().replace("+00:00","Z"),
            "source":"Binance public REST API","read_only":True,"symbols":{}}
    for symbol in requested:
        candles=client.get_klines(symbol,interval,limit,market)
        issues=validate_candles(candles,interval)
        result["symbols"][symbol]={
            "candles":[c.to_dict() for c in candles],"candle_count":len(candles),
            "first_open_time_utc":candles[0].open_time.isoformat().replace("+00:00","Z") if candles else None,
            "last_close_time_utc":candles[-1].close_time.isoformat().replace("+00:00","Z") if candles else None,
            "validation":[x.to_dict() for x in issues],"indicators":analyze_candles(candles),
            "response_metadata":dict(client.last_response_metadata),
            "ticker_24h":_capture(client,lambda:client.get_24h_ticker(symbol,market))}
        if include_derivatives and market=="usdm":
            result["symbols"][symbol]["derivatives"] = acquire_derivatives_context(
                client, symbol, interval=interval, period="1h",
                history_limit=30, funding_limit=100,
                price_kline_limit=min(limit, 1500))
    return result
