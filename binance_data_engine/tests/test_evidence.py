import hashlib
import json
import math
import tempfile
import unittest
from pathlib import Path

from binance_data_engine.evidence import (
    persist_evidence_bundle,
    verify_evidence_bundle,
    write_json_atomic,
)


def sample_snapshot():
    return {
        "schema_version": "1.0",
        "generated_at_utc": "2026-11-30T13:00:00Z",
        "binance_server_time_utc": "2026-11-30T13:00:01Z",
        "source": "Binance public REST API",
        "market": "usdm",
        "interval": "1h",
        "read_only": True,
        "window_start_utc": "2026-11-30T00:00:00Z",
        "cutoff_utc": "2026-11-30T13:00:00Z",
        "symbols": {
            "BTCUSDT": {
                "candles": [{"open": "90000.0", "close": "90100.0"}],
                "pagination": {"pages": 1, "returned": 1, "complete": True},
                "response_metadata": {"http_status": 200, "retrieved_at_utc": "2026-11-30T13:00:02Z"},
                "indicator_history": {
                    "candle_count": 250,
                    "pagination": {"pages": 1, "returned": 250, "complete": True},
                    "response_metadata": {"http_status": 200},
                },
                "ticker_24h": {"status": "ok", "data": {"symbol": "BTCUSDT"}},
                "derivatives": {
                    "funding_rate_history": {
                        "status": "ok",
                        "normalization_status": "ok",
                        "data": [{"fundingRate": "0.0001"}],
                        "normalized": [{"funding_rate": "0.0001"}],
                        "response_metadata": {"http_status": 200},
                    },
                    "liquidations": {
                        "status": "unavailable",
                        "reason": "No complete historical liquidation series is integrated.",
                    },
                },
            },
            "ETHUSDT": {
                "candles": [{"open": "3000.0", "close": "3010.0"}],
                "pagination": {"pages": 1, "returned": 1, "complete": True},
                "response_metadata": {"http_status": 200},
            },
        },
        "provenance": [{"source": "Binance public REST API", "retrieved_at_utc": "2026-11-30T13:00:02Z"}],
    }


class EvidencePersistenceTests(unittest.TestCase):
    def test_bundle_manifest_hashes_snapshot_and_captures_retrieval_provenance(self):
        with tempfile.TemporaryDirectory() as temporary:
            bundle = persist_evidence_bundle(sample_snapshot(), temporary)
            self.assertTrue(bundle.snapshot_path.is_file())
            self.assertTrue(bundle.manifest_path.is_file())

            content = bundle.snapshot_path.read_bytes()
            manifest = json.loads(bundle.manifest_path.read_text(encoding="utf-8"))
            self.assertEqual(hashlib.sha256(content).hexdigest(), manifest["artifact"]["sha256"])
            self.assertEqual(len(content), manifest["artifact"]["size_bytes"])
            self.assertEqual(manifest["symbols"], ["BTCUSDT", "ETHUSDT"])
            self.assertEqual(
                manifest["retrieval_provenance"]["BTCUSDT"]["derivatives"]
                ["funding_rate_history"]["normalization_status"],
                "ok",
            )
            stored = json.loads(content.decode("utf-8"))
            self.assertIn("data", stored["symbols"]["BTCUSDT"]["derivatives"]["funding_rate_history"])
            self.assertIn("normalized", stored["symbols"]["BTCUSDT"]["derivatives"]["funding_rate_history"])
            self.assertTrue(verify_evidence_bundle(bundle.directory)["valid"])

    def test_bundles_are_immutable_and_never_overwrite_previous_runs(self):
        with tempfile.TemporaryDirectory() as temporary:
            first = persist_evidence_bundle(sample_snapshot(), temporary)
            second = persist_evidence_bundle(sample_snapshot(), temporary)
            self.assertNotEqual(first.directory, second.directory)
            self.assertTrue(first.snapshot_path.exists())
            self.assertTrue(second.snapshot_path.exists())

    def test_verifier_detects_snapshot_tampering(self):
        with tempfile.TemporaryDirectory() as temporary:
            bundle = persist_evidence_bundle(sample_snapshot(), temporary)
            bundle.snapshot_path.write_text('{"tampered":true}\n', encoding="utf-8")
            result = verify_evidence_bundle(bundle.directory)
            self.assertFalse(result["valid"])
            self.assertFalse(result["checks"]["sha256"])

    def test_rejects_non_read_only_or_empty_symbol_payloads(self):
        with tempfile.TemporaryDirectory() as temporary:
            payload = sample_snapshot()
            payload["read_only"] = False
            with self.assertRaises(ValueError):
                persist_evidence_bundle(payload, temporary)
            payload = sample_snapshot()
            payload["symbols"] = {}
            with self.assertRaises(ValueError):
                persist_evidence_bundle(payload, temporary)

    def test_rejects_non_finite_json_values(self):
        with tempfile.TemporaryDirectory() as temporary:
            with self.assertRaises(ValueError):
                write_json_atomic({"not_finite": math.nan}, Path(temporary) / "bad.json")

    def test_atomic_json_writer_creates_parent_and_valid_json(self):
        with tempfile.TemporaryDirectory() as temporary:
            destination = Path(temporary) / "nested" / "snapshot.json"
            write_json_atomic({"read_only": True, "value": "ok"}, destination)
            self.assertEqual(json.loads(destination.read_text(encoding="utf-8"))["value"], "ok")
            self.assertEqual(list(destination.parent.glob("*.tmp")), [])


if __name__ == "__main__":
    unittest.main()
