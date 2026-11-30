"""Command-line entry point."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .client import BinanceAPIError, BinancePublicClient
from .engine import CORE_SYMBOLS, build_snapshot
from .evidence import persist_evidence_bundle, verify_evidence_bundle, write_json_atomic
from .paths import default_evidence_directory, default_snapshot_output


def build_parser():
    parser = argparse.ArgumentParser(
        prog="ma-binance",
        description="MASTER ARSENAL read-only Binance engine",
    )
    sub = parser.add_subparsers(dest="command", required=True)
    snap = sub.add_parser("snapshot", help="fetch and persist a market snapshot")
    snap.add_argument("--symbols", nargs="+", default=list(CORE_SYMBOLS))
    snap.add_argument("--interval", default="1h")
    snap.add_argument("--limit", type=int, default=250)
    snap.add_argument("--market", choices=("spot", "usdm"), default="spot")
    snap.add_argument("--no-derivatives", action="store_true")
    snap.add_argument("--output", type=Path, default=default_snapshot_output())
    snap.add_argument("--evidence-dir", type=Path, default=default_evidence_directory())
    snap.add_argument(
        "--no-evidence", action="store_true",
        help="write only the requested snapshot JSON, without an immutable evidence bundle",
    )

    verify = sub.add_parser("verify-evidence", help="verify a persisted evidence bundle")
    verify.add_argument("bundle", type=Path, help="directory containing manifest.json and snapshot.json")
    return parser


def main(argv=None):
    args = build_parser().parse_args(argv)
    try:
        if args.command == "verify-evidence":
            result = verify_evidence_bundle(args.bundle)
            print(json.dumps(result, indent=2, ensure_ascii=False))
            return 0 if result["valid"] else 3

        payload = build_snapshot(
            BinancePublicClient(), args.symbols, args.interval, args.limit, args.market,
            include_derivatives=not args.no_derivatives,
        )
        bundle = None
        if not args.no_evidence:
            bundle = persist_evidence_bundle(payload, args.evidence_dir)
        write_json_atomic(payload, args.output)
        print(f"Snapshot written: {args.output} ({len(payload['symbols'])} symbols)")
        if bundle is not None:
            print(f"Evidence bundle: {bundle.directory}")
            print(f"Evidence SHA-256: {bundle.sha256}")
        return 0
    except (BinanceAPIError, OSError, ValueError, TypeError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
