import json
import unittest
from datetime import timezone
from email.message import Message
from io import BytesIO
from binance_data_engine.client import BinanceAPIError,BinancePublicClient,EndpointRateLimiter

def row(open_ms,close_ms,price="100"):
    return [open_ms,price,"105","95",price,"12",close_ms,"1200",5,"6","600","0"]

class FakeResponse:
    def __init__(self,payload,headers=None,status=200):
        self.payload=json.dumps(payload).encode(); self.headers=Message()
        for k,v in (headers or {}).items(): self.headers[k]=v
        self.status=status
    def __enter__(self): return self
    def __exit__(self,*args): return False
    def read(self): return self.payload

class ClientTests(unittest.TestCase):

    def test_endpoint_specific_kline_request_weights(self):
        weight = BinancePublicClient._request_weight
        self.assertEqual(weight("spot", "/api/v3/klines", {"limit": 1000}), 2)
        tiers = [(1,1),(99,1),(100,2),(499,2),(500,5),(1000,5),(1001,10),(1500,10)]
        for limit, expected in tiers:
            with self.subTest(limit=limit):
                self.assertEqual(weight("usdm", "/fapi/v1/klines", {"limit": limit}), expected)
                self.assertEqual(weight("usdm", "/fapi/v1/markPriceKlines", {"limit": limit}), expected)

    def test_request_weight_governor_waits_before_exceeding_local_budget(self):
        class Clock:
            now = 0.0
            def monotonic(self): return self.now
            def sleep(self, seconds): self.now += seconds
        clock = Clock()
        c = BinancePublicClient(
            opener=lambda *a,**k: FakeResponse([]), sleep=clock.sleep,
            monotonic=clock.monotonic, request_weight_limit_per_minute=20,
            request_weight_reserve_fraction=0.8)
        for _ in range(8):
            c.get_klines("BTCUSDT", "1m", limit=1000)
        self.assertEqual(clock.now, 0.0)
        c.get_klines("BTCUSDT", "1m", limit=1000)
        self.assertGreaterEqual(clock.now, 60.0)

    def test_response_weight_header_influences_next_request(self):
        class Clock:
            now = 0.0
            def monotonic(self): return self.now
            def sleep(self, seconds): self.now += seconds
        clock = Clock()
        calls = 0
        def opener(req, timeout):
            nonlocal calls
            calls += 1
            headers = {"X-MBX-USED-WEIGHT-1M": "16"} if calls == 1 else {}
            return FakeResponse([], headers=headers)
        c = BinancePublicClient(
            opener=opener, sleep=clock.sleep, monotonic=clock.monotonic,
            request_weight_limit_per_minute=20, request_weight_reserve_fraction=0.8)
        c.get_klines("BTCUSDT", "1m", limit=1000)
        c.get_klines("BTCUSDT", "1m", limit=1000)
        self.assertGreaterEqual(clock.now, 60.0)
        self.assertEqual(c.last_response_metadata["estimated_request_weight"], 2)


    def test_response_header_baseline_includes_later_local_requests(self):
        class Clock:
            now = 0.0
            def monotonic(self): return self.now
            def sleep(self, seconds): self.now += seconds
        clock = Clock()
        calls = 0
        def opener(req, timeout):
            nonlocal calls
            calls += 1
            headers = {"X-MBX-USED-WEIGHT-1M": "14"} if calls == 1 else {}
            return FakeResponse([], headers=headers)
        c = BinancePublicClient(
            opener=opener, sleep=clock.sleep, monotonic=clock.monotonic,
            request_weight_limit_per_minute=20, request_weight_reserve_fraction=0.8)
        c.get_klines("BTCUSDT", "1m", limit=1000)
        c.get_klines("BTCUSDT", "1m", limit=1000)
        c.get_klines("BTCUSDT", "1m", limit=1000)
        self.assertGreaterEqual(clock.now, 60.0)

    def test_documented_futures_route_quota_groups(self):
        limiter = EndpointRateLimiter()
        small = limiter.rule_for("usdm", "/fapi/v1/fundingRate", {"limit": 200})
        funding_info = limiter.rule_for("usdm", "/fapi/v1/fundingInfo", {})
        large = limiter.rule_for("usdm", "/fapi/v1/fundingRate", {"limit": 201})
        oi = limiter.rule_for("usdm", "/futures/data/openInterestHist", {})
        ratio = limiter.rule_for("usdm", "/futures/data/globalLongShortAccountRatio", {})
        self.assertEqual(small, ("funding_rate_small", 500, 300))
        self.assertEqual(funding_info, small)
        self.assertEqual(large, ("funding_rate_large", 100, 300))
        self.assertEqual(oi, ("open_interest_hist", 1000, 300))
        self.assertEqual(ratio, ("global_long_short_ratio", 1000, 300))

    def test_route_quota_governor_waits_at_reserved_five_minute_budget(self):
        class Clock:
            now = 0.0
            def monotonic(self): return self.now
            def sleep(self, seconds): self.now += seconds
        clock = Clock()
        limiter = EndpointRateLimiter(
            reserve_fraction=1.0, monotonic=clock.monotonic, sleep=clock.sleep,
            rules={"funding_rate_large": (2, 60)})
        for _ in range(2):
            limiter.acquire("usdm", "/fapi/v1/fundingRate", {"limit": 201})
        waited = limiter.acquire("usdm", "/fapi/v1/fundingRate", {"limit": 201})
        self.assertGreaterEqual(waited, 60.0)
        self.assertGreaterEqual(clock.now, 60.0)

    def test_route_quota_metadata_is_recorded_for_funding_history(self):
        c = BinancePublicClient(opener=lambda *a,**k: FakeResponse([]))
        c.get_funding_rate_history("BTCUSDT", limit=250)
        self.assertEqual(c.last_response_metadata["route_quota_group"], "funding_rate_large")
        self.assertEqual(c.last_response_metadata["route_quota_limit_per_window"], 100)
        self.assertEqual(c.last_response_metadata["route_quota_window_seconds"], 300)

    def test_exchange_info_can_lower_local_request_weight_limit(self):
        payload = {"rateLimits": [
            {"rateLimitType": "REQUEST_WEIGHT", "interval": "MINUTE",
             "intervalNum": 1, "limit": 10}]}
        c = BinancePublicClient(opener=lambda *a,**k: FakeResponse(payload),
                                request_weight_limit_per_minute=100)
        c.get_exchange_info("usdm")
        self.assertEqual(c._weight_limiter.effective_limit_per_minute, 10)
        self.assertEqual(c._weight_limiter.safe_limit_per_minute, 8)


    def test_other_implemented_endpoint_weights_are_not_underestimated(self):
        weight = BinancePublicClient._request_weight
        self.assertEqual(weight("spot", "/api/v3/exchangeInfo"), 20)
        self.assertEqual(weight("spot", "/api/v3/ticker/24hr", {"symbol":"BTCUSDT"}), 2)
        self.assertEqual(weight("spot", "/api/v3/ticker/24hr"), 80)
        self.assertEqual(weight("usdm", "/fapi/v1/ticker/24hr", {"symbol":"BTCUSDT"}), 1)
        self.assertEqual(weight("usdm", "/fapi/v1/ticker/24hr"), 40)
        self.assertEqual(weight("usdm", "/fapi/v1/premiumIndex", {"symbol":"BTCUSDT"}), 1)
        self.assertEqual(weight("usdm", "/fapi/v1/premiumIndex"), 10)

    def test_malformed_kline_row_rejected(self):
        c=BinancePublicClient(opener=lambda *a,**k:FakeResponse([[0,"1","1","1","1","1"]]))
        with self.assertRaises(BinanceAPIError): c.get_klines("BTCUSDT","1m",1)
    def test_kline_parse_decimal_utc(self):
        c=BinancePublicClient(opener=lambda *a,**k:FakeResponse([row(0,59999)]))
        x=c.get_klines("btcusdt","1m",1)
        self.assertEqual(x[0].symbol,"BTCUSDT"); self.assertEqual(str(x[0].open),"100")
        self.assertEqual(x[0].open_time.tzinfo,timezone.utc)
    def test_historical_pagination_half_open(self):
        responses=iter([[row(0,59999),row(60000,119999)],[row(120000,179999)]])
        urls=[]
        def opener(req,timeout): urls.append(req.full_url); return FakeResponse(next(responses))
        c=BinancePublicClient(opener=opener)
        rows,meta=c.get_historical_klines("BTCUSDT","1m",0,180000,page_limit=2)
        self.assertEqual(len(rows),3); self.assertEqual(meta.pages,2); self.assertTrue(meta.complete)
        self.assertIn("endTime=179999",urls[0]); self.assertIn("startTime=120000",urls[1])

    def test_historical_pagination_deduplicates_overlapping_pages(self):
        responses=iter([
            [row(0,59999),row(60000,119999)],
            [row(60000,119999),row(120000,179999)],
        ])
        def opener(req,timeout):
            return FakeResponse(next(responses))
        c=BinancePublicClient(opener=opener)
        rows,meta=c.get_historical_klines("BTCUSDT","1m",0,180000,page_limit=2)
        self.assertEqual(len(rows),3)
        self.assertEqual(meta.returned,3)
        self.assertEqual(meta.duplicates_removed,1)
        self.assertEqual(meta.to_dict()["duplicates_removed"],1)

    def test_historical_pagination_page_cap_is_not_reported_complete(self):
        responses=iter([
            [row(0,59999),row(60000,119999)],
            [row(120000,179999),row(180000,239999)],
        ])
        c=BinancePublicClient(opener=lambda req,timeout:FakeResponse(next(responses)))
        rows,meta=c.get_historical_klines("BTCUSDT","1m",0,240000,page_limit=2,max_pages=1)
        self.assertEqual(len(rows),2)
        self.assertFalse(meta.complete)
        self.assertEqual(meta.pages,1)

    def test_empty_page_complete(self):
        rows,meta=BinancePublicClient(opener=lambda *a,**k:FakeResponse([])).get_historical_klines("BTCUSDT","1m",0,60000)
        self.assertEqual(rows,[]); self.assertTrue(meta.complete)
    def test_futures_chunks_200_days(self):
        urls=[]
        def opener(req,timeout): urls.append(req.full_url); return FakeResponse([])
        c=BinancePublicClient(opener=opener)
        end=201*24*60*60*1000
        rows,meta=c.get_historical_klines("BTCUSDT","1d",0,end,market="usdm")
        self.assertEqual(meta.pages,2)
        self.assertIn("endTime=17279999999",urls[0]); self.assertIn("startTime=17280000000",urls[1])
    def test_spot_limit_max(self):
        with self.assertRaises(ValueError): BinancePublicClient().get_klines("BTCUSDT",limit=1001)
    def test_futures_limit_1500(self):
        c=BinancePublicClient(opener=lambda *a,**k:FakeResponse([]))
        self.assertEqual(c.get_klines("BTCUSDT",limit=1500,market="usdm"),[])
    def test_invalid_market(self):
        with self.assertRaises(ValueError): BinancePublicClient().get_klines("BTCUSDT",market="bad")
    def test_retry_transient_http(self):
        class Opener:
            calls=0
            def __call__(self,req,timeout):
                self.calls+=1
                if self.calls==1:
                    from urllib.error import HTTPError
                    raise HTTPError(req.full_url,503,"down",Message(),BytesIO(b'{"msg":"retry"}'))
                return FakeResponse({"serverTime":0})
        op=Opener(); sleeps=[]
        c=BinancePublicClient(opener=op,sleep=sleeps.append,backoff_seconds=.01)
        self.assertEqual(c.get_server_time().year,1970); self.assertEqual(op.calls,2); self.assertEqual(sleeps,[.01])
    def test_non_retryable_http_fails_fast(self):
        def op(req,timeout):
            from urllib.error import HTTPError
            raise HTTPError(req.full_url,400,"bad",Message(),BytesIO(b'{"msg":"bad"}'))
        with self.assertRaises(BinanceAPIError):
            BinancePublicClient(opener=op,sleep=lambda _:self.fail("retry")).get_server_time()
    def test_24h_ticker_futures_path(self):
        urls=[]
        def op(req,timeout): urls.append(req.full_url); return FakeResponse({"symbol":"BTCUSDT"})
        BinancePublicClient(opener=op).get_24h_ticker("BTCUSDT","usdm")
        self.assertIn("fapi.binance.com/fapi/v1/ticker/24hr",urls[0])

if __name__=="__main__": unittest.main()
