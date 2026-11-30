# Implementation status

Last updated: 2026-11-30

## Implemented in this branch
- Read-only Spot and USDⓈ-M Futures public REST client.
- UTC timestamp normalization and Decimal-based OHLCV candle model.
- Bounded retries for HTTP 418/429, transient 5xx, and network errors.
- Retry-After support and response weight/retrieval metadata capture.
- Spot/Futures kline retrieval and historical pagination with half-open [start, end) boundaries.
- Futures 200-day historical kline request chunking.
- Duplicate suppression, pagination progress guard, and incomplete-page metadata.
- Candle validation for OHLC, price/volume signs, timestamp ordering, duplicates, and fixed-interval gaps.
- EMA, SMA, RSI, MACD, ATR, and Bollinger calculations with explicit warm-up nulls.
- Snapshot orchestration requiring BTCUSDT and ETHUSDT.
- 24-hour ticker, mark/index premium, current/historical open interest, funding history, global long/short ratio, basis, mark-price and index-price candle methods.
- CLI snapshot command; JSON output only (the four report skills still own PDF production).

## Offline verification
Command:
`python -m unittest discover -s binance_data_engine/tests -v`

Result on the local development environment: **26 tests passed**. Tests use controlled fixtures and mocked HTTP responses. They cover parsing, UTC normalization, OHLC validation, gap detection, indicator warm-up, retry behavior, Spot/Futures page limits, half-open pagination, and Futures 200-day chunking.

Additional local checks:
- Editable package installation succeeded with `--no-build-isolation` using the already-installed setuptools.
- CLI help command succeeded.
- Live Spot and Futures connectivity attempts could not complete because the execution environment could not resolve external DNS (network unavailable). This is an environment limitation, not a passing live test. A manual GitHub Actions workflow, `Binance live smoke test`, is available under Actions → Binance live smoke test → Run workflow; it probes server time, BTCUSDT/ETHUSDT candles and 24h tickers, plus basic Futures premium index and open interest.

## Not yet validated
- Live Binance API connectivity from this execution environment.
- Live endpoint schemas and access behavior for every Futures metric.
- End-to-end snapshot against current BTCUSDT and ETHUSDT exchange responses.
- The first request-weight-only commit passed the four-platform Python test matrix; the expanded Futures/indicator/pagination head is under its own GitHub Actions validation run.
- Persistence of long-running historical candle archives or a database-backed retrieval index.
- PDF generation, chart rendering, and full report-skill execution.
- Exact parity with the original Claude .skill files. Their original detailed parameters/checklists have not been recovered.

## Momento UTC-day adapter update — 2026-11-30
- The report-engine acquisition path now selects 00:00 UTC on the cutoff's UTC calendar date; local cutoff input is converted to UTC and retained only as presentation metadata.
- Exact cutoff and last fully closed candle boundary remain separate. Incomplete final intervals are excluded.
- PDF input validation and Revisión manifest checks now verify `report_date_utc`, `window_kind=utc_calendar_day`, and the UTC midnight boundary.
- Apertura and Cierre retain their existing Dominican local-calendar windows; no reporting module was merged or redefined.
- Automated offline verification for this change is pending the current GitHub Actions run. No live Binance integration is claimed by this change.

## Release posture
This is an initial implementation candidate, not production-certified. Do not use its output as a trading signal without independent review, live data verification, and risk controls.

## Request-weight governance update — 2026-11-30
- Added endpoint-specific weight estimates for Spot klines and USDⓈ-M standard/mark/index klines.
- Added a conservative per-client 60-second rolling request-weight budget, response-header observation, and exchangeInfo rate-limit ceiling reduction.
- Offline tests added for weight tiers, local budget rollover, response-header feedback, and exchange-info limit parsing.
- Cross-process/IP-wide quota coordination remains unimplemented; the governors can reserve capacity only for requests issued through this client instance. Live Binance verification remains separate from fixture tests.

## USDⓈ-M Futures normalization update — 2026-11-30
- Added typed, Decimal-preserving normalization for current premium index, current/historical open interest, funding history, global account positioning, basis, and mark/index price klines.
- Snapshot keeps the original endpoint payload and adds a normalized representation with UTC timestamps and explicit endpoint provenance.
- Global positioning is explicitly labeled as all-trader account data; no top-trader API-key endpoints are used.
- Liquidation history remains explicitly unavailable rather than inferred.
- Offline schema fixtures are added; live Futures endpoint integration remains untested in this run.

## Indicator reproducibility update — 2026-11-30
- Added independent reference recomputation for BTCUSDT and ETHUSDT across EMA, RSI, MACD, ATR, Bollinger Bands, and volume SMA.
- Embedded the implemented calculation parameters and smoothing/standard-deviation conventions in each indicator result.
- These are deterministic offline reproducibility tests; they do not validate live Binance candles or forecasting performance.
- Pagination metadata now records duplicate removals and preserves an explicit incomplete flag when the configured page cap is reached.
- The architecture integration contract now explicitly requires raw-plus-normalized Futures evidence, page-overlap/completeness metadata, formula metadata, and independent Revisión recalculation.


## Persistence and retrieval provenance update — 2026-11-30
- Added atomic JSON output and immutable per-run evidence directories containing `snapshot.json` and `manifest.json`.
- Each manifest records SHA-256, byte size, UTC generation/server/persistence times, report-window fields, symbol set, top-level provenance, pagination, response metadata, and Futures endpoint/normalization status.
- Added `ma-binance verify-evidence <bundle-directory>` to detect missing or modified snapshot bytes before audit.
- Raw and normalized endpoint payloads remain in the snapshot; the manifest is an index and integrity record, not a replacement for source evidence.
- This does not yet implement a database or long-term paginated market-history archive.


## Endpoint quota reconciliation update — 2026-11-30
- Corrected request-weight header reconciliation: local requests made after the latest X-MBX-USED-WEIGHT-1M observation are added to that observed IP baseline rather than hidden by a max(local, header) comparison.
- Added five-minute route governors for the documented USDⓈ-M funding-rate, historical open-interest, and global account-ratio quotas. Funding-rate requests with limit <=200 share the fundingInfo quota group; requests with limit >200 use the separate 100/5-minute quota.
- Every retry attempt consumes a route-quota slot. A 20% reserve is maintained by default.
- Offline tests cover header-baseline reconciliation, route-group selection, quota waiting, and provenance metadata. The governor is per client and cannot account for unrelated processes sharing the same IP.


## Portable Windows package workflow — 2026-11-30
- The Windows packaging workflow creates a versioned portable ZIP from the self-contained Local Engine and Binance Engine folders.
- Before upload, it extracts the ZIP, checks the embedded release-manifest version against `pyproject.toml`, verifies every recorded payload SHA-256, and runs packaged Local Engine, Binance Engine, and `verify-evidence` CLI smoke checks.
- The uploaded artifact includes the portable ZIP, the Inno Setup installer, and a SHA256 manifest covering both distributables. The workflow must pass on both Windows runner versions before the artifact is treated as verified.
