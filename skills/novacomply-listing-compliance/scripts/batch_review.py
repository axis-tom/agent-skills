#!/usr/bin/env python3
"""Batch-review listings from CSV / TSV / XLS / XLSX / JSONL / JSON.

python batch_review.py catalog.xlsx --market NovaMart-US
python batch_review.py catalog.csv --limit 20 --no-cache

The script uploads the file for parsing, creates a background job, polls it,
fetches every result page, saves the combined JSON, and writes two CSV files:
a per-SKU modification list and a per-finding detail sheet.
"""

from __future__ import annotations

import argparse
import csv
import sys
import time
from pathlib import Path
from typing import Any

from _client import (
    SLUG,
    SkillError,
    base_url,
    create_job,
    degraded_count,
    fetch_job_results,
    file_digest,
    load_cache,
    poll_job,
    post_file,
    print_payload,
    print_progress,
    save_cache,
    save_json,
    sort_results,
    status_counts,
)

RISK_ORDER = {"high": 0, "medium": 1, "low": 2}


def _parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Batch-review listings for content compliance."
    )
    parser.add_argument("input", help="CSV / TSV / XLS / XLSX / JSONL / JSON file")
    parser.add_argument("--market", help="Default market for rows without one")
    parser.add_argument("--base-url", help="Override NOVACOMPLY_API_BASE")
    parser.add_argument("--out-dir", help="Directory for the saved JSON and CSVs")
    parser.add_argument("--limit", type=int, help="Only review the first N parsed rows")
    parser.add_argument("--inline", action="store_true", help="Print the full JSON")
    parser.add_argument("--no-cache", action="store_true", help="Skip the 24h cache")
    parser.add_argument(
        "--page-size", type=int, default=200, help="Result page size (default 200)"
    )
    parser.add_argument(
        "--poll-interval", type=float, default=1.5, help="Job poll interval seconds"
    )
    parser.add_argument(
        "--max-wait", type=float, default=1800, help="Maximum job wait seconds"
    )
    parser.add_argument("--timeout", type=float, default=120, help="HTTP timeout seconds")
    parser.add_argument("--quiet", action="store_true", help="Hide job progress")
    return parser.parse_args(argv)


def _highest_risk(findings: list[dict[str, Any]]) -> str:
    if not findings:
        return ""
    return min(
        (str(item.get("risk") or "") for item in findings),
        key=lambda value: RISK_ORDER.get(value, 9),
    )


def _review_of(item: dict[str, Any]) -> dict[str, Any]:
    review = item.get("review")
    return review if isinstance(review, dict) else {}


def _write_csv(path: Path, fieldnames: list[str], rows: list[dict[str, Any]]) -> None:
    with path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def write_exports(payload: dict[str, Any], json_path: Path) -> tuple[Path, Path]:
    """Write the modification list and finding detail CSVs next to the JSON."""
    results = payload.get("results") or []
    stem = json_path.name.removesuffix(".json")
    mod_path = json_path.with_name(f"{stem}-modifications.csv")
    detail_path = json_path.with_name(f"{stem}-findings.csv")

    mod_rows: list[dict[str, Any]] = []
    detail_rows: list[dict[str, Any]] = []
    for item in results:
        review = _review_of(item)
        findings = review.get("findings") or []
        base = {
            "case_id": item.get("case_id") or "",
            "market": item.get("market") or "",
            "sku": item.get("sku") or "",
            "title": item.get("title") or "",
            "status": review.get("status") or "",
            "review_id": review.get("review_id") or "",
            "degraded_reason": review.get("degraded_reason") or "",
            "review_reason": review.get("review_reason") or "",
        }
        mod_rows.append(
            {
                **base,
                "finding_count": len(findings),
                "highest_risk": _highest_risk(findings),
                "rules": " | ".join(str(f.get("rule_id") or "") for f in findings),
                "field_paths": " | ".join(str(f.get("field_path") or "") for f in findings),
                "messages": " | ".join(str(f.get("message") or "") for f in findings),
                "suggestions": " | ".join(str(f.get("suggestion") or "") for f in findings),
            }
        )
        for finding in findings:
            citation = finding.get("citation") or {}
            detail_rows.append(
                {
                    **base,
                    "finding_id": finding.get("finding_id") or "",
                    "source_type": finding.get("source_type") or "",
                    "rule_id": finding.get("rule_id") or "",
                    "risk": finding.get("risk") or "",
                    "field_path": finding.get("field_path") or "",
                    "policy_id": finding.get("policy_id") or "",
                    "violation_key": finding.get("violation_key") or "",
                    "message": finding.get("message") or "",
                    "suggestion": finding.get("suggestion") or "",
                    "confidence": finding.get("confidence", ""),
                    "citation_id": citation.get("citation_id") or "",
                    "quote": citation.get("quote") or "",
                }
            )

    _write_csv(
        mod_path,
        [
            "case_id",
            "market",
            "sku",
            "title",
            "status",
            "degraded_reason",
            "review_reason",
            "review_id",
            "finding_count",
            "highest_risk",
            "rules",
            "field_paths",
            "messages",
            "suggestions",
        ],
        mod_rows,
    )
    _write_csv(
        detail_path,
        [
            "case_id",
            "market",
            "sku",
            "title",
            "status",
            "finding_id",
            "source_type",
            "rule_id",
            "risk",
            "field_path",
            "policy_id",
            "violation_key",
            "message",
            "suggestion",
            "confidence",
            "citation_id",
            "quote",
        ],
        detail_rows,
    )
    return mod_path, detail_path


def _build_payload(
    parsed: dict[str, Any], job: dict[str, Any], results: list[dict[str, Any]], start: float
) -> dict[str, Any]:
    ordered = sort_results(results)
    return {
        "source": parsed.get("source"),
        "format": parsed.get("format"),
        "market": job.get("market"),
        "markets": sorted({str(item.get("market")) for item in ordered if item.get("market")}),
        "mapping": parsed.get("mapping") or {},
        "ignored_columns": parsed.get("ignored_columns") or [],
        "sheets": parsed.get("sheets") or [],
        "parse_issues": parsed.get("issues") or [],
        "job": job,
        "status_counts": status_counts(ordered),
        "degraded_count": degraded_count(ordered),
        "elapsed_ms": int((time.monotonic() - start) * 1000),
        "results": ordered,
    }


def main(argv: list[str] | None = None) -> int:
    args = _parse_args(argv)
    start = time.monotonic()
    try:
        path = Path(args.input)
        if not path.is_file():
            raise SkillError(f"输入文件不存在：{path}")
        base = base_url(args.base_url)
        cache_key = {
            "base": base,
            "sha256": file_digest(path),
            "market": args.market,
            "limit": args.limit,
        }
        payload = None if args.no_cache else load_cache(f"{SLUG}-batch", cache_key)
        cached = payload is not None

        if payload is None:
            parsed = post_file(
                "/v1/reviews/batch/parse-file", path, base=args.base_url, timeout=args.timeout
            )
            if not isinstance(parsed, dict):
                raise SkillError("解析响应格式异常")
            parsed["source"] = path.name
            items = parsed.get("items") or []
            if args.limit is not None:
                items = items[: max(args.limit, 0)]
            if not items:
                raise SkillError("没有可审查的行；检查文件格式、列名和解析失败行")
            if parsed.get("issues") and not args.quiet:
                print(
                    f"解析失败 {len(parsed['issues'])} 行，已跳过；详见保存的 parse_issues",
                    file=sys.stderr,
                )

            job = create_job(items, args.market, base=args.base_url, timeout=args.timeout)
            progress = None if args.quiet else print_progress
            job = poll_job(
                job["job_id"],
                interval=args.poll_interval,
                max_wait=args.max_wait,
                base=args.base_url,
                timeout=args.timeout,
                on_progress=progress,
            )
            if job.get("status") != "completed":
                detail = job.get("error") or job.get("status")
                raise SkillError(f"任务未完成：{job.get('job_id')} status={detail}")

            results = fetch_job_results(
                job,
                page_size=args.page_size,
                base=args.base_url,
                timeout=args.timeout,
            )
            payload = _build_payload(parsed, job, results, start)
            save_cache(f"{SLUG}-batch", cache_key, payload)

        json_path = save_json(payload, SLUG, args.out_dir)
        mod_path, detail_path = write_exports(payload, json_path)
        if not args.quiet:
            print(
                f"rows={len(payload.get('results') or [])} "
                f"counts={payload.get('status_counts')} "
                f"degraded={payload.get('degraded_count')} "
                f"cache={'hit' if cached else 'miss'}",
                file=sys.stderr,
            )
        print_payload(payload, json_path, inline=args.inline)
        print(f"Modification list: {mod_path}")
        print(f"Finding details:   {detail_path}")
        return 2 if payload.get("degraded_count") else 0
    except SkillError as exc:
        print(f"执行失败：{exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
