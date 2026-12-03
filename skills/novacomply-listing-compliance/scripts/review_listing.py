#!/usr/bin/env python3
"""Review one listing with NovaComply.

python review_listing.py --input listing.json [--market NovaMart-US]
python review_listing.py --json '{"sku": "...", ...}' [--market NovaMart-EU]

The input may be a bare listing object or a full {"listing": ..., "market": ...}
request. The full response is always saved; large responses print a summary.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from _client import (
    SLUG,
    SkillError,
    base_url,
    build_review_request,
    load_cache,
    print_payload,
    review,
    save_cache,
    save_json,
)


def _load_input(args: argparse.Namespace) -> dict:
    if args.json:
        text = args.json
    elif args.input:
        path = Path(args.input)
        try:
            text = path.read_text(encoding="utf-8-sig")
        except OSError as exc:
            raise SkillError(f"无法读取输入文件 {path}：{exc}") from exc
        if path.suffix.lower() in {".csv", ".tsv", ".xls", ".xlsx"}:
            raise SkillError("这是批量文件，请使用 scripts/batch_review.py")
        try:
            return json.loads(text)
        except json.JSONDecodeError:
            lines = [line for line in text.splitlines() if line.strip()]
            if len(lines) == 1:
                try:
                    return json.loads(lines[0])
                except json.JSONDecodeError as exc:
                    raise SkillError(f"JSONL 内容不是合法 JSON：{exc}") from exc
            raise SkillError(
                "输入文件不是单个 JSON 对象；批量请使用 scripts/batch_review.py"
            )
    else:
        raise SkillError("需要 --input 或 --json")

    try:
        return json.loads(text)
    except json.JSONDecodeError as exc:
        raise SkillError(f"JSON 格式错误：{exc}") from exc


def _parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Review one listing for content compliance."
    )
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--input", help="Path to a listing or review request JSON file")
    source.add_argument("--json", help="Inline listing or review request JSON")
    parser.add_argument("--market", help="Market name, e.g. NovaMart-US / NovaMart-EU")
    parser.add_argument("--base-url", help="Override NOVACOMPLY_API_BASE")
    parser.add_argument("--out-dir", help="Directory for the saved response")
    parser.add_argument("--inline", action="store_true", help="Print the full response")
    parser.add_argument("--no-cache", action="store_true", help="Skip the 24h cache")
    parser.add_argument("--timeout", type=float, default=120, help="HTTP timeout seconds")
    parser.add_argument("--quiet", action="store_true", help="Only print the saved path")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = _parse_args(argv)
    try:
        obj = _load_input(args)
        request = build_review_request(obj, args.market)
        base = base_url(args.base_url)
        cache_key = {"base": base, "request": request}

        payload = None if args.no_cache else load_cache(SLUG, cache_key)
        cached = payload is not None
        if payload is None:
            payload = review(obj, args.market, base=args.base_url, timeout=args.timeout)

        path = save_json(payload, SLUG, args.out_dir)
        if not cached and not payload.get("degraded_reason"):
            save_cache(SLUG, cache_key, payload)

        if not args.quiet:
            print(
                f"status={payload.get('status')} "
                f"findings={len(payload.get('findings') or [])} "
                f"degraded={payload.get('degraded_reason') or 'none'} "
                f"cache={'hit' if cached else 'miss'}",
                file=sys.stderr,
            )
        print_payload(payload, path, inline=args.inline)
        return 2 if payload.get("degraded_reason") else 0
    except SkillError as exc:
        print(f"执行失败：{exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
