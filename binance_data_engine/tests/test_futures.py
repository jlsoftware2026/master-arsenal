import unittest
from decimal import Decimal

from binance_data_engine.engine import acquire_derivatives_context
from binance_data_engine.futures import (
    FuturesDataSchemaError,
    normalize_basis_history,
    normalize_funding_history,
    normalize_global_long_short_ratio,
    normalize_open_interest,
    normalize_open_interest_history,
    normalize_premium_index,
    normalize_price_klines,
)

TS = 1_700_000_000_000
CANDLE = [TS, "100", "101", "99", "100.5", "0", TS + 59_999, "0", 0, "0", "0", "0"]


class FuturesNormalizationTests(unittest.TestCase):
    def test_premium_index_uses_decimal_and_utc(self):
        item = normalize_premium_index({
            "symbol": "btcusdt", "markPrice": "100.1000", "indexPrice": "100.0000",
            "estimatedSettlePrice": "100.0500", "lastFundingRate": "0.0001",
            "interestRate": "0.0001", "nextFundingTime": TS + 28_800_000, "time": TS,
        })
        self.assertEqual(item.symbol, "BTCUSDT")
        self.assertEqual(item.mark_price, Decimal("100.1000"))
        self.assertEqual(item.last_funding_rate, Decimal("0.0001"))
        self.assertEqual(item.observed_at_utc.isoformat(), "2023-11-14T22:13:20+00:00")
        self.assertTrue(item.to_dict()["next_funding_time_utc"].endswith("Z"))

    def test_current_open_interest_preserves_reported_quantity(self):
        item = normalize_open_interest({
            "symbol": "BTCUSDT", "openInterest": "12.345000", "time": TS,
        })
        self.assertEqual(item.open_interest, Decimal("12.345000"))
        self.assertEqual(item.to_dict()["open_interest"], "12.345000")

    def test_funding_history_is_sorted_and_rate_type_is_preserved(self):
        rows = [
            {"symbol": "BTCUSDT", "fundingRate": "-0.0002", "fundingTime": TS + 8_000,
             "markPrice": "101.0", "rateType": "Special"},
            {"symbol": "BTCUSDT", "fundingRate": "0.0001", "fundingTime": TS,
             "markPrice": "100.0", "rateType": "Regular"},
        ]
        records = normalize_funding_history(rows)
        self.assertEqual(len(records), 2)
        self.assertEqual(records[0].funding_rate, Decimal("0.0001"))
        self.assertEqual(records[1].rate_type, "Special")
        self.assertEqual(records[0].to_dict()["funding_rate"], "0.0001")

    def test_open_interest_history_keeps_quantity_and_value_separate(self):
        records = normalize_open_interest_history([{
            "symbol": "BTCUSDT", "sumOpenInterest": "100.5",
            "sumOpenInterestValue": "10050.0", "CMCCirculatingSupply": "19000000",
            "timestamp": TS,
        }])
        self.assertEqual(records[0].sum_open_interest, Decimal("100.5"))
        self.assertEqual(records[0].sum_open_interest_value, Decimal("10050.0"))
        self.assertEqual(records[0].cmc_circulating_supply, Decimal("19000000"))

    def test_global_ratio_is_labeled_all_trader_accounts(self):
        records = normalize_global_long_short_ratio([{
            "symbol": "BTCUSDT", "longShortRatio": "1.5",
            "longAccount": "0.6", "shortAccount": "0.4", "timestamp": TS,
        }])
        self.assertEqual(records[0].population, "all_traders_global_accounts")
        self.assertEqual(records[0].long_account_fraction, Decimal("0.6"))
        self.assertEqual(records[0].long_short_ratio, Decimal("1.5"))

    def test_basis_keeps_absolute_basis_and_fractional_rates_distinct(self):
        records = normalize_basis_history([{
            "pair": "BTCUSDT", "contractType": "PERPETUAL",
            "indexPrice": "100", "futuresPrice": "101",
            "basisRate": "0.01", "annualizedBasisRate": "0.11",
            "basis": "1", "timestamp": TS,
        }])
        self.assertEqual(records[0].basis, Decimal("1"))
        self.assertEqual(records[0].basis_rate, Decimal("0.01"))
        self.assertEqual(records[0].annualized_basis_rate, Decimal("0.11"))
        missing_annualized = normalize_basis_history([{
            "pair": "BTCUSDT", "contractType": "PERPETUAL",
            "indexPrice": "100", "futuresPrice": "101",
            "basisRate": "0.01", "annualizedBasisRate": "",
            "basis": "1", "timestamp": TS,
        }])
        self.assertIsNone(missing_annualized[0].annualized_basis_rate)

    def test_mark_and_index_price_klines_normalize_as_price_only_bars(self):
        records = normalize_price_klines([CANDLE], "BTCUSDT", "1m", "mark_price")
        self.assertEqual(records[0].series_type, "mark_price")
        self.assertEqual(records[0].close, Decimal("100.5"))
        self.assertEqual(records[0].to_dict()["open_time_utc"], "2023-11-14T22:13:20Z")

    def test_invalid_schema_and_duplicate_price_kline_are_rejected(self):
        with self.assertRaises(FuturesDataSchemaError):
            normalize_funding_history([{"symbol": "BTCUSDT", "fundingTime": TS}])
        with self.assertRaises(FuturesDataSchemaError):
            normalize_price_klines([CANDLE, CANDLE], "BTCUSDT", "1m", "index_price")

    def test_derivatives_context_preserves_raw_and_adds_normalized_data(self):
        class StubClient:
            last_response_metadata = {"http_status": 200}
            def __init__(self):
                self.basis_pair = None
                self.index_pair = None
                self.mark_limit = None
                self.index_limit = None
            def get_premium_index(self, symbol):
                return {"symbol": symbol, "markPrice": "100", "indexPrice": "99",
                        "estimatedSettlePrice": "100", "lastFundingRate": "0.0001",
                        "interestRate": "0.0001", "nextFundingTime": TS + 28_800_000, "time": TS}
            def get_open_interest(self, symbol):
                return {"symbol": symbol, "openInterest": "10", "time": TS}
            def get_open_interest_history(self, symbol, period, limit):
                return [{"symbol": symbol, "sumOpenInterest": "10",
                         "sumOpenInterestValue": "1000", "timestamp": TS}]
            def get_funding_rate_history(self, symbol, limit):
                return [{"symbol": symbol, "fundingRate": "0.0001",
                         "fundingTime": TS, "markPrice": "100", "rateType": "Regular"}]
            def get_global_long_short_ratio(self, symbol, period, limit):
                return [{"symbol": symbol, "longShortRatio": "1.2",
                         "longAccount": "0.55", "shortAccount": "0.45", "timestamp": TS}]
            def get_basis(self, pair, contract_type, period, limit):
                self.basis_pair = pair
                return [{"pair": pair, "contractType": contract_type, "indexPrice": "99",
                         "futuresPrice": "100", "basisRate": "0.01",
                         "annualizedBasisRate": "0.1", "basis": "1", "timestamp": TS}]
            def get_mark_price_klines(self, symbol, interval, limit):
                self.mark_limit = limit
                return [CANDLE]
            def get_index_price_klines(self, pair, interval, limit):
                self.index_pair = pair
                self.index_limit = limit
                return [CANDLE]
        client = StubClient()
        context = acquire_derivatives_context(client, "BTCUSDT", price_kline_limit=123)
        self.assertEqual(context["premium_index"]["status"], "ok")
        self.assertEqual(context["premium_index"]["normalization_status"], "ok")
        self.assertEqual(context["premium_index"]["data"]["markPrice"], "100")
        self.assertEqual(context["premium_index"]["normalized"]["mark_price"], "100")
        self.assertEqual(context["funding_rate_history"]["normalized"][0]["funding_rate"], "0.0001")
        self.assertEqual(client.basis_pair, "BTCUSDT")
        self.assertEqual(client.index_pair, "BTCUSDT")
        self.assertEqual(client.mark_limit, 123)
        self.assertEqual(client.index_limit, 123)
        self.assertEqual(context["liquidations"]["status"], "unavailable")


if __name__ == "__main__":
    unittest.main()
