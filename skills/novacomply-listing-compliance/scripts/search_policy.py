#!/usr/bin/env python3
"""Search NovaComply policy chunks.

python search_policy.py "lifetime warranty" --market NovaMart-US --top-k 5
"""

from __future__ import annotations

import argparse
import json
import sys

from _client import SLUG, SkillError, get, save_json


def _parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Search policy chunks by market.")
    parser.add_argument("query", help="Query text (Chinese, English, or alias)")
    parser.add_argument("--market", help="Market name, e.g. NovaMart-US / NovaMart-EU")
    parser.add_argument("--top-k", type=int, default=5, help="1-20 (default 5)")
    parser.add_argument("--base-url", help="Override NOVACOMPLY_API_BASE")
    parser.add_argument("--out-dir", help="Directory for the saved response")
    parser.add_argument("--inline", action="store_true", help="Print the full JSON")
    parser.add_argument("--timeout", type=float, default=120, help="HTTP timeout seconds")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = _parse_args(argv)
    try:
        if not 1 <= args.top_k <= 20:
            raise SkillError("--top-k 必须在 1-20 之间")
        payload = get(
            "/v1/policies/search",
            {"q": args.query, "top_k": args.top_k, "market": args.market},
            base=args.base_url,
            timeout=args.timeout,
        )
        path = save_json(
            {"query": args.query, "market": args.market, "top_k": args.top_k, "results": payload},
            f"{SLUG}-policy",
            args.out_dir,
        )
        print(f"Saved full response: {path}")
        if not isinstance(payload, list):
            print(json.dumps(payload, ensure_ascii=False, indent=2))
            return 0
        if not payload:
            print("No policy chunk matched. 空缺不代表不存在风险，换用政策原文关键词再查。")
            return 0
        for index, item in enumerate(payload, 1):
            print(
                f"{index}. {item.get('policy_id')}  {item.get('title')}  "
                f"action={item.get('risk_action')}  chunk={item.get('chunk_id')}"
            )
        return 0
    except SkillError as exc:
        print(f"执行失败：{exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
