"""Public read-only Binance REST client with bounded retries and pagination."""
from __future__ import annotations
import json
import time
import threading
from collections import deque
from dataclasses import dataclass
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen
from .models import Candle, decimal_value, utc_datetime

SPOT_BASE_URL = "https://data-api.binance.vision"
USDM_BASE_URL = "https://fapi.binance.com"

class BinanceAPIError(RuntimeError):
    def __init__(self, message: str, status: int | None = None, payload: Any = None):
        super().__init__(message)
        self.status, self.payload = status, payload

@dataclass(frozen=True, slots=True)
class PaginationMetadata:
    pages: int
    returned: int
    requested_start: str
    requested_end: str
    complete: bool
    duplicates_removed: int = 0
    def to_dict(self):
        return {"pages": self.pages, "returned": self.returned,
                "requested_start": self.requested_start, "requested_end": self.requested_end,
                "complete": self.complete, "duplicates_removed": self.duplicates_removed}


class RequestWeightLimiter:
    """Conservative per-client rolling request-weight budget.

    Binance quotas are IP-scoped. Response headers therefore act as an
    external-use floor; this instance also tracks its own estimated requests.
    """
    def __init__(self, limit_per_minute: int = 1200, reserve_fraction: float = 0.8,
                 monotonic=None, sleep=None):
        if limit_per_minute < 1:
            raise ValueError("request-weight limit must be positive")
        if not 0 < reserve_fraction <= 1:
            raise ValueError("reserve_fraction must be in (0, 1]")
        self.configured_limit = int(limit_per_minute)
        self.published_limit: int | None = None
        self.reserve_fraction = float(reserve_fraction)
        self._clock = monotonic or time.monotonic
        self._sleep = sleep or time.sleep
        self._events = deque()
        self._event_sequence = 0
        self._observed_used: int | None = None
        self._observed_at: float | None = None
        self._observed_sequence: int | None = None
        self._lock = threading.Lock()

    @property
    def effective_limit_per_minute(self) -> int:
        if self.published_limit is None:
            return self.configured_limit
        return min(self.configured_limit, self.published_limit)

    @property
    def safe_limit_per_minute(self) -> int:
        return max(1, int(self.effective_limit_per_minute * self.reserve_fraction))

    def update_from_exchange_info(self, payload: Any) -> None:
        if not isinstance(payload, dict):
            return
        for item in payload.get("rateLimits", []):
            if not isinstance(item, dict):
                continue
            try:
                interval_num = int(item.get("intervalNum", 0))
                limit = int(item["limit"])
            except (KeyError, TypeError, ValueError):
                continue
            if (item.get("rateLimitType") == "REQUEST_WEIGHT"
                    and item.get("interval") == "MINUTE"
                    and interval_num == 1 and limit > 0):
                self.published_limit = (
                    limit if self.published_limit is None
                    else min(self.published_limit, limit)
                )

    @staticmethod
    def used_weight_headers(headers) -> dict[str, str]:
        if not headers:
            return {}
        return {
            str(key): str(value)
            for key, value in headers.items()
            if str(key).lower().startswith("x-mbx-used-weight-")
        }

    def observe(self, headers) -> None:
        for key, value in self.used_weight_headers(headers).items():
            if key.lower() == "x-mbx-used-weight-1m":
                try:
                    used = int(value)
                except (TypeError, ValueError):
                    continue
                with self._lock:
                    self._observed_used = used
                    self._observed_at = self._clock()
                    # The response header includes all requests sent through this
                    # client up to the current sequence. Later local requests must
                    # be added to that IP-wide baseline, not hidden by max().
                    self._observed_sequence = self._event_sequence

    def acquire(self, weight: int) -> float:
        weight = int(weight)
        if weight < 0:
            raise ValueError("request weight cannot be negative")
        if weight == 0:
            return 0.0
        budget = self.safe_limit_per_minute
        if weight > budget:
            raise ValueError(
                f"single request weight {weight} exceeds configured safe budget {budget}"
            )
        waited = 0.0
        while True:
            with self._lock:
                now = self._clock()
                while self._events and now - self._events[0][0] >= 60.0:
                    self._events.popleft()
                local_used = sum(event_weight for _, event_weight, _ in self._events)
                external_used = None
                post_observation_local_used = 0
                if (self._observed_at is not None
                        and now - self._observed_at < 60.0):
                    external_used = self._observed_used
                    if self._observed_sequence is not None:
                        post_observation_local_used = sum(
                            event_weight for _, event_weight, sequence in self._events
                            if sequence > self._observed_sequence
                        )
                # The header baseline already includes requests up to the
                # observation sequence. Add only this client's later events.
                used = max(local_used, (external_used or 0) + post_observation_local_used)
                if used + weight <= budget:
                    self._event_sequence += 1
                    self._events.append((now, weight, self._event_sequence))
                    return waited
                if (external_used is not None
                        and external_used + post_observation_local_used + weight > budget):
                    delay = max(0.01, 60.0 - (now - self._observed_at))
                else:
                    required_expiry_weight = used + weight - budget
                    expired_weight = 0
                    delay = 60.0
                    for event_time, event_weight, _ in self._events:
                        expired_weight += event_weight
                        if expired_weight >= required_expiry_weight:
                            delay = max(0.01, 60.0 - (now - event_time))
                            break
            self._sleep(delay)
            waited += delay



class EndpointRateLimiter:
    """Conservative local governor for documented USDⓈ-M five-minute route quotas.

    These limits are IP-scoped. The governor reserves capacity for other clients
    but cannot observe traffic generated by unrelated processes on the same IP.
    Each retry attempt is counted because it is another HTTP request.
    """
    DEFAULT_RULES = {
        "funding_rate_small": (500, 300),
        "funding_rate_large": (100, 300),
        "open_interest_hist": (1000, 300),
        "global_long_short_ratio": (1000, 300),
    }

    def __init__(self, reserve_fraction: float = 0.8, monotonic=None, sleep=None,
                 rules: dict[str, tuple[int, int]] | None = None):
        if not 0 < reserve_fraction <= 1:
            raise ValueError("reserve_fraction must be in (0, 1]")
        self.reserve_fraction = float(reserve_fraction)
        self._rules = dict(self.DEFAULT_RULES if rules is None else rules)
        for group, (limit, window_seconds) in self._rules.items():
            if int(limit) < 1 or int(window_seconds) < 1:
                raise ValueError(f"invalid route quota rule: {group}")
        self._clock = monotonic or time.monotonic
        self._sleep = sleep or time.sleep
        self._events: dict[str, deque] = {}
        self._lock = threading.Lock()

    def rule_for(self, market: str, path: str,
                 params: dict[str, Any] | None = None):
        if market != "usdm":
            return None
        params = params or {}
        group = None
        if path == "/fapi/v1/fundingRate":
            try:
                limit = int(params.get("limit", 100))
            except (TypeError, ValueError):
                limit = 100
            group = "funding_rate_small" if limit <= 200 else "funding_rate_large"
        elif path == "/fapi/v1/fundingInfo":
            # Binance documents this route as sharing the <=200 funding quota.
            group = "funding_rate_small"
        elif path == "/futures/data/openInterestHist":
            group = "open_interest_hist"
        elif path == "/futures/data/globalLongShortAccountRatio":
            group = "global_long_short_ratio"
        if group is None or group not in self._rules:
            return None
        limit, window_seconds = self._rules[group]
        return group, int(limit), int(window_seconds)

    def acquire(self, market: str, path: str,
                params: dict[str, Any] | None = None) -> float:
        rule = self.rule_for(market, path, params)
        if rule is None:
            return 0.0
        group, limit, window_seconds = rule
        budget = max(1, min(limit, int(limit * self.reserve_fraction)))
        waited = 0.0
        while True:
            with self._lock:
                now = self._clock()
                events = self._events.setdefault(group, deque())
                while events and now - events[0] >= window_seconds:
                    events.popleft()
                if len(events) < budget:
                    events.append(now)
                    return waited
                delay = max(0.01, window_seconds - (now - events[0]))
            self._sleep(delay)
            waited += delay


class BinancePublicClient:
    """Public market data only. No API-key, account, or trading methods."""
    def __init__(self, timeout: float = 15.0, retries: int = 3, backoff_seconds: float = 0.5,
                 opener=None, sleep=None, user_agent: str = "MASTER-ARSENAL/0.2",
                 request_weight_limit_per_minute: int = 1200,
                 request_weight_reserve_fraction: float = 0.8, monotonic=None):
        if timeout <= 0 or retries < 0 or backoff_seconds < 0:
            raise ValueError("timeout must be positive; retries/backoff cannot be negative")
        self.timeout, self.retries, self.backoff_seconds = timeout, retries, backoff_seconds
        self._opener, self._sleep = opener or urlopen, sleep or time.sleep
        self.user_agent = user_agent
        self._weight_limiter = RequestWeightLimiter(
            request_weight_limit_per_minute, request_weight_reserve_fraction,
            monotonic=monotonic, sleep=self._sleep)
        self._route_limiter = EndpointRateLimiter(
            request_weight_reserve_fraction, monotonic=monotonic, sleep=self._sleep)
        self.last_response_metadata: dict[str, Any] = {}

    @staticmethod
    def _base(market: str) -> str:
        if market == "spot": return SPOT_BASE_URL
        if market == "usdm": return USDM_BASE_URL
        raise ValueError("market must be 'spot' or 'usdm'")

    @staticmethod
    def _retry_after(headers) -> float | None:
        raw = headers.get("Retry-After") if headers else None
        if not raw: return None
        try: return max(0.0, float(raw))
        except (TypeError, ValueError):
            try:
                dt = parsedate_to_datetime(raw)
                if dt.tzinfo is None: dt = dt.replace(tzinfo=timezone.utc)
                return max(0.0, (dt-datetime.now(timezone.utc)).total_seconds())
            except (TypeError, ValueError, OverflowError): return None

    @staticmethod
    def _request_weight(market: str, path: str, params: dict[str, Any] | None = None) -> int:
        params = params or {}
        if market == "spot" and path == "/api/v3/klines":
            return 2
        if market == "spot" and path == "/api/v3/exchangeInfo":
            return 20
        if market == "spot" and path == "/api/v3/ticker/24hr":
            return 2 if params.get("symbol") else 80
        if market == "usdm" and path == "/fapi/v1/ticker/24hr":
            return 1 if params.get("symbol") else 40
        if market == "usdm" and path == "/fapi/v1/premiumIndex":
            return 1 if params.get("symbol") else 10
        if market == "usdm" and path in (
                "/fapi/v1/klines", "/fapi/v1/markPriceKlines", "/fapi/v1/indexPriceKlines"):
            try:
                limit = int(params.get("limit", 500))
            except (TypeError, ValueError):
                limit = 1500
            if limit < 100:
                return 1
            if limit < 500:
                return 2
            if limit <= 1000:
                return 5
            return 10
        if market == "usdm" and path in (
                "/futures/data/openInterestHist",
                "/futures/data/globalLongShortAccountRatio",
                "/futures/data/basis"):
            return 0
        return 1

    def _request_json(self, market: str, path: str, params: dict[str, Any] | None = None):
        query = urlencode({k:v for k,v in (params or {}).items() if v is not None})
        url = self._base(market) + path + (f"?{query}" if query else "")
        last_error = None
        request_weight = self._request_weight(market, path, params)
        route_rule = self._route_limiter.rule_for(market, path, params)
        total_weight_wait = 0.0
        total_route_wait = 0.0
        for attempt in range(self.retries + 1):
            total_route_wait += self._route_limiter.acquire(market, path, params)
            total_weight_wait += self._weight_limiter.acquire(request_weight)
            request = Request(url, headers={"Accept":"application/json", "User-Agent":self.user_agent})
            try:
                with self._opener(request, timeout=self.timeout) as response:
                    raw, headers = response.read(), response.headers
                    status = getattr(response, "status", 200)
                self._weight_limiter.observe(headers)
                used_weight_headers = self._weight_limiter.used_weight_headers(headers)
                self.last_response_metadata = {
                    "http_status": status,
                    "estimated_request_weight": request_weight,
                    "request_weight_wait_seconds": round(total_weight_wait, 3),
                    "route_quota_wait_seconds": round(total_route_wait, 3),
                    "route_quota_group": route_rule[0] if route_rule else None,
                    "route_quota_limit_per_window": route_rule[1] if route_rule else None,
                    "route_quota_window_seconds": route_rule[2] if route_rule else None,
                    "request_weight_limit_per_minute": self._weight_limiter.effective_limit_per_minute,
                    "request_weight_safe_budget_per_minute": self._weight_limiter.safe_limit_per_minute,
                    "used_weight_headers": used_weight_headers,
                    "retrieved_at_utc": datetime.now(timezone.utc).isoformat().replace("+00:00","Z"),
                }
                try: payload = json.loads(raw.decode("utf-8"))
                except (UnicodeDecodeError, json.JSONDecodeError) as exc:
                    raise BinanceAPIError(f"Invalid JSON returned for {path}") from exc
                if isinstance(payload, dict) and "code" in payload and int(payload.get("code",0)) < 0:
                    raise BinanceAPIError(f"Binance API error: {payload.get('msg',payload)}", status, payload)
                return payload
            except HTTPError as exc:
                self._weight_limiter.observe(exc.headers)
                body = exc.read().decode("utf-8", errors="replace")
                try: payload = json.loads(body)
                except json.JSONDecodeError: payload = body
                last_error = BinanceAPIError(f"HTTP {exc.code} from Binance: {payload}", exc.code, payload)
                retryable = exc.code in (418,429) or 500 <= exc.code <= 599
                if not retryable or attempt >= self.retries: raise last_error from exc
                delay = self._retry_after(exc.headers)
            except (URLError, TimeoutError, OSError) as exc:
                last_error = exc
                if attempt >= self.retries:
                    raise BinanceAPIError(f"Network failure contacting Binance: {exc}") from exc
                delay = None
            if delay is None: delay = self.backoff_seconds * (2 ** attempt)
            self._sleep(delay)
        raise BinanceAPIError(f"Binance request failed: {last_error}")

    def get_server_time(self, market: str = "spot") -> datetime:
        path = "/api/v3/time" if market == "spot" else "/fapi/v1/time"
        return utc_datetime(int(self._request_json(market,path)["serverTime"]))

    def get_exchange_info(self, market: str = "spot"):
        path = "/api/v3/exchangeInfo" if market == "spot" else "/fapi/v1/exchangeInfo"
        payload = self._request_json(market,path)
        self._weight_limiter.update_from_exchange_info(payload)
        self.last_response_metadata["request_weight_limit_per_minute"] = (
            self._weight_limiter.effective_limit_per_minute)
        self.last_response_metadata["request_weight_safe_budget_per_minute"] = (
            self._weight_limiter.safe_limit_per_minute)
        return payload

    @staticmethod
    def _to_milliseconds(value: datetime | int) -> int:
        return value if isinstance(value,int) else int(utc_datetime(value).timestamp()*1000)

    def _parse_klines(self, symbol: str, interval: str, rows: list[list[Any]]) -> list[Candle]:
        candles = []
        for row in rows:
            if len(row) < 12: raise BinanceAPIError("Malformed kline row: expected 12 fields", payload=row)
            candles.append(Candle(
                symbol=symbol.upper(), interval=interval, open_time=utc_datetime(int(row[0])),
                close_time=utc_datetime(int(row[6])) if len(row)>6 else utc_datetime(int(row[0])),
                open=decimal_value(row[1]), high=decimal_value(row[2]), low=decimal_value(row[3]),
                close=decimal_value(row[4]), volume=decimal_value(row[5]),
                quote_volume=decimal_value(row[7]) if len(row)>7 else None,
                trades=int(row[8]) if len(row)>8 else None,
                taker_buy_base_volume=decimal_value(row[9]) if len(row)>9 else None,
                taker_buy_quote_volume=decimal_value(row[10]) if len(row)>10 else None))
        return candles

    def get_klines(self, symbol: str, interval: str = "1h", limit: int = 500,
                   market: str = "spot", start_time: datetime | int | None = None,
                   end_time: datetime | int | None = None) -> list[Candle]:
        maximum = 1000 if market == "spot" else 1500
        if not 1 <= limit <= maximum: raise ValueError(f"limit must be 1..{maximum} for {market}")
        path = "/api/v3/klines" if market == "spot" else "/fapi/v1/klines"
        params = {"symbol":symbol.upper(),"interval":interval,"limit":limit}
        if start_time is not None: params["startTime"] = self._to_milliseconds(start_time)
        if end_time is not None: params["endTime"] = self._to_milliseconds(end_time)
        rows = self._request_json(market,path,params)
        if not isinstance(rows,list): raise BinanceAPIError("Unexpected kline response type",payload=rows)
        return self._parse_klines(symbol,interval,rows)

    def get_historical_klines(self, symbol: str, interval: str, start_time: datetime | int,
                              end_time: datetime | int, market: str = "spot",
                              page_limit: int = 1000, max_pages: int = 1000):
        maximum = 1000 if market == "spot" else 1500
        if not 1 <= page_limit <= maximum: raise ValueError(f"page_limit must be 1..{maximum} for {market}")
        start_ms,end_ms = self._to_milliseconds(start_time),self._to_milliseconds(end_time)
        if end_ms <= start_ms: raise ValueError("end_time must be later than start_time")
        if max_pages < 1: raise ValueError("max_pages must be >= 1")
        cursor, pages, complete = start_ms, 0, False
        collected: dict[int,Candle] = {}
        # Conservative client-side chunk size; current USD-M kline docs specify
        # the row maximum but do not document a hard 200-day request-window cap.
        max_window = 200*24*60*60*1000 if market == "usdm" else end_ms-start_ms
        duplicates_removed = 0
        while cursor < end_ms and pages < max_pages:
            page_end = min(end_ms,cursor+max_window)
            rows = self.get_klines(symbol,interval,page_limit,market,cursor,page_end-1)
            pages += 1
            if not rows:
                cursor = page_end
                if cursor >= end_ms: complete = True
                continue
            for candle in rows:
                opened = self._to_milliseconds(candle.open_time)
                if start_ms <= opened < end_ms:
                    if opened in collected:
                        duplicates_removed += 1
                    collected[opened] = candle
            next_cursor = self._to_milliseconds(rows[-1].close_time)+1
            if next_cursor <= cursor:
                raise BinanceAPIError("Kline pagination made no forward progress")
            cursor = page_end if len(rows)<page_limit else next_cursor
            if cursor >= end_ms: complete = True
        metadata = PaginationMetadata(pages,len(collected),
            utc_datetime(start_ms).isoformat().replace("+00:00","Z"),
            utc_datetime(end_ms).isoformat().replace("+00:00","Z"),complete,duplicates_removed)
        return [collected[k] for k in sorted(collected)], metadata

    def get_24h_ticker(self, symbol: str | None = None, market: str = "spot"):
        path = "/api/v3/ticker/24hr" if market == "spot" else "/fapi/v1/ticker/24hr"
        return self._request_json(market,path,{"symbol":symbol.upper() if symbol else None})

    def get_premium_index(self, symbol: str | None = None):
        return self._request_json("usdm","/fapi/v1/premiumIndex",{"symbol":symbol.upper() if symbol else None})

    def get_open_interest(self, symbol: str):
        return self._request_json("usdm","/fapi/v1/openInterest",{"symbol":symbol.upper()})

    def get_open_interest_history(self, symbol: str, period: str = "1h", limit: int = 30):
        if not 1 <= limit <= 500: raise ValueError("open interest history limit must be 1..500")
        return self._request_json("usdm","/futures/data/openInterestHist",{"symbol":symbol.upper(),"period":period,"limit":limit})

    def get_funding_rate_history(self, symbol: str, limit: int = 1000,
                                 start_time: datetime | int | None = None,
                                 end_time: datetime | int | None = None):
        if not 1 <= limit <= 1000: raise ValueError("funding history limit must be 1..1000")
        return self._request_json("usdm","/fapi/v1/fundingRate",{
            "symbol":symbol.upper(),"limit":limit,
            "startTime":self._to_milliseconds(start_time) if start_time is not None else None,
            "endTime":self._to_milliseconds(end_time) if end_time is not None else None})

    def get_global_long_short_ratio(self, symbol: str, period: str = "1h", limit: int = 30):
        if not 1 <= limit <= 500: raise ValueError("long/short ratio limit must be 1..500")
        return self._request_json("usdm","/futures/data/globalLongShortAccountRatio",
                                  {"symbol":symbol.upper(),"period":period,"limit":limit})

    def get_basis(self, pair: str, contract_type: str = "PERPETUAL", period: str = "1h", limit: int = 30):
        if not 1 <= limit <= 500: raise ValueError("basis limit must be 1..500")
        return self._request_json("usdm","/futures/data/basis",
                                  {"pair":pair.upper(),"contractType":contract_type,"period":period,"limit":limit})

    def get_mark_price_klines(self, symbol: str, interval: str = "1h", limit: int = 500):
        if not 1 <= limit <= 1500: raise ValueError("limit must be 1..1500")
        return self._request_json("usdm","/fapi/v1/markPriceKlines",
                                  {"symbol":symbol.upper(),"interval":interval,"limit":limit})

    def get_index_price_klines(self, pair: str, interval: str = "1h", limit: int = 500):
        if not 1 <= limit <= 1500: raise ValueError("limit must be 1..1500")
        return self._request_json("usdm","/fapi/v1/indexPriceKlines",
                                  {"pair":pair.upper(),"interval":interval,"limit":limit})
