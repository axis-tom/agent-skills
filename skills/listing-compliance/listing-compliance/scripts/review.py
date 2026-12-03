#!/usr/bin/env python
"""Run a listing compliance review without starting the HTTP server.

Examples:
    python skills/listing-compliance/scripts/review.py \
        --market US-Amazon --file listing.json --pretty

    python skills/listing-compliance/scripts/review.py \
        --market EU-Amazon --file listings.jsonl --live
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

ROOT = Path(os.environ.get("NOVACOMPLY_ROOT", Path(__file__).resolve().parents[3]))
if (ROOT / "src").is_dir():
    sys.path.insert(0, str(ROOT / "src"))

from novacomply.audit.memory import InMemoryAuditRepository  # noqa: E402
from novacomply.domain.models import Listing, ReviewRequest  # noqa: E402
from novacomply.markets.models import load_market_registry  # noqa: E402
from novacomply.pipeline.service import MarketReviewService  # noqa: E402
from novacomply.trademark.integration import ServiceTrademarkScanner  # noqa: E402
from novacomply.trademark.service import build_default_service  # noqa: E402


def _items(path: Path) -> list[dict]:
    text = path.read_text(encoding="utf-8")
    if path.suffix.lower() == ".jsonl":
        return [json.loads(line) for line in text.splitlines() if line.strip()]
    payload = json.loads(text)
    return payload if isinstance(payload, list) else [payload]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--market", default="US-Amazon")
    parser.add_argument("--file", required=True, type=Path)
    parser.add_argument("--live", action="store_true", help="live trademark lookup")
    parser.add_argument("--no-trademark", action="store_true")
    parser.add_argument("--pretty", action="store_true")
    args = parser.parse_args(argv)

    registry = load_market_registry(root=ROOT)
    scanner = None
    tm_service = None
    if not args.no_trademark:
        tm_service = build_default_service(live=args.live)
        scanner = ServiceTrademarkScanner(tm_service, live=args.live)
    service = MarketReviewService(
        registry, InMemoryAuditRepository(), trademark_scanner=scanner
    )

    try:
        for item in _items(args.file):
            listing = item.get("listing", item)
            market = item.get("market", args.market)
            response = service.review(
                ReviewRequest(
                    listing=Listing.model_validate(listing), market=market
                )
            )
            payload = response.model_dump(mode="json")
            print(json.dumps(payload, ensure_ascii=False, indent=2 if args.pretty else None))
    finally:
        service.close()
        if tm_service is not None:
            tm_service.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
