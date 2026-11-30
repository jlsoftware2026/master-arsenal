import math
import unittest
from datetime import datetime, timedelta, timezone
from decimal import Decimal

from binance_data_engine.engine import analyze_candles
from binance_data_engine.models import Candle


def reference_ema(values, period):
    if len(values) < period:
        return None
    current = sum(values[:period]) / period
    alpha = 2.0 / (period + 1)
    for value in values[period:]:
        current = value * alpha + current * (1.0 - alpha)
    return current


def reference_ema_series(values, period):
    result = [None] * len(values)
    if len(values) < period:
        return result
    current = sum(values[:period]) / period
    result[period - 1] = current
    alpha = 2.0 / (period + 1)
    for index in range(period, len(values)):
        current = values[index] * alpha + current * (1.0 - alpha)
        result[index] = current
    return result


def reference_rsi(values, period=14):
    changes = [values[i] - values[i - 1] for i in range(1, len(values))]
    gain = sum(max(change, 0.0) for change in changes[:period]) / period
    loss = sum(max(-change, 0.0) for change in changes[:period]) / period
    for change in changes[period:]:
        gain = (gain * (period - 1) + max(change, 0.0)) / period
        loss = (loss * (period - 1) + max(-change, 0.0)) / period
    if loss == 0:
        return 100.0 if gain > 0 else 50.0
    return 100.0 - 100.0 / (1.0 + gain / loss)


def reference_macd(values, fast=12, slow=26, signal=9):
    fast_values = reference_ema_series(values, fast)
    slow_values = reference_ema_series(values, slow)
    line = [a - b for a, b in zip(fast_values, slow_values)
            if a is not None and b is not None]
    signal_value = reference_ema(line, signal)
    return line[-1], signal_value, line[-1] - signal_value


def reference_atr(highs, lows, closes, period=14):
    true_ranges = []
    for index, (high, low) in enumerate(zip(highs, lows)):
        if index == 0:
            true_ranges.append(high - low)
        else:
            previous_close = closes[index - 1]
            true_ranges.append(max(
                high - low, abs(high - previous_close), abs(low - previous_close)))
    current = sum(true_ranges[:period]) / period
    for true_range in true_ranges[period:]:
        current = (current * (period - 1) + true_range) / period
    return current


def reference_bollinger(values, period=20, deviations=2.0):
    window = values[-period:]
    middle = sum(window) / period
    population_std = math.sqrt(sum((value - middle) ** 2 for value in window) / period)
    return middle, middle + deviations * population_std, middle - deviations * population_std


def build_series(symbol, base, trend, amplitude):
    candles = []
    start = datetime(2026, 1, 1, tzinfo=timezone.utc)
    for index in range(260):
        close = base + trend * index + amplitude * math.sin(index / 8.7) + amplitude * 0.23 * math.cos(index / 3.1)
        opening = close + 0.12 * math.sin(index / 2.9)
        high = max(opening, close) + 0.6 + 0.08 * abs(math.sin(index))
        low = min(opening, close) - 0.55 - 0.07 * abs(math.cos(index))
        volume = 1000.0 + (index % 19) * 17.0 + index * 0.4
        opened = start + timedelta(hours=index)
        candles.append(Candle(
            symbol=symbol, interval="1h", open_time=opened,
            close_time=opened + timedelta(hours=1) - timedelta(milliseconds=1),
            open=Decimal(f"{opening:.10f}"), high=Decimal(f"{high:.10f}"),
            low=Decimal(f"{low:.10f}"), close=Decimal(f"{close:.10f}"),
            volume=Decimal(f"{volume:.8f}"),
        ))
    return candles


class IndependentIndicatorReproducibilityTests(unittest.TestCase):
    def test_btcusdt_and_ethusdt_match_independent_recomputation(self):
        fixtures = [
            ("BTCUSDT", 50_000.0, 24.0, 135.0),
            ("ETHUSDT", 2_500.0, 1.7, 11.0),
        ]
        for symbol, base, trend, amplitude in fixtures:
            with self.subTest(symbol=symbol):
                candles = build_series(symbol, base, trend, amplitude)
                closes = [float(item.close) for item in candles]
                highs = [float(item.high) for item in candles]
                lows = [float(item.low) for item in candles]
                volumes = [float(item.volume) for item in candles]

                actual = analyze_candles(candles)
                expected_macd = reference_macd(closes)
                expected_bollinger = reference_bollinger(closes)
                expected = {
                    "ema_20": reference_ema(closes, 20),
                    "ema_50": reference_ema(closes, 50),
                    "ema_200": reference_ema(closes, 200),
                    "rsi_14": reference_rsi(closes, 14),
                    "macd": expected_macd,
                    "atr_14": reference_atr(highs, lows, closes, 14),
                    "bollinger_20": expected_bollinger,
                    "volume_sma_20": sum(volumes[-20:]) / 20,
                }
                for key in ("ema_20", "ema_50", "ema_200", "rsi_14", "atr_14", "volume_sma_20"):
                    self.assertAlmostEqual(actual[key], expected[key], places=9, msg=f"{symbol} {key}")
                for key, value in zip(("macd", "signal", "histogram"), expected["macd"]):
                    self.assertAlmostEqual(actual["macd"][key], value, places=9, msg=f"{symbol} MACD {key}")
                for key, value in zip(("middle", "upper", "lower"), expected["bollinger_20"]):
                    self.assertAlmostEqual(actual["bollinger_20"][key], value, places=9,
                                           msg=f"{symbol} Bollinger {key}")

    def test_indicator_formula_metadata_is_explicit(self):
        result = analyze_candles(build_series("BTCUSDT", 50_000.0, 24.0, 135.0))
        spec = result["indicator_specification"]
        self.assertEqual(spec["ema"]["seed"], "simple_moving_average")
        self.assertEqual(spec["rsi"]["smoothing"], "Wilder")
        self.assertEqual(spec["bollinger"]["standard_deviation"], "population")


if __name__ == "__main__":
    unittest.main()
