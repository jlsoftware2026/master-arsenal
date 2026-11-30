# Binance API contract

## Official references
- [Binance Spot REST API](https://developers.binance.com/en/docs/products/spot/rest-api)
- [Binance USDⓈ-M Futures documentation](https://developers.binance.com/en/docs/products/derivatives-trading-usds-futures/Introduction)
- [Binance API catalog](https://developers.binance.com/en/docs/catalog)

The endpoint catalog and parameters can change. Re-check the official documentation before production releases.

## Hosts and access
- Spot public market data: https://data-api.binance.vision
- USDⓈ-M Futures public market data: https://fapi.binance.com
- All current engine requests are HTTP GET only. No API key, secret, signature, account endpoint, order endpoint, or trading method is implemented.

## Implemented endpoints
| Data | Market | Endpoint |
|---|---|---|
| Server time | Spot | GET /api/v3/time |
| Server time | USDⓈ-M | GET /fapi/v1/time |
| Exchange information | Spot / USDⓈ-M | GET /api/v3/exchangeInfo / GET /fapi/v1/exchangeInfo |
| Candles | Spot / USDⓈ-M | GET /api/v3/klines / GET /fapi/v1/klines |
| 24-hour ticker | Spot / USDⓈ-M | GET /api/v3/ticker/24hr / GET /fapi/v1/ticker/24hr |
| Mark/index premium | USDⓈ-M | GET /fapi/v1/premiumIndex |
| Current open interest | USDⓈ-M | GET /fapi/v1/openInterest |
| Historical open interest | USDⓈ-M | GET /futures/data/openInterestHist |
| Funding history | USDⓈ-M | GET /fapi/v1/fundingRate |
| Global long/short account ratio | USDⓈ-M | GET /futures/data/globalLongShortAccountRatio |
| Basis | USDⓈ-M | GET /futures/data/basis |
| Mark-price candles | USDⓈ-M | GET /fapi/v1/markPriceKlines |
| Index-price candles | USDⓈ-M | GET /fapi/v1/indexPriceKlines |

Historical open-interest and positioning statistics are time-limited by Binance (currently documented as latest 30 days for relevant statistics endpoints). The snapshot records endpoint errors as unavailable data; it does not fabricate or backfill missing values.

## Request behavior
- Timestamps are sent and interpreted as Unix milliseconds; returned candle times are timezone-aware UTC.
- Historical kline windows are half-open [start, end); request endTime is end_ms - 1 because Binance uses an inclusive end boundary.
- Spot kline page limit is capped at 1,000; USDⓈ-M Futures standard, mark-price, and index-price kline page limits are capped at 1,500. Spot klines carry IP weight 2; USDⓈ-M kline weights are 1/2/5/10 across the documented limit tiers.
- USDⓈ-M Futures historical kline requests are chunked to at most 200 days per request.
- Pagination deduplicates by candle open time, requires forward progress, and reports page count and completeness.
- HTTP 418/429 and transient 5xx/network errors receive bounded retries. Retry-After is honored when present; otherwise exponential backoff is used.
- Successful responses retain available used-weight headers and retrieval timestamps.

## Reporting-window adapters
- **Apertura** retains the previous completed Dominican local calendar session.
- **Cierre** retains the just-closed/current Dominican local calendar session and exact cutoff.
- **Momento** uses the UTC calendar date containing the cutoff and acquires the half-open window `[00:00 UTC, cutoff_utc)`. A supplied Dominican local cutoff is converted to UTC before the window is selected. If the cutoff is exactly 00:00 UTC, the preceding UTC day is treated as complete.
- Dominican local timestamps are preserved for display and the existing local-date PDF filename. They do not determine Momento's Binance acquisition start.
- The exact requested cutoff is preserved; the final unfinished candle is excluded and `data_cutoff_utc` records the last fully closed interval boundary. Indicator warm-up candles remain separate from report-window statistics.
- **Revisión** independently verifies the UTC start date, cutoff, raw candles, pagination completeness, indicator recalculation, and PDF/evidence-manifest integrity.

## Caveats
- A successful HTTP response does not prove the data is complete, fresh enough for a specific report, or free of candle gaps. Validation warnings must be reviewed by the report skill.
- A live endpoint can reject a symbol, period, or market-specific parameter. Such a result must remain explicitly unavailable.
- The engine does not implement WebSocket streaming, a complete historical liquidation ledger, or a PDF renderer.

## Request-weight governance
- Spot GET /api/v3/klines has IP request weight 2.
- USDⓈ-M GET /fapi/v1/klines, mark-price klines, and index-price klines use documented limit tiers: 1 for limits 1–99, 2 for 100–499, 5 for 500–1,000, and 10 for 1,001–1,500.
- The client applies a conservative per-instance 60-second rolling budget (default ceiling 1,200 weight/minute with a 20% reserve). exchangeInfo.rateLimits can lower that ceiling; response X-MBX-USED-WEIGHT-* headers provide an IP-wide usage signal and are treated as an external-use floor.
- This is a conservative per-client guard, not an IP-wide reservation: other programs on the same public IP also consume quota. Binance remains authoritative and HTTP 429/418 responses continue through bounded retry/backoff with Retry-After when present.
- The 200-day USDⓈ-M chunk size is a conservative client-side pagination chunk; the current endpoint reference documents a 1,500-row maximum but does not state a 200-day maximum for /fapi/v1/klines.
- A second conservative per-client 5-minute route governor applies the documented special quotas: /fapi/v1/fundingRate with limit <= 200 shares 500 requests/5 minutes with /fapi/v1/fundingInfo; fundingRate with limit > 200 is limited to 100 requests/5 minutes; /futures/data/openInterestHist and /futures/data/globalLongShortAccountRatio each have 1,000 requests/5 minutes. The same 20% reserve is applied, and every retry attempt consumes a route slot. This local governor cannot observe unrelated programs on the same IP; Binance response headers and HTTP 429/418 remain authoritative.
- Additional implemented single-symbol endpoint estimates: Spot exchangeInfo 20, Spot 24-hour ticker 2 (80 without a symbol), USDⓈ-M 24-hour ticker 1 (40 without a symbol), and USDⓈ-M premiumIndex 1 (10 without a symbol).

## Normalized USDⓈ-M Futures data
- The engine keeps each original Binance response under data and adds a JSON-safe normalized representation under normalized. Numeric strings are parsed as Decimal and serialized back to decimal strings; millisecond timestamps become UTC ISO-8601 strings.
- Current premium-index context separates mark price, index price, estimated settle price, latest funding rate, interest rate, next funding time, and observation time.
- Funding records preserve the fractional fundingRate, associated markPrice when present, fundingTime, and rateType (Regular or Special). A rate of 0.0001 remains 0.0001 internally; presentation layers may format it as 0.01%. Funding history accepts inclusive startTime/endTime filters and returns at most 1,000 records per request; Binance does not publish a fixed historical-retention cutoff in this endpoint description.
- Current open interest and historical sumOpenInterest / sumOpenInterestValue are preserved as separate Binance fields without assuming contract-unit conversions. Historical OI statistics are limited to 500 records and the latest month; no-trade periods are omitted rather than backfilled. The endpoint's published route quota is 1,000 requests per 5 minutes.
- Global long/short account ratios represent all traders' accounts, not top-trader positions. longAccount and shortAccount remain fractions; longShortRatio remains the reported ratio. The endpoint returns at most 500 records from the latest 30 days and has a published route quota of 1,000 requests per 5 minutes.
- Basis records preserve absolute basis, basisRate, annualizedBasisRate, indexPrice, futuresPrice, contractType, and period-start timestamp as distinct fields. Rates are not multiplied or relabeled as percentages. The USDⓈ-M endpoint returns at most 500 records from the latest 30 days and has IP request weight 0.
- Mark-price and index-price klines are normalized as price-only candles with UTC open/close times and Decimal OHLC values.
- Liquidation data is explicitly marked unavailable in this REST snapshot. The engine does not infer aggregate liquidations from incomplete or partial event streams.

## Indicator reproducibility contract
- EMA periods 20/50/200 use an initial simple-moving-average seed followed by the standard 2/(period+1) recursion.
- RSI(14) and ATR(14) use Wilder smoothing. The first ATR true range is high minus low.
- MACD uses EMA(12) minus EMA(26), with EMA(9) signal; each EMA is SMA-seeded.
- Bollinger(20, 2) uses population standard deviation (denominator 20), not sample standard deviation.
- Volume SMA period is 20. These calculation details are embedded in every indicator result for audit/reproduction.
- Independent fixture tests recompute BTCUSDT and ETHUSDT indicators without importing the production indicator functions. They verify formula parity, not live market-data accuracy.
- Pagination metadata reports how many duplicate candle open-times were removed across overlapping pages; hitting max_pages leaves complete=false.


## Persistence and retrieval provenance
- The CLI writes a convenient latest snapshot JSON atomically and, by default, also creates an immutable evidence bundle under the user's persistent workspace data directory.
- Each bundle contains `snapshot.json` and `manifest.json`. The manifest records the snapshot SHA-256, byte size, market, interval, symbol set, requested window when available, server/generated/persisted UTC times, top-level provenance, pagination metadata, endpoint status, normalization status, and response metadata.
- Raw Binance endpoint responses and normalized Futures records remain together in `snapshot.json`; the manifest is a compact retrieval index, not a replacement for source evidence.
- Bundle publication uses a temporary directory on the same filesystem followed by a directory rename. Existing bundles are not overwritten.
- Run `ma-binance verify-evidence <bundle-directory>` to recompute the snapshot SHA-256 and byte size before Revisión consumes the evidence.
- On Windows the default evidence root is `%LOCALAPPDATA%\MASTER-ARSENAL\workspace\data\evidence`. On other platforms the default is `./evidence`. Override with `--evidence-dir`; `--no-evidence` disables bundle creation explicitly.
