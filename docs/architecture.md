# MASTER ARSENAL — Architecture and Integration Contract

## Components
- **Binance Data Engine:** shared public read-only acquisition, normalization, validation, and technical-indicator calculations.
- **Opening report skill:** analyzes the previous completed market session.
- **Closing report skill:** analyzes the session that has just closed.
- **Intraday snapshot skill:** analyzes the UTC day from 00:00 through the requested/current cutoff.
- **Audit skill:** independently checks the other skills and their evidence.

## Data and time
- Binance is the primary market-data source.
- BTCUSDT and ETHUSDT are mandatory for core market reports.
- Normalize timestamps to timezone-aware UTC values at ingestion.
- Use half-open time windows [start, end) for historical acquisition.
- Preserve source, symbol, interval, retrieval time, requested window, and pagination/completeness metadata.
- Never silently fill missing candles or convert missing data into a market signal.

## Validation
Validate OHLC relationships, positive prices, non-negative volumes, timestamp ordering, duplicate candles, expected cadence, and response completeness. Surface gaps and partial acquisition in report evidence.

## Safety boundary
The engine is public read-only market-data infrastructure. It must not place orders, manage accounts, request API secrets, or execute trades.

## Reporting contract
Each of the four skills generates a detailed PDF as its required deliverable. If PDF generation is unavailable or fails, report the blocker; do not substitute chat text or another format and do not claim a PDF was produced.

The engine does not decide the reporting window, generate forecasts, write PDFs, or certify its own correctness. Each skill owns its analysis and report logic; the audit skill independently reviews it.

## Forecasting and uncertainty
Forecasts must be scenario-based, evidence-linked, and explicitly uncertain. Include both bullish/long and bearish/short cases, assumptions, invalidation conditions, and risk factors. Do not present a forecast as a guaranteed outcome.

## Current implementation
The initial read-only REST client, candle validation, indicators, snapshot orchestration, and CLI are implemented in this branch. See [Binance API contract](binance-api-contract.md) and [implementation status](implementation-status.md) for endpoint scope, test results, and outstanding validation.

## Binance engine acquisition and normalization contract
- Historical Spot and USDⓈ-M candle acquisition uses [start, end) semantics, millisecond UTC boundaries, endpoint-specific page limits, request-weight estimates, bounded retry/backoff, and forward-progress checks.
- The shared client deduplicates overlapping pages by candle open time and records pages, unique returned candles, duplicate removals, and complete/incomplete acquisition state. A page-cap stop is never labeled complete.
- A conservative per-client rolling request-weight budget uses published exchangeInfo limits when available and reconciles X-MBX-USED-WEIGHT response headers with local requests sent after each observation. A separate five-minute route governor covers the documented USDⓈ-M funding-rate, historical open-interest, and global account-ratio quotas. These are local per-client budgets, not IP-wide reservations; unrelated processes sharing the IP remain outside the local governor.
- USDⓈ-M Futures context is normalized into Decimal-preserving, UTC-stamped records for premium index/mark/index prices, funding history, current/historical open interest, global account long/short ratios, basis, and mark/index price candles. The original response is retained alongside the normalized representation.
- Global long/short account ratio means all trader accounts; it must not be described as top-trader positioning. Top-trader endpoints requiring API-key headers remain excluded from public-only operation.
- Liquidation totals must not be inferred from incomplete event streams. If a complete supported dataset is unavailable, the Futures context must explicitly say so.
- Indicator outputs carry their exact periods and formula conventions. Independent BTCUSDT and ETHUSDT fixture tests recompute EMA, RSI, MACD, ATR, Bollinger Bands, and volume SMA without calling production indicator functions.
- Revisión consumes both raw and normalized Futures evidence, request/response metadata, pagination completeness/duplicate counts, indicator specifications, and independent recalculation results. It must not treat an HTTP-success response or a passing offline fixture as live-data verification.
- Every persisted snapshot is accompanied by a manifest containing a SHA-256 and byte-size check. Revisión must verify the bundle before relying on its contents and preserve the manifest, original JSON, and verification result as audit evidence.
- The four skill identities and reporting windows remain separate: Apertura uses the previous completed local calendar session; Cierre uses the just-closed/current partial session; Momento uses 00:00 UTC through its exact cutoff; Revisión independently audits all three.
- **Window-specification discrepancy to resolve:** the Momento skill file and report composer currently describe Dominican local midnight, while the engine integration target in this contract is 00:00 UTC. The skill files were not changed in this implementation pass; do not certify Momento's window until this discrepancy is reconciled.
