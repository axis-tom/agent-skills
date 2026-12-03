#!/usr/bin/env python3
"""Screen a US patent snapshot for candidates related to a product listing.

This is a keyword/BM25 screening tool, not an infringement analysis. It returns
patent records for a human to review; it never decides whether a product
infringes.

    python scripts/screen.py --query "wireless earbuds with charging case"
    python scripts/screen.py --file listing.json --type design --assignee Apple
"""

from __future__ import annotations

import argparse
import json
import math
import os
import re
import sys
import time
import unicodedata
from collections import Counter
from datetime import datetime
from pathlib import Path

SLUG = "us-patent-screening"
DEFAULT_DATA = Path(__file__).resolve().parents[1] / "data" / "patents_us.json"
SMALL_THRESHOLD = 8000
K1 = 1.4
B = 0.75

STOPWORDS = {
    "a",
    "an",
    "and",
    "are",
    "as",
    "at",
    "be",
    "by",
    "for",
    "from",
    "has",
    "in",
    "is",
    "it",
    "its",
    "of",
    "on",
    "or",
    "that",
    "the",
    "their",
    "this",
    "to",
    "was",
    "were",
    "will",
    "with",
    "using",
    "use",
    "used",
    "product",
    "products",
    "device",
    "devices",
}


class SkillError(Exception):
    pass


def normalize(text: str) -> str:
    text = unicodedata.normalize("NFKC", str(text or ""))
    return re.sub(r"\s+", " ", text).strip()


def tokenize(text: str) -> list[str]:
    text = normalize(text).lower()
    return [
        token
        for token in re.findall(r"[a-z0-9]+(?:-[a-z0-9]+)?", text)
        if len(token) > 1 and token not in STOPWORDS
    ]


def query_from_listing(obj: dict) -> str:
    if not isinstance(obj, dict):
        raise SkillError("listing 必须是 JSON 对象")
    listing = obj.get("listing") if isinstance(obj.get("listing"), dict) else obj
    parts: list[str] = [
        str(listing.get("title") or ""),
        str(listing.get("brand") or ""),
        str(listing.get("model") or ""),
        str(listing.get("description") or ""),
    ]
    bullets = listing.get("bullets") or []
    if isinstance(bullets, list):
        parts.extend(str(item) for item in bullets)
    attributes = listing.get("attributes") or {}
    if isinstance(attributes, dict):
        parts.extend(str(value) for value in attributes.values())
    return " ".join(part for part in parts if part.strip())


def load_snapshot(path: Path) -> dict:
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except OSError as exc:
        raise SkillError(f"无法读取快照 {path}：{exc}") from exc
    except json.JSONDecodeError as exc:
        raise SkillError(f"快照不是合法 JSON：{exc}") from exc
    if not isinstance(payload, dict) or not isinstance(payload.get("patents"), list):
        raise SkillError("快照缺少 patents 数组")
    return payload


class BM25Index:
    def __init__(self, patents: list[dict]) -> None:
        self.patents = patents
        self.docs: list[list[str]] = []
        self.doc_freq: Counter[str] = Counter()
        for patent in patents:
            # Title terms count twice: a title match is stronger than a snippet match.
            text = " ".join(
                [
                    str(patent.get("title") or ""),
                    str(patent.get("title") or ""),
                    str(patent.get("snippet") or ""),
                    str(patent.get("assignee") or ""),
                ]
            )
            tokens = tokenize(text)
            self.docs.append(tokens)
            self.doc_freq.update(set(tokens))
        self.total = len(self.docs)
        self.avg_len = (
            sum(len(tokens) for tokens in self.docs) / self.total if self.total else 0.0
        )

    def search(self, query_tokens: list[str], limit: int) -> list[tuple[int, float]]:
        wanted = [token for token in query_tokens if token]
        if not wanted or not self.total:
            return []
        scores: list[tuple[int, float]] = []
        for index, tokens in enumerate(self.docs):
            counts = Counter(tokens)
            length = len(tokens) or 1
            score = 0.0
            for token in set(wanted):
                freq = counts.get(token, 0)
                if not freq:
                    continue
                df = self.doc_freq.get(token, 0)
                idf = math.log(1 + (self.total - df + 0.5) / (df + 0.5))
                denominator = freq + K1 * (1 - B + B * length / (self.avg_len or 1))
                score += idf * (freq * (K1 + 1)) / denominator
            if score > 0:
                scores.append((index, score))
        scores.sort(key=lambda item: item[1], reverse=True)
        return scores[:limit]


def search(
    payload: dict,
    query: str,
    *,
    patent_type: str = "both",
    assignee: str | None = None,
    limit: int = 10,
    min_score: float = 0.1,
) -> dict:
    meta = payload.get("meta") or {}
    patents = []
    for patent in payload.get("patents") or []:
        if not isinstance(patent, dict):
            continue
        if patent_type != "both" and patent.get("type") != patent_type:
            continue
        if assignee and assignee.lower() not in str(patent.get("assignee") or "").lower():
            continue
        patents.append(patent)

    query_tokens = tokenize(query)
    index = BM25Index(patents)
    top = index.search(query_tokens, max(limit * 3, limit))
    query_set = set(query_tokens)
    candidates = []
    for doc_index, score in top:
        if score < min_score:
            continue
        patent = patents[doc_index]
        doc_tokens = set(index.docs[doc_index])
        matched = sorted(query_set & doc_tokens)
        candidates.append(
            {
                "patentNumber": patent.get("patentNumber") or "",
                "type": patent.get("type") or "utility",
                "title": normalize(patent.get("title") or ""),
                "assignee": normalize(patent.get("assignee") or ""),
                "inventor": normalize(patent.get("inventor") or ""),
                "filingDate": patent.get("filingDate") or "",
                "grantDate": patent.get("grantDate") or "",
                "publicationDate": patent.get("publicationDate") or "",
                "score": round(score, 3),
                "matchedTerms": matched,
                "snippet": normalize(patent.get("snippet") or ""),
                "figures": patent.get("figures") or [],
                "url": patent.get("url") or "",
                "pdfUrl": patent.get("pdfUrl") or "",
            }
        )
        if len(candidates) >= limit:
            break

    design_count = sum(1 for item in candidates if item["type"] == "design")
    top_assignees = Counter(
        item["assignee"] for item in candidates if item["assignee"]
    ).most_common(5)
    return {
        "query": normalize(query),
        "queryTerms": query_tokens,
        "patentType": patent_type,
        "assigneeFilter": assignee or None,
        "status": "candidates_found" if candidates else "no_candidates",
        "coverage": {
            "source": meta.get("source") or "US patent snapshot",
            "snapshotDate": str(meta.get("generated_at") or "")[:10],
            "jurisdiction": meta.get("jurisdiction") or "US",
            "records": meta.get("records") or len(payload.get("patents") or []),
            "designRecords": meta.get("design") or 0,
            "utilityRecords": meta.get("utility") or 0,
            "note": (
                "Small keyword snapshot, not an exhaustive patent search. "
                "No claims construction and no image similarity."
            ),
        },
        "summary": {
            "candidateCount": len(candidates),
            "designCount": design_count,
            "utilityCount": len(candidates) - design_count,
            "topAssignees": top_assignees,
            "disclaimer": (
                "Candidate screening only. A keyword match is not an infringement "
                "conclusion; review claims, status, family and design figures with "
                "a patent professional."
            ),
        },
        "candidates": candidates,
    }


def session_name() -> str:
    raw = os.getenv("SESSION_ID") or "default"
    cleaned = re.sub(r"[^A-Za-z0-9._-]+", "-", raw).strip("-._")
    return cleaned or "default"


def data_dir(out_dir: str | None) -> Path:
    directory = (
        Path(out_dir)
        if out_dir
        else Path.cwd()
        / "novacomply"
        / datetime.now().strftime("%Y-%m-%d")
        / session_name()
        / "data"
    )
    try:
        directory.mkdir(parents=True, exist_ok=True)
        probe = directory / f".write-test-{os.getpid()}"
        probe.write_text("", encoding="utf-8")
        probe.unlink()
    except OSError as exc:
        raise SkillError(f"输出目录不可写：{directory}") from exc
    return directory


def save(payload: dict, out_dir: str | None) -> Path:
    directory = data_dir(out_dir)
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    path = directory / f"{SLUG}-{stamp}.json"
    counter = 1
    while path.exists():
        counter += 1
        path = directory / f"{SLUG}-{stamp}-{counter}.json"
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return path


def print_result(payload: dict, path: Path, *, inline: bool) -> None:
    serialized = json.dumps(payload, ensure_ascii=False, indent=2)
    size = len(serialized.encode("utf-8"))
    print(f"Query: {payload['query']}")
    print(
        f"Snapshot: {payload['coverage']['records']} US records "
        f"({payload['coverage']['snapshotDate']}); "
        f"type={payload['patentType']}"
    )
    print(
        f"Candidates: {payload['summary']['candidateCount']} "
        f"({payload['summary']['utilityCount']} utility / "
        f"{payload['summary']['designCount']} design)"
    )
    for index, item in enumerate(payload["candidates"], 1):
        print(
            f"{index}. {item['patentNumber']}  {item['title']}  "
            f"[{item['assignee'] or 'unknown assignee'}]  "
            f"grant={item['grantDate'] or '?'}  score={item['score']}"
        )
        print(f"   {item['url']}")
        if item["type"] == "design" and item["figures"]:
            print(f"   figure: {item['figures'][0]}")
    print(f"Saved full response: {path} ({size} bytes)")
    if inline or size <= SMALL_THRESHOLD:
        print(serialized)
    else:
        print("Response exceeds 8 KB; use --inline or read the saved JSON for details.")
    print(
        "Note: candidate screening only; not an infringement analysis. "
        "Review claims, legal status and design figures with a patent professional."
    )


def _parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Screen a US patent snapshot for related utility/design patents."
    )
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--query", help="Product keywords, e.g. 'wireless earbuds'")
    source.add_argument("--file", help="Listing JSON file (or full review request)")
    parser.add_argument(
        "--type",
        choices=["utility", "design", "both"],
        default="both",
        help="Patent type filter (default both)",
    )
    parser.add_argument("--assignee", help="Case-insensitive assignee substring")
    parser.add_argument("--limit", type=int, default=10, help="Max candidates (default 10)")
    parser.add_argument(
        "--min-score", type=float, default=0.1, help="Minimum BM25 score (default 0.1)"
    )
    parser.add_argument("--snapshot", default=str(DEFAULT_DATA), help="Snapshot JSON path")
    parser.add_argument("--out-dir", help="Directory for the saved response")
    parser.add_argument("--inline", action="store_true", help="Print the full JSON")
    parser.add_argument("--quiet", action="store_true", help="Only print the saved path")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = _parse_args(argv)
    try:
        if args.limit < 1:
            raise SkillError("--limit 必须大于 0")
        if args.file:
            try:
                obj = json.loads(Path(args.file).read_text(encoding="utf-8-sig"))
            except OSError as exc:
                raise SkillError(f"无法读取 {args.file}：{exc}") from exc
            except json.JSONDecodeError as exc:
                raise SkillError(f"{args.file} 不是合法 JSON：{exc}") from exc
            query = query_from_listing(obj)
            if not query.strip():
                raise SkillError("listing 中没有可检索的标题/卖点/描述")
        else:
            query = args.query or ""
        if not tokenize(query):
            raise SkillError("查询词为空或全部是停用词")

        payload = load_snapshot(Path(args.snapshot))
        result = search(
            payload,
            query,
            patent_type=args.type,
            assignee=args.assignee,
            limit=args.limit,
            min_score=args.min_score,
        )
        path = save(result, args.out_dir)
        if not args.quiet:
            print_result(result, path, inline=args.inline)
        else:
            print(f"Saved full response: {path}")
        return 0
    except SkillError as exc:
        print(f"执行失败：{exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
