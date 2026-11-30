"""Adapter from Binance UTC-day evidence to localized PDF reports."""
from __future__ import annotations

from datetime import date, datetime, time, timedelta, timezone
from decimal import Decimal
from pathlib import Path
from typing import Any

from binance_data_engine.client import BinancePublicClient
from binance_data_engine.engine import CORE_SYMBOLS
from binance_data_engine.session import acquire_market_window

from .intraday import build_intraday_snapshot_pdf
from .account_exports import collect_binance_account_exports
from .context import collect_market_context
from .evidence import write_evidence_manifest
from .us_market_calendar import classify_us_equity_session
from .us_market_data import collect_us_market_snapshot
from .timezone import REPORT_TIMEZONE, LOCAL_TZ


def acquire_intraday_evidence(
    client: BinancePublicClient,
    cutoff_utc: datetime | None = None,
    interval: str = "1h",
    market: str = "spot",
    symbols: tuple[str, ...] = CORE_SYMBOLS,
    *,
    cutoff_local: datetime | None = None,
    report_date_local=None,
    now: datetime | None = None,
    account_export_directory: Path | str | None = None,
) -> dict[str, Any]:
    """Acquire [00:00 UTC, cutoff) for the cutoff's UTC calendar date.

    A Dominican local cutoff may be supplied for convenience, but it is
    converted to UTC before the reporting window is selected. Local timestamps
    are retained for display and filename compatibility only. The final
    unfinished candle is excluded while the exact requested cutoff is retained.
    """
    if cutoff_utc is not None and cutoff_local is not None:
        raise ValueError("Specify cutoff_utc or cutoff_local, not both")

    if cutoff_utc is not None:
        if (not isinstance(cutoff_utc, datetime) or cutoff_utc.tzinfo is None
                or cutoff_utc.utcoffset() != timedelta(0)):
            raise ValueError("cutoff_utc must be a timezone-aware UTC datetime")
        cutoff = cutoff_utc.astimezone(timezone.utc)
        cutoff_resolution = "explicit_utc_cutoff"
    elif cutoff_local is not None:
        cutoff_resolution = "explicit_local_cutoff"
        if not isinstance(cutoff_local, datetime):
            raise ValueError("cutoff_local must be a datetime")
        resolved_local = (
            cutoff_local.replace(tzinfo=LOCAL_TZ)
            if cutoff_local.tzinfo is None else cutoff_local.astimezone(LOCAL_TZ)
        )
        cutoff = resolved_local.astimezone(timezone.utc)
    else:
        cutoff_resolution = "execution_time_local_default"
        resolved_now = now or datetime.now(LOCAL_TZ)
        resolved_local = (
            resolved_now.replace(tzinfo=LOCAL_TZ)
            if resolved_now.tzinfo is None else resolved_now.astimezone(LOCAL_TZ)
        )
        cutoff = resolved_local.astimezone(timezone.utc)

    # At an exact UTC midnight, the cutoff closes the preceding UTC calendar day.
    report_date_utc = (
        (cutoff - timedelta(milliseconds=1)).date()
        if cutoff.time() == time.min else cutoff.date()
    )
    window_start_utc = datetime.combine(report_date_utc, time.min, tzinfo=timezone.utc)
    window_end_utc = cutoff
    day_end_utc = window_start_utc + timedelta(days=1)
    if window_end_utc <= window_start_utc or window_end_utc > day_end_utc:
        raise ValueError("The requested cutoff must define one UTC calendar-day window")
    is_partial = window_end_utc < day_end_utc

    cutoff_local_display = cutoff.astimezone(LOCAL_TZ)
    window_start_local = window_start_utc.astimezone(LOCAL_TZ)
    target_date = cutoff_local_display.date()
    if report_date_local is not None:
        if isinstance(report_date_local, str):
            try:
                report_date_local = date.fromisoformat(report_date_local)
            except ValueError as exc:
                raise ValueError("report_date_local must be an ISO-8601 date") from exc
        if (not isinstance(report_date_local, date) or isinstance(report_date_local, datetime)
                or report_date_local != target_date):
            raise ValueError("report_date_local must match the cutoff's Dominican local date")

    window_metadata = {
        "report_timezone": REPORT_TIMEZONE,
        "report_date_local": target_date.isoformat(),
        "requested_report_date_local": target_date.isoformat(),
        "report_date_utc": report_date_utc.isoformat(),
        "requested_report_date_utc": report_date_utc.isoformat(),
        "window_start_local": window_start_local.isoformat(),
        "cutoff_local": cutoff_local_display.isoformat(),
        "window_kind": "utc_calendar_day",
        "is_partial": is_partial,
        "window_semantics": "[start, cutoff)",
    }
    report = acquire_market_window(
        client=client,
        window_start_utc=window_start_utc,
        cutoff_utc=window_end_utc,
        interval=interval,
        market=market,
        symbols=symbols,
        window_metadata=window_metadata,
    )
    report.update({
        "cutoff_resolution": cutoff_resolution,
        "report_timezone": REPORT_TIMEZONE,
        "report_date_local": target_date.isoformat(),
        "requested_report_date_local": target_date.isoformat(),
        "report_date_utc": report_date_utc.isoformat(),
        "requested_report_date_utc": report_date_utc.isoformat(),
        "window_kind": "utc_calendar_day",
        "window_start_local": window_start_local.isoformat(),
        "cutoff_local": cutoff_local_display.isoformat(),
        "window_start_utc": window_start_utc.isoformat().replace("+00:00", "Z"),
        "cutoff_utc": window_end_utc.isoformat().replace("+00:00", "Z"),
        "window_semantics": "[start, cutoff)",
        "is_partial": is_partial,
    })
    if datetime.now(timezone.utc) < window_end_utc:
        raise ValueError("Local system clock is behind the requested cutoff; refusing to misstate generation time")

    context = collect_market_context(window_start_utc, window_end_utc)
    report.update(context)
    report["generated_at_utc"] = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
    report["news_context"] = context["news"]
    if market == "usdm":
        report["derivatives_context"] = {
            symbol: item.get("derivatives", {}) for symbol, item in report["symbols"].items()
        }
    account_evidence = collect_binance_account_exports(
        account_export_directory, window_start_utc, window_end_utc
    )
    report["binance_account_data"] = account_evidence
    report["binance_account_data_status"] = account_evidence["status"]
    report["us_equity_market_data_status"] = "not_integrated"
    calendar_evidence = classify_us_equity_session(window_end_utc)
    market_evidence = collect_us_market_snapshot(window_end_utc)
    report["us_equity_calendar"] = calendar_evidence
    report["us_equity_market_data"] = market_evidence
    report["us_equity_market_data_status"] = market_evidence["status"]
    report["us_equity_session_state"] = (
        calendar_evidence["session_state"] if calendar_evidence["status"] == "ok"
        else "not_available"
    )
    report["us_equity_calendar_reference"] = "exact_intraday_cutoff"
    report["comparison_basis"] = "Día calendario UTC; el cambio del ticker móvil de 24 horas se muestra por separado."
    report["limitations"] = (
        "La actividad de cuenta se importa solo desde CSV de historial de transacciones con esquema admitido. Sin exportaciones válidas no hay datos privados; este módulo no calcula patrimonio, PnL no realizado, costo base completo ni rentabilidad ajustada por flujos. "
        "Las cotizaciones bursátiles son best-effort desde Yahoo Finance, pueden estar retrasadas o incompletas y no constituyen un feed de ejecución; amplitud y líderes/rezagados por acción no están incluidos. El calendario XNYS clasifica horarios/feriados, pero no aporta precios. "
        + market_evidence.get("limitations", "No se suministraron limitaciones del proveedor bursátil.") + " "
        + account_evidence.get("limitations", "No se suministraron limitaciones de la exportación de cuenta.") + " "
        + context["context_limitations"]
    )
    bullish, bearish = [], []
    for symbol in ("BTCUSDT", "ETHUSDT"):
        candles = report["symbols"][symbol]["candles"]
        high = max(Decimal(candle["high"]) for candle in candles)
        low = min(Decimal(candle["low"]) for candle in candles)
        last = candles[-1]["close"]
        bullish.append(
            f"{symbol}: la continuación requiere aceptación por encima del máximo observado {format(high, 'f')}; "
            f"referencia de invalidación por debajo del mínimo observado {format(low, 'f')}. Última vela completamente cerrada: {last}."
        )
        bearish.append(
            f"{symbol}: la debilidad requiere aceptación por debajo del mínimo observado {format(low, 'f')}; "
            f"referencia de invalidación por encima del máximo observado {format(high, 'f')}. Última vela completamente cerrada: {last}."
        )
    report["bullish_scenario"] = " ".join(bullish) + " Solo niveles condicionales; no se infieren probabilidades ni objetivos."
    report["bearish_scenario"] = " ".join(bearish) + " Solo niveles condicionales; no se infieren probabilidades ni objetivos."
    report["risk_factors"] = (
        "Las rupturas falsas, los cambios de liquidez, la expansión de volatilidad, el spread/deslizamiento y los eventos "
        "no representados en los feeds configurados pueden invalidar estos niveles de referencia."
    )
    summary_points = [
        f"Ventana intradía UTC: {report_date_utc.isoformat()} desde 00:00 UTC hasta {window_end_utc.isoformat()} (corte exclusivo); "
        f"referencia local {window_start_local.isoformat()} a {cutoff_local_display.isoformat()} ({REPORT_TIMEZONE})."
    ]
    for symbol in ("BTCUSDT", "ETHUSDT"):
        item = report["symbols"][symbol]
        performance = item.get("performance") or {}
        change = performance.get("change_percent")
        change_text = f"{change}%" if change is not None else "no disponible"
        summary_points.append(
            f"{symbol}: variación observada desde 00:00 UTC {change_text}; "
            f"rango {performance.get('low', 'N/D')}–{performance.get('high', 'N/D')}; "
            f"último cierre completo {performance.get('close', 'N/D')}."
        )
    ticker_parts = []
    for symbol in ("BTCUSDT", "ETHUSDT"):
        ticker = report["symbols"][symbol].get("ticker_24h") or {}
        ticker_data = ticker.get("data", ticker) if isinstance(ticker, dict) else {}
        change_24h = ticker_data.get("priceChangePercent") if isinstance(ticker_data, dict) else None
        ticker_parts.append(f"{symbol}: {change_24h}%" if change_24h is not None else f"{symbol}: no disponible")
    summary_points.append(
        "Variación móvil de 24 horas, separada del rendimiento desde 00:00 UTC: " + "; ".join(ticker_parts) + "."
    )
    indicator_parts = []
    for symbol in ("BTCUSDT", "ETHUSDT"):
        item = report["symbols"][symbol]
        indicators = item.get("indicators") or {}
        indicator_parts.append(
            f"{symbol} EMA20={indicators.get('ema_20', 'N/D')}, "
            f"EMA50={indicators.get('ema_50', 'N/D')}, RSI14={indicators.get('rsi_14', 'N/D')} "
            f"({item.get('candle_count', 0)} velas UTC)"
        )
    summary_points.append("Indicadores y cobertura de velas: " + "; ".join(indicator_parts) + ".")
    feeds = report.get("context_sources") or []
    available_feeds = sum(1 for item in feeds if isinstance(item, dict) and item.get("status") == "ok")
    summary_points.append(
        f"Contexto macroeconómico/noticias: {available_feeds} de {len(feeds)} feeds consultados con estado correcto; "
        "los titulares son contexto, no prueba de causalidad."
    )
    market_items = [
        item for category in ("indices", "volatility", "rates", "dollar", "commodities")
        for item in market_evidence.get("groups", {}).get(category, [])
        if item.get("status") == "ok"
    ]
    market_highlights = [
        f"{item['name']} {item['last_price']:.4g}"
        + (f" ({item['change_percent']:+.2f}%)" if item.get("change_percent") is not None else "")
        for item in market_items[:5]
    ]
    sector_leaders = market_evidence.get("sector_leaders") or []
    sector_laggards = market_evidence.get("sector_laggards") or []
    sector_summary = (
        " Sectores líderes: " + ", ".join(
            f"{item['name']} {item['change_percent']:+.2f}%" for item in sector_leaders
        ) + "; rezagados: " + ", ".join(
            f"{item['name']} {item['change_percent']:+.2f}%" for item in sector_laggards
        ) + "."
        if sector_leaders or sector_laggards else " Rendimiento sectorial no disponible."
    )
    summary_points.append(
        f"Mercado estadounidense: {market_evidence['available_instruments']}/"
        f"{market_evidence['expected_instruments']} cotizaciones disponibles al corte; "
        + ("; ".join(market_highlights) if market_highlights else "sin cotizaciones verificables")
        + ". Estado XNYS: "
        + (f"{calendar_evidence['session_state']} ({calendar_evidence['as_of_et']}); "
           f"última sesión {calendar_evidence['last_completed_session_date']}; "
           f"próxima sesión {calendar_evidence['next_session_date']}."
           if calendar_evidence["status"] == "ok" else "calendario no disponible.")
        + f" Actividad de cuenta Binance: {account_evidence['events_in_window']} eventos en "
        f"{account_evidence['file_count']} archivos; estado {account_evidence['status']}. "
        + " Amplitud bursátil y líderes/rezagados por acción no disponibles; no se infiere patrimonio ni rentabilidad de cartera."
        + sector_summary
    )
    report["executive_summary"] = summary_points
    return report

def generate_intraday_snapshot_pdf(
    client: BinancePublicClient,
    cutoff_utc: datetime | None,
    output_directory: Path | str,
    interval: str = "1h",
    market: str = "spot",
    manifest_directory: Path | str | None = None,
    *,
    cutoff_local: datetime | None = None,
    account_export_directory: Path | str | None = None,
) -> Path:
    """Acquire, validate, and render a UTC-day intraday PDF."""
    evidence = acquire_intraday_evidence(
        client, cutoff_utc=cutoff_utc, interval=interval, market=market,
        cutoff_local=cutoff_local, account_export_directory=account_export_directory,
    )
    artifact = build_intraday_snapshot_pdf(evidence, output_directory)
    if manifest_directory is not None:
        try:
            write_evidence_manifest(evidence, "intraday", artifact, manifest_directory)
        except Exception:
            artifact.unlink(missing_ok=True)
            raise
    return artifact
