#!/usr/bin/env python3
"""Amazon seller policy feed.

Three providers:

* ``sellercentral`` - official per-marketplace "Program Policies" pages.
* ``public``        - Amazon Global Selling China's public news feed.
* ``linkfox``       - LinkFox policy feed API (``LINKFOXAGENT_API_KEY``).

Only the Python standard library is used so the skill works from a zip.
"""

from __future__ import annotations

import argparse
import gzip
import hashlib
import html as html_lib
import http.client
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import zlib
from datetime import date, datetime, timedelta, timezone
from html.parser import HTMLParser
from pathlib import Path
from typing import Any, Iterable

VERSION = "0.2.1"

PUBLIC_SUMMARY_URL = "https://gs.amazon.cn/news/summary.html"
PUBLIC_ARTICLE_BASE = "https://gs.amazon.cn/news/"
LINKFOX_GATEWAY = "https://tool-gateway.linkfox.com"
LINKFOX_SKILL_URL = "https://skill.linkfox.com/skills/381"
LINKFOX_KEY_URL = "https://skill.linkfox.com/linkfoxskills/guide.htm"

SITE_CODES: dict[str, str] = {
    "US": "美国",
    "JP": "日本",
    "UK": "英国",
    "AU": "澳大利亚",
    "BE": "比利时",
    "BR": "巴西",
    "CA": "加拿大",
    "EG": "埃及",
    "FR": "法国",
    "DE": "德国",
    "IN": "印度",
    "IT": "意大利",
    "MX": "墨西哥",
    "NL": "荷兰",
    "PL": "波兰",
    "SA": "沙特阿拉伯",
    "SG": "新加坡",
    "ES": "西班牙",
    "SE": "瑞典",
    "TR": "土耳其",
    "AE": "阿联酋",
    "ZA": "南非",
    "IE": "爱尔兰",
}

SELLER_CENTRAL_GUID = "GQHQGBTD7XB7EECN"
SELLER_CENTRAL_DOMAINS: dict[str, str] = {
    "US": "sellercentral.amazon.com",
    "CA": "sellercentral.amazon.ca",
    "MX": "sellercentral.amazon.com.mx",
    "BR": "sellercentral.amazon.com.br",
    "UK": "sellercentral.amazon.co.uk",
    "DE": "sellercentral.amazon.de",
    "FR": "sellercentral.amazon.fr",
    "IT": "sellercentral.amazon.it",
    "ES": "sellercentral.amazon.es",
    "NL": "sellercentral.amazon.nl",
    "SE": "sellercentral.amazon.se",
    "PL": "sellercentral.amazon.pl",
    "BE": "sellercentral.amazon.com.be",
    "IE": "sellercentral.amazon.ie",
    "EG": "sellercentral.amazon.eg",
    "ZA": "sellercentral.amazon.co.za",
    "TR": "sellercentral.amazon.com.tr",
    "SG": "sellercentral.amazon.sg",
    "AE": "sellercentral.amazon.ae",
    "SA": "sellercentral.amazon.sa",
    "IN": "sellercentral.amazon.in",
    "JP": "sellercentral.amazon.co.jp",
    "AU": "sellercentral.amazon.com.au",
}

CATEGORY_LABELS = {
    "policy": "政策与规则",
    "brand": "官方资讯",
    "product": "服务与产品更新",
    "all": "全部",
}

CATEGORY_BY_SLUG = {
    "notices": "policy",
    "notics": "policy",
    "brand": "brand",
    "product": "product",
}

SUMMARY_ANCHOR_RE = re.compile(
    r"<a\b[^>]*\bhref=[\"']([^\"']+)[\"'][^>]*>(.*?)</a>",
    re.IGNORECASE | re.DOTALL,
)
NEWS_SLUG_RE = re.compile(
    r"/news/(news-(notices|notics|brand|product)-(\d{2})(\d{2})(\d{2}))(?:[?#]|$)",
    re.IGNORECASE,
)
DATE_LINE_RE = re.compile(
    r"(\d{4})\s*年\s*(\d{1,2})\s*月\s*(\d{1,2})\s*日"
)
DATE_LINE_EN_RE = re.compile(
    r"\b(January|February|March|April|May|June|July|August|September|October|November|December)"
    r"\s+(\d{1,2}),?\s+(\d{4})\b",
    re.IGNORECASE,
)
META_TAG_RE = re.compile(r"<meta\b[^>]*>", re.IGNORECASE)
H5_RE = re.compile(r"<h5\b[^>]*>(.*?)</h5>", re.IGNORECASE | re.DOTALL)
IMG_RE = re.compile(r"<img\b[^>]*>", re.IGNORECASE)
A_RE = re.compile(r"<a\b[^>]*>.*?</a>", re.IGNORECASE | re.DOTALL)

ARTICLE_END_MARKERS = ("其他热点资讯", "相关资讯", "推荐阅读", "更多资讯")


class FeedError(Exception):
    """Error with a stable exit code and a user-facing message."""

    def __init__(
        self,
        code: str,
        message: str,
        *,
        hint: str | None = None,
        exit_code: int = 5,
    ) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.hint = hint
        self.exit_code = exit_code


# ---------------------------------------------------------------------------
# HTTP
# ---------------------------------------------------------------------------


def _now_utc() -> datetime:
    return datetime.now(timezone.utc)


def _iso_now() -> str:
    return _now_utc().replace(microsecond=0).isoformat()


def _decode_body(raw: bytes, encoding: str) -> str:
    encoding = (encoding or "").strip().lower()
    if encoding in {"gzip", "x-gzip"}:
        raw = gzip.decompress(raw)
    elif encoding == "deflate":
        try:
            raw = zlib.decompress(raw)
        except zlib.error:
            raw = zlib.decompress(raw, -zlib.MAX_WBITS)
    return raw.decode("utf-8", errors="replace")


def http_request(
    url: str,
    *,
    method: str = "GET",
    payload: dict[str, Any] | None = None,
    headers: dict[str, str] | None = None,
    timeout: int = 30,
    retries: int = 0,
    max_bytes: int = 12 * 1024 * 1024,
) -> tuple[int, str, str]:
    """Return ``(status, text, final_url)``.

    HTTP error statuses are returned, not raised. Transport failures are raised
    as ``FeedError`` after the configured number of retries.
    """

    body: bytes | None = None
    request_headers = {
        "Accept": "application/json, text/html;q=0.9, */*;q=0.8",
        "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
        "Accept-Encoding": "gzip, deflate",
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/158.0.0.0 Safari/537.36"
        ),
    }
    if headers:
        request_headers.update(headers)
    if payload is not None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        request_headers.setdefault("Content-Type", "application/json")

    last_error = "unknown transport error"
    attempts = max(1, retries + 1)
    for attempt in range(attempts):
        request = urllib.request.Request(
            url, data=body, headers=request_headers, method=method
        )
        try:
            with urllib.request.urlopen(request, timeout=timeout) as response:
                raw = response.read(max_bytes + 1)
                if len(raw) > max_bytes:
                    raise FeedError(
                        "response_too_large",
                        f"响应超过 {max_bytes // (1024 * 1024)}MB，已停止读取。",
                        exit_code=5,
                    )
                text = _decode_body(raw, response.headers.get("Content-Encoding", ""))
                return response.status, text, response.geturl()
        except urllib.error.HTTPError as exc:
            raw = exc.read(max_bytes + 1)
            text = _decode_body(raw, exc.headers.get("Content-Encoding", ""))
            return exc.code, text, exc.geturl() or url
        except FeedError:
            raise
        except (
            urllib.error.URLError,
            TimeoutError,
            OSError,
            http.client.HTTPException,
        ) as exc:
            last_error = str(getattr(exc, "reason", exc))
            if attempt + 1 < attempts:
                time.sleep(1.0 + attempt)
                continue

    raise FeedError(
        "network_error",
        f"请求失败：{last_error}",
        hint="检查网络、代理或目标站点是否可访问，然后重试。",
        exit_code=6,
    )


# ---------------------------------------------------------------------------
# Dates
# ---------------------------------------------------------------------------


def parse_datetime(value: str, *, end_of_day: bool = False) -> datetime:
    value = value.strip()
    formats = (
        "%Y-%m-%d %H:%M:%S",
        "%Y-%m-%d %H:%M",
        "%Y-%m-%d",
        "%Y/%m/%d",
        "%Y.%m.%d",
    )
    for fmt in formats:
        try:
            parsed = datetime.strptime(value, fmt)
            if fmt in {"%Y-%m-%d", "%Y/%m/%d", "%Y.%m.%d"} and end_of_day:
                parsed = parsed.replace(hour=23, minute=59, second=59)
            return parsed
        except ValueError:
            continue
    raise FeedError(
        "invalid_date",
        f"无法识别日期：{value!r}",
        hint="使用 YYYY-MM-DD 或 YYYY-MM-DD HH:MM:SS，例如 2026-11-01。",
        exit_code=2,
    )


def resolve_window(
    days: int | None,
    from_value: str | None,
    to_value: str | None,
    *,
    default_days: int = 30,
) -> tuple[datetime, datetime]:
    if days is not None and (from_value or to_value):
        raise FeedError(
            "invalid_window",
            "--days 不能和 --from/--to 同时使用。",
            exit_code=2,
        )
    end = parse_datetime(to_value, end_of_day=True) if to_value else datetime.now()
    if from_value:
        start = parse_datetime(from_value)
    else:
        span = days if days is not None else default_days
        if span < 1 or span > 3650:
            raise FeedError(
                "invalid_window",
                "--days 必须在 1 到 3650 之间。",
                exit_code=2,
            )
        start = end - timedelta(days=span - 1)
    if start > end:
        raise FeedError(
            "invalid_window",
            "开始时间晚于结束时间。",
            hint="检查 --from 和 --to。",
            exit_code=2,
        )
    return start, end


def _date_or_none(value: str) -> date | None:
    try:
        return parse_datetime(value).date()
    except FeedError:
        return None


def _parse_iso_datetime(value: str) -> datetime | None:
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except (TypeError, ValueError):
        return None


# ---------------------------------------------------------------------------
# Public provider: Amazon Global Selling China news
# ---------------------------------------------------------------------------


def _clean_anchor_text(value: str) -> str:
    text = re.sub(r"<[^>]+>", "", value)
    text = html_lib.unescape(text)
    text = text.replace("\u200b", "").replace("\xa0", " ")
    text = re.sub(r"^[\s●•·]+", "", text)
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def parse_public_summary(raw_html: str, summary_url: str) -> list[dict[str, Any]]:
    """Parse the official news summary page into normalized items."""

    items: dict[str, dict[str, Any]] = {}
    for match in SUMMARY_ANCHOR_RE.finditer(raw_html):
        href, inner = match.group(1), match.group(2)
        slug_match = NEWS_SLUG_RE.search(href)
        if not slug_match:
            continue
        slug = slug_match.group(1).lower()
        kind = slug_match.group(2).lower()
        yy, mm, dd = (int(slug_match.group(i)) for i in (3, 4, 5))
        try:
            published = date(2000 + yy, mm, dd)
        except ValueError:
            continue
        title = _clean_anchor_text(inner)
        if not title or len(title) < 4:
            continue
        if title in {"详细", "详情", "查看更多"}:
            continue
        url = urllib.parse.urljoin(summary_url, href.strip())
        category = CATEGORY_BY_SLUG.get(kind, "all")
        item = {
            "id": slug,
            "title": title,
            "summaryZh": None,
            "publishedAt": published.isoformat(),
            "url": url,
            "source": "amazon-global-selling",
            "site": None,
            "category": category,
        }
        existing = items.get(slug)
        if existing is None:
            items[slug] = item
        elif len(title) > len(existing["title"]):
            # The page sometimes repeats the same article with a shorter title.
            existing["title"] = title
            existing["url"] = url

    return sorted(
        items.values(),
        key=lambda item: (item["publishedAt"], item["title"]),
        reverse=True,
    )


def _meta_content(raw_html: str, key: str) -> str | None:
    lowered = key.lower()
    for match in META_TAG_RE.finditer(raw_html):
        tag = match.group(0)
        if lowered not in tag.lower():
            continue
        content = re.search(
            r"\bcontent=[\"'](.*?)[\"']", tag, re.IGNORECASE | re.DOTALL
        )
        if content:
            return html_lib.unescape(content.group(1)).strip()
    return None


def _attr(tag: str, name: str) -> str | None:
    match = re.search(
        rf"\b{re.escape(name)}=[\"'](.*?)[\"']", tag, re.IGNORECASE | re.DOTALL
    )
    return html_lib.unescape(match.group(1)).strip() if match else None


def _resolve_url(base: str, value: str) -> str:
    value = value.strip()
    if not value or value.startswith(("data:", "javascript:", "mailto:", "#")):
        return value
    if value.startswith("//"):
        return "https:" + value
    return urllib.parse.urljoin(base, value)


def _canonical_url(url: str) -> str:
    """Drop session and tracking parameters from a public article URL."""

    parts = urllib.parse.urlsplit(url)
    kept = [
        (key, value)
        for key, value in urllib.parse.parse_qsl(parts.query, keep_blank_values=True)
        if key.lower()
        not in {"gscnsessionid", "ref", "mons_sel_locale", "pf_rd_p", "pf_rd_r"}
    ]
    return urllib.parse.urlunsplit(
        (parts.scheme, parts.netloc, parts.path, urllib.parse.urlencode(kept), "")
    )


def html_to_markdown(fragment: str, base_url: str) -> str:
    """Convert the article's layout HTML to readable Markdown.

    Amazon's news pages use layout ``div``s rather than semantic article tags,
    so this is deliberately forgiving: keep links, images, headings and list
    items, turn block boundaries into newlines, and drop the rest of the markup.
    """

    text = re.sub(
        r"<(script|style|noscript)\b[^>]*>.*?</\1>", "", fragment, flags=re.I | re.S
    )
    text = re.sub(r"<!--.*?-->", "", text, flags=re.S)

    text = re.sub(r"<br\s*/?>", "\n", text, flags=re.I)

    def replace_img(match: re.Match[str]) -> str:
        tag = match.group(0)
        src = _attr(tag, "src") or _attr(tag, "data-src")
        if not src:
            return ""
        alt = _attr(tag, "alt") or "image"
        return f"\n![{alt}]({_resolve_url(base_url, src)})\n"

    text = IMG_RE.sub(replace_img, text)

    def replace_link(match: re.Match[str]) -> str:
        tag_and_text = match.group(0)
        open_tag = re.match(r"<a\b[^>]*>", tag_and_text, flags=re.I | re.S)
        href = _attr(open_tag.group(0), "href") if open_tag else None
        inner = re.sub(r"^<a\b[^>]*>|</a>$", "", tag_and_text, flags=re.I | re.S)
        label = html_lib.unescape(re.sub(r"<[^>]+>", "", inner)).strip()
        label = re.sub(r"\s+", " ", label)
        if not label or not href:
            return label
        if href.startswith(("javascript:", "#")):
            return label
        return f"[{label}]({_resolve_url(base_url, href)})"

    text = A_RE.sub(replace_link, text)

    text = re.sub(r"<li\b[^>]*>", "\n- ", text, flags=re.I)
    text = re.sub(r"</li>", "\n", text, flags=re.I)
    text = re.sub(
        r"<h([1-6])\b[^>]*>",
        lambda m: "\n" + "#" * int(m.group(1)) + " ",
        text,
        flags=re.I,
    )
    text = re.sub(r"</h[1-6]>", "\n", text, flags=re.I)
    text = re.sub(r"<td\b[^>]*>", " | ", text, flags=re.I)
    text = re.sub(r"</(p|div|tr|table|ul|ol|section|article)>", "\n", text, flags=re.I)
    text = re.sub(r"<[^>]+>", "", text)

    text = html_lib.unescape(text)
    text = text.replace("\u200b", "").replace("\xa0", " ")
    text = re.sub(r"\[XE\d+(?:\.\d+)?\]", "", text)
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r" *\n *", "\n", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    text = re.sub(r"^\s*[●•]\s*", "- ", text, flags=re.M)
    return text.strip()


def _norm_text(value: str) -> str:
    value = html_lib.unescape(value)
    value = re.sub(r"[\s\u200b\xa0]+", "", value)
    return value.casefold()


def _locate_heading(
    raw_html: str, title: str
) -> tuple[re.Match[str], str] | None:
    """Find the article's own ``<h5>`` heading.

    The page repeats titles in the top navigation and in "other news" blocks,
    so a plain string search can land on a header or a related-article card.
    The article heading is the ``h5`` whose text best matches the title.
    """

    wanted = _norm_text(title)
    best: tuple[int, re.Match[str], str] | None = None
    for match in H5_RE.finditer(raw_html):
        text = _clean_anchor_text(match.group(1))
        if not text:
            continue
        candidate = _norm_text(text)
        if not candidate:
            continue
        if candidate == wanted:
            score = 100
        elif wanted and (wanted in candidate or candidate in wanted):
            score = 80
        elif len(candidate) >= 8 and len(wanted) >= 8:
            # Compare the first 12 characters as a forgiving fallback.
            prefix = 12
            score = 40 if candidate[:prefix] == wanted[:prefix] else 0
        else:
            score = 0
        if not score:
            continue
        # The real article heading is followed by a publication date within a
        # few thousand characters. A heading in a navigation or related-news
        # block usually is not. Prefer the one that has a date below it.
        if DATE_LINE_RE.search(raw_html, match.end(), match.end() + 3000):
            score += 20
        if best is None or score > best[0]:
            best = (score, match, text)
    if best is None:
        return None
    return best[1], best[2]


def _article_body(raw_html: str, start: int) -> str:
    end = len(raw_html)
    for marker in ARTICLE_END_MARKERS:
        pos = raw_html.find(marker, start)
        if pos >= 0:
            end = min(end, pos)
    for marker in ("</main>", 'id="navFooter"', 'class="nav-footer'):
        pos = raw_html.find(marker, start)
        if pos >= 0:
            end = min(end, pos)
    return raw_html[start:end]


def parse_public_article(raw_html: str, url: str) -> dict[str, Any]:
    slug_match = NEWS_SLUG_RE.search(urllib.parse.urlparse(url).path)
    slug = (
        slug_match.group(1).lower()
        if slug_match
        else Path(urllib.parse.urlparse(url).path).stem
    )
    fallback_date = None
    if slug_match:
        try:
            fallback_date = date(
                2000 + int(slug_match.group(3)),
                int(slug_match.group(4)),
                int(slug_match.group(5)),
            )
        except ValueError:
            fallback_date = None

    title = _meta_content(raw_html, "og:title") or ""
    located = _locate_heading(raw_html, title)
    if located is None:
        # Some pages omit og:title; use the first plausible h5 as the title.
        for match in H5_RE.finditer(raw_html):
            text = _clean_anchor_text(match.group(1))
            if len(text) >= 8:
                located = (match, text)
                break
    if not title and located is not None:
        title = located[1]
    if not title:
        title = slug

    published = None
    body_start = 0
    if located is not None:
        heading, heading_text = located
        if not title:
            title = heading_text
        # The publication date is immediately below the heading. Limit the
        # search so a date from a related-article card cannot win.
        date_match = DATE_LINE_RE.search(
            raw_html, heading.end(), heading.end() + 3000
        )
        if date_match:
            try:
                published = date(
                    int(date_match.group(1)),
                    int(date_match.group(2)),
                    int(date_match.group(3)),
                )
            except ValueError:
                published = None
            body_start = date_match.end()
        else:
            body_start = heading.end()

    warnings: list[str] = []
    if published is None:
        published = fallback_date
    elif fallback_date is not None and published != fallback_date:
        warnings.append(
            f"页面显示日期 {published.isoformat()} 与 URL 日期 "
            f"{fallback_date.isoformat()} 不一致；列表按 URL 日期筛选，"
            "详情按页面日期展示。"
        )

    body_html = _article_body(raw_html, body_start)
    markdown = html_to_markdown(body_html, url)
    if len(markdown) < 40:
        raise FeedError(
            "article_parse_failed",
            "没有从页面中解析到正文。",
            hint="打开原文链接确认页面结构是否变化，或改用 linkfox provider。",
            exit_code=5,
        )

    return {
        "provider": "public",
        "id": slug,
        "title": title,
        "summaryZh": None,
        "publishedAt": published.isoformat() if published else None,
        "url": url,
        "markdown": markdown,
        "source": "amazon-global-selling",
        "warnings": warnings,
    }


def public_list(
    *,
    summary_url: str,
    start: datetime,
    end: datetime,
    category: str,
    keyword: str | None,
    page: int,
    page_size: int,
    timeout: int,
) -> dict[str, Any]:
    status, raw_html, final_url = http_request(
        summary_url,
        timeout=timeout,
        retries=2,
        headers={"Accept": "text/html,application/xhtml+xml"},
    )
    if status != 200:
        raise FeedError(
            "public_fetch_failed",
            f"官方资讯页返回 HTTP {status}。",
            hint="稍后重试，或改用 --provider linkfox。",
            exit_code=5,
        )

    items = parse_public_summary(raw_html, final_url or summary_url)
    if not items:
        raise FeedError(
            "public_parse_failed",
            "官方资讯页没有解析到条目，页面结构可能已变化。",
            hint="打开 https://gs.amazon.cn/news/summary.html 核对，或改用 linkfox。",
            exit_code=5,
        )

    start_date, end_date = start.date(), end.date()
    filtered: list[dict[str, Any]] = []
    for item in items:
        published = _date_or_none(item["publishedAt"] or "")
        if published is None or published < start_date or published > end_date:
            continue
        if category != "all" and item["category"] != category:
            continue
        if keyword and keyword.casefold() not in (
            item["title"] + " " + (item.get("summaryZh") or "")
        ).casefold():
            continue
        filtered.append(item)

    offset = (page - 1) * page_size
    page_items = filtered[offset : offset + page_size]
    next_page = page + 1 if offset + page_size < len(filtered) else None
    warnings: list[str] = []
    return {
        "provider": "public",
        "query": {
            "site": None,
            "from": start_date.isoformat(),
            "to": end_date.isoformat(),
            "category": category,
            "keyword": keyword,
            "page": page,
            "pageSize": page_size,
        },
        "returned": len(page_items),
        "items": page_items,
        "nextPage": next_page,
        "source": {
            "name": "Amazon Global Selling 官方资讯",
            "url": summary_url,
            "fetchedAt": _iso_now(),
        },
        "warnings": warnings,
    }


def public_detail(
    *, article_id: str | None, url: str | None, timeout: int
) -> dict[str, Any]:
    if url:
        target = url
    elif article_id:
        article_id = article_id.strip()
        if article_id.startswith(("http://", "https://")):
            target = article_id
        elif re.fullmatch(
            r"news-(?:notices|notics|brand|product)-\d{6}", article_id, re.I
        ):
            target = PUBLIC_ARTICLE_BASE + article_id
        else:
            raise FeedError(
                "invalid_id",
                f"public provider 的 id 应为 news-notices-YYMMDD 形式：{article_id!r}",
                hint="使用 list 返回的 id，或直接传 --url。",
                exit_code=2,
            )
    else:
        raise FeedError(
            "missing_argument",
            "detail 需要 --id 或 --url。",
            exit_code=2,
        )

    status, raw_html, final_url = http_request(
        target,
        timeout=timeout,
        retries=2,
        headers={"Accept": "text/html,application/xhtml+xml"},
    )
    if status == 404:
        raise FeedError(
            "not_found",
            "没有找到这篇资讯（HTTP 404）。",
            hint="用 list 重新获取有效的 id 或原文链接。",
            exit_code=5,
        )
    if status != 200:
        raise FeedError(
            "public_fetch_failed",
            f"原文页返回 HTTP {status}。",
            exit_code=5,
        )
    return parse_public_article(raw_html, _canonical_url(final_url or target))


# ---------------------------------------------------------------------------
# Seller Central provider: official per-marketplace "Program Policies" page
# ---------------------------------------------------------------------------

_SC_VOID = {
    "area",
    "base",
    "br",
    "col",
    "embed",
    "hr",
    "img",
    "input",
    "link",
    "meta",
    "param",
    "source",
    "track",
    "wbr",
}
_SC_BLOCK_TAGS = {"h2", "h3", "h4", "p", "li", "table", "pre", "strong", "b", "ul", "ol"}
_SC_SKIP_TAGS = {"script", "style", "noscript"}
_SC_FULL_DATE = r"(\d{4})\s*年\s*(\d{1,2})\s*月\s*(\d{1,2})\s*日"
_SC_MONTH_DAY = r"(\d{1,2})\s*月\s*(\d{1,2})\s*日"


class _DomNode:
    __slots__ = ("tag", "attrs", "children")

    def __init__(self, tag: str, attrs: list[tuple[str, str]] | None = None) -> None:
        self.tag = tag
        self.attrs = dict(attrs or [])
        self.children: list[_DomNode | str] = []


class _DomParser(HTMLParser):
    """Small, forgiving DOM builder; enough for Seller Central help HTML."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.root = _DomNode("#root")
        self.stack: list[_DomNode] = [self.root]

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str]]) -> None:
        node = _DomNode(tag, attrs)
        self.stack[-1].children.append(node)
        if tag not in _SC_VOID:
            self.stack.append(node)

    def handle_startendtag(self, tag: str, attrs: list[tuple[str, str]]) -> None:
        self.stack[-1].children.append(_DomNode(tag, attrs))

    def handle_endtag(self, tag: str) -> None:
        for index in range(len(self.stack) - 1, 0, -1):
            if self.stack[index].tag == tag:
                del self.stack[index:]
                return

    def handle_data(self, data: str) -> None:
        if data.strip():
            self.stack[-1].children.append(data)


def _sc_text(node: _DomNode | str) -> str:
    if isinstance(node, str):
        return node
    return "".join(_sc_text(child) for child in node.children)


def _sc_norm(value: str) -> str:
    return re.sub(r"\s+", " ", value).strip()


def _sc_is_empty_anchor(node: _DomNode) -> bool:
    return node.tag == "a" and not _sc_norm(_sc_text(node)) and "name" in node.attrs


def _sc_iter_blocks(node: _DomNode | str):
    if isinstance(node, str):
        return
    if node.tag in _SC_SKIP_TAGS:
        return
    if node.tag == "a" and "name" in node.attrs:
        yield node
        return
    if node.tag in _SC_BLOCK_TAGS:
        yield node
        return
    block_children = [
        child
        for child in node.children
        if not isinstance(child, str) and child.tag in _SC_BLOCK_TAGS
    ]
    if node.tag == "div" and not block_children:
        if _sc_norm(_sc_text(node)):
            yield node
        return
    for child in node.children:
        yield from _sc_iter_blocks(child)


def _sc_first_meaningful(node: _DomNode) -> tuple[str | None, _DomNode | str | None]:
    for child in node.children:
        if isinstance(child, str):
            if child.strip():
                return "text", child
        elif not _sc_is_empty_anchor(child) and _sc_norm(_sc_text(child)):
            return "elem", child
    return None, None


def _sc_title(node: _DomNode) -> tuple[str, str] | None:
    """Return ``(title, trailing_text)`` when this block starts an entry."""

    if node.tag in {"h2", "h3", "h4"}:
        title = _sc_norm(_sc_text(node))
        if re.search(r"\d{4}\s*年\s*计划政策变更", title):
            return None
        if title in {"计划政策变更", "Program Policies", "Policy Changes"}:
            return None
        return (title, "") if 3 <= len(title) <= 140 else None
    if node.tag in {"strong", "b"}:
        title = _sc_norm(_sc_text(node))
        return (title, "") if 4 <= len(title) <= 140 else None

    kind, first = _sc_first_meaningful(node)
    if kind != "elem" or not isinstance(first, _DomNode):
        return None
    if first.tag not in {"strong", "b"}:
        return None
    title = _sc_norm(_sc_text(first))
    whole = _sc_norm(_sc_text(node))
    if not title or not whole.startswith(title):
        return None
    if title.endswith(("：", ":")) or title in {
        "注意",
        "提示",
        "说明",
        "Note",
        "Important",
    }:
        return None
    rest = whole[len(title) :].strip()
    if 3 <= len(title) <= 140 and len(rest) <= 30:
        return title, rest
    return None


def _sc_inline(node: _DomNode | str, base_url: str) -> str:
    if isinstance(node, str):
        return node
    if node.tag == "br":
        return "\n"
    if node.tag == "a":
        label = _sc_norm(_sc_text(node))
        href = node.attrs.get("href", "").strip()
        if href and label:
            return f"[{label}]({_resolve_url(base_url, href)})"
        return label
    if node.tag in {"strong", "b"}:
        inner = _sc_norm(_sc_inline_children(node, base_url))
        return f"**{inner}**" if inner else ""
    if node.tag in {"em", "i"}:
        inner = _sc_norm(_sc_inline_children(node, base_url))
        return f"*{inner}*" if inner else ""
    if node.tag == "img":
        src = node.attrs.get("src") or node.attrs.get("data-src")
        return f"![image]({_resolve_url(base_url, src)})" if src else ""
    if node.tag in {"ul", "ol"}:
        return _sc_list_markdown(node, base_url)
    if node.tag == "table":
        return _sc_table_markdown(node, base_url)
    return _sc_inline_children(node, base_url)


def _sc_inline_children(node: _DomNode, base_url: str) -> str:
    return "".join(_sc_inline(child, base_url) for child in node.children)


def _sc_list_markdown(node: _DomNode, base_url: str) -> str:
    lines: list[str] = []
    for child in node.children:
        if isinstance(child, _DomNode) and child.tag == "li":
            text = _sc_norm(_sc_inline_children(child, base_url))
            if text:
                lines.append(f"- {text}")
    return "\n".join(lines)


def _sc_table_markdown(node: _DomNode, base_url: str) -> str:
    rows: list[list[str]] = []
    for row in _sc_walk_tag(node, "tr"):
        cells = [
            _sc_norm(_sc_inline_children(cell, base_url))
            for cell in row.children
            if isinstance(cell, _DomNode) and cell.tag in {"td", "th"}
        ]
        if cells:
            rows.append(cells)
    if not rows:
        return _sc_norm(_sc_text(node))
    width = max(len(row) for row in rows)
    lines = ["| " + " | ".join(row + [""] * (width - len(row))) + " |" for row in rows]
    lines.insert(1, "| " + " | ".join(["---"] * width) + " |")
    return "\n".join(lines)


def _sc_walk_tag(node: _DomNode, tag: str):
    for child in node.children:
        if isinstance(child, _DomNode):
            if child.tag == tag:
                yield child
            else:
                yield from _sc_walk_tag(child, tag)


def _sc_markdown(node: _DomNode, base_url: str) -> str:
    if node.tag in {"ul", "ol"}:
        return _sc_list_markdown(node, base_url)
    if node.tag == "table":
        return _sc_table_markdown(node, base_url)
    value = _sc_inline(node, base_url)
    value = re.sub(r"[ \t]+", " ", value)
    value = re.sub(r" *\n *", "\n", value)
    return value.strip()


def _sc_safe_date(year: int | str, month: int | str, day: int | str) -> str | None:
    try:
        return date(int(year), int(month), int(day)).isoformat()
    except (TypeError, ValueError):
        return None


def _sc_effective_date(text: str, year_hint: int) -> str | None:
    text = re.sub(r"\s+", " ", text)
    patterns = [
        r"(?:自|从|于|在)\s*" + _SC_FULL_DATE + r"\s*(?:起|开始|生效|实施|适用)",
        _SC_FULL_DATE + r"\s*(?:起|开始|生效|实施|适用)",
        r"(?:自|从|于|在)\s*" + _SC_FULL_DATE,
        r"(?:自|从|于|在)\s*" + _SC_MONTH_DAY + r"\s*(?:起|开始|生效|实施|适用)",
        r"[（(]\s*" + _SC_MONTH_DAY + r"\s*(?:生效|实施|适用)\s*[）)]",
    ]
    for pattern in patterns:
        match = re.search(pattern, text)
        if not match:
            continue
        groups = match.groups()
        if len(groups) == 3:
            value = _sc_safe_date(*groups)
        else:
            value = _sc_safe_date(year_hint, *groups)
        if value:
            return value

    start = re.match(r"^" + _SC_FULL_DATE, text)
    if start:
        value = _sc_safe_date(*start.groups())
        if value:
            return value

    for match in re.finditer(_SC_FULL_DATE, text):
        context = text[max(0, match.start() - 8) : match.end() + 10]
        if re.search(r"生效|实施|适用|起", context):
            value = _sc_safe_date(*match.groups())
            if value:
                return value

    fallback = re.search(_SC_FULL_DATE, text)
    if fallback:
        return _sc_safe_date(*fallback.groups())
    return None


def _sc_entry_id(
    site: str, year: int, title: str, occurrence: int = 1
) -> str:
    key = f"{site}|{year}|{_sc_norm(title)}"
    if occurrence > 1:
        key += f"|{occurrence}"
    digest = hashlib.sha1(key.encode("utf-8")).hexdigest()
    return f"{site}-{year}-{digest[:12]}"


def _sc_page_url(base: str, locale: str) -> str:
    return (
        f"{base.rstrip('/')}/help/hub/reference/external/"
        f"{SELLER_CENTRAL_GUID}?mons_sel_locale={locale.replace('-', '_')}"
    )


def parse_sellercentral_content(
    content: str, page_url: str, site: str
) -> list[dict[str, Any]]:
    """Parse one Seller Central policy page into normalized entries."""

    parser = _DomParser()
    parser.feed(content)
    blocks = list(_sc_iter_blocks(parser.root))

    sections: list[dict[str, Any]] = []
    current: dict[str, Any] | None = None
    entry: dict[str, Any] | None = None
    last_anchor: str | None = None

    for block in blocks:
        if block.tag == "a" and "name" in block.attrs:
            last_anchor = block.attrs["name"]
            continue
        text = _sc_norm(_sc_text(block))
        if not text:
            continue
        if block.tag == "h2":
            year_match = re.search(r"(\d{4})\s*年\s*计划政策变更", text)
            if not year_match:
                # English page fallback: "2026 Program Policies" / "2026 Policy Changes".
                year_match = re.match(r"^(\d{4})\b", text) if re.search(
                    r"Policy|Policies", text, re.IGNORECASE
                ) else None
            if year_match:
                current = {"year": int(year_match.group(1)), "entries": []}
                sections.append(current)
                entry = None
                continue
        if current is None:
            continue
        if re.match(r"^(下面|以下|The following|This page|本页)", text):
            continue

        title_info = _sc_title(block)
        if title_info is not None:
            title, rest = title_info
            entry = {
                "title": title,
                "year": current["year"],
                "body": [],
                "anchor": last_anchor,
            }
            current["entries"].append(entry)
            last_anchor = None
            if rest:
                entry["body"].append(rest)
            continue

        if entry is None:
            title = re.split(r"[。；;]", text)[0][:80] or "政策更新"
            entry = {
                "title": title,
                "year": current["year"],
                "body": [],
                "anchor": last_anchor,
            }
            current["entries"].append(entry)
            last_anchor = None
        body = _sc_markdown(block, page_url)
        if body:
            entry["body"].append(body)

    items: dict[str, dict[str, Any]] = {}
    seen_titles: dict[tuple[int, str], int] = {}
    for section in sections:
        for raw in section["entries"]:
            title = _sc_norm(raw["title"])
            body = "\n\n".join(raw["body"]).strip()
            if not title:
                continue
            key = (section["year"], title)
            occurrence = seen_titles.get(key, 0) + 1
            seen_titles[key] = occurrence
            entry_id = _sc_entry_id(
                site, section["year"], title, occurrence
            )
            anchor = raw.get("anchor")
            url = page_url + (f"#{anchor}" if anchor else "")
            effective = _sc_effective_date(f"{title}\n{body}", section["year"])
            item = {
                "id": entry_id,
                "title": title,
                "summaryZh": None,
                "publishedAt": None,
                "effectiveDate": effective,
                "year": section["year"],
                "url": url,
                "anchor": anchor,
                "source": "amazon-seller-central-policy",
                "site": site,
                "category": "policy",
                "bodyMarkdown": body,
                "_searchText": f"{title}\n{body}",
                "_bodyHash": hashlib.sha1(body.encode("utf-8")).hexdigest(),
            }
            existing = items.get(entry_id)
            if existing is None or len(body) > len(existing["bodyMarkdown"]):
                items[entry_id] = item

    return list(items.values())


def _sc_cache_path(cache_dir: str | None) -> Path:
    root = (
        Path(cache_dir).expanduser()
        if cache_dir
        else Path.home() / ".cache" / "amazon-policy-feed"
    )
    return root / "sellercentral.json"


def _sc_load_cache(path: Path) -> tuple[dict[str, Any], bool, str | None]:
    if not path.is_file():
        return {"version": 1, "sites": {}}, False, None
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        return {"version": 1, "sites": {}}, False, f"缓存读取失败，已忽略：{exc}"
    if not isinstance(payload, dict) or not isinstance(payload.get("sites"), dict):
        return {"version": 1, "sites": {}}, False, "缓存格式异常，已忽略。"
    return payload, True, None


def _sc_save_cache(path: Path, cache: dict[str, Any]) -> str | None:
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        temporary = path.with_suffix(path.suffix + ".tmp")
        temporary.write_text(
            json.dumps(cache, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
        os.replace(temporary, path)
        return None
    except OSError as exc:
        return f"缓存写入失败：{exc}"


def _sc_apply_cache(
    entries: list[dict[str, Any]],
    previous: dict[str, Any] | None,
    now: str,
    cache_existed: bool,
) -> dict[str, Any]:
    if not isinstance(previous, dict):
        previous = {}
    old_entries = previous.get("entries", {})
    if not isinstance(old_entries, dict):
        old_entries = {}
    new_entries: dict[str, Any] = {}
    for entry in entries:
        entry_id = entry["id"]
        old = old_entries.get(entry_id)
        if old:
            first_seen = old.get("firstSeenAt") or now
            if old.get("bodyHash") != entry["_bodyHash"]:
                updated = now
            else:
                updated = old.get("updatedAt") or first_seen
            entry["isNew"] = False
        else:
            first_seen = now
            updated = now
            entry["isNew"] = cache_existed
        entry["firstSeenAt"] = first_seen
        entry["updatedAt"] = updated
        new_entries[entry_id] = {
            "firstSeenAt": first_seen,
            "updatedAt": updated,
            "bodyHash": entry["_bodyHash"],
        }
    return {
        "pageVersion": (previous or {}).get("pageVersion"),
        "fetchedAt": now,
        "entries": new_entries,
    }


def _sc_normalize_output(entry: dict[str, Any], include_body: bool = False) -> dict[str, Any]:
    output = {
        "id": entry["id"],
        "title": entry["title"],
        "summaryZh": None,
        "publishedAt": None,
        "effectiveDate": entry.get("effectiveDate"),
        "year": entry.get("year"),
        "url": entry.get("url"),
        "anchor": entry.get("anchor"),
        "source": "amazon-seller-central-policy",
        "site": entry.get("site"),
        "category": "policy",
        "firstSeenAt": entry.get("firstSeenAt"),
        "updatedAt": entry.get("updatedAt"),
        "isNew": bool(entry.get("isNew")),
    }
    if include_body:
        output["markdown"] = entry.get("bodyMarkdown") or ""
    return output


def sellercentral_fetch_site(
    site: str,
    *,
    locale: str,
    timeout: int,
    base_url: str | None = None,
) -> dict[str, Any]:
    domain = SELLER_CENTRAL_DOMAINS.get(site)
    if not domain:
        raise FeedError(
            "invalid_site",
            f"Seller Central 没有配置站点：{site!r}",
            exit_code=2,
        )
    base = (base_url or f"https://{domain}").rstrip("/")
    endpoint = f"{base}/help/hub/mons-api/GetHelpTopic"
    headers = {
        "Accept": "application/json, text/plain, */*",
        "Origin": base,
        "Referer": _sc_page_url(base, locale),
    }
    status, text, _ = http_request(
        endpoint,
        method="POST",
        payload={
            "guid": SELLER_CENTRAL_GUID,
            "locale": locale,
            "statuses": ["Live"],
            "consistentRead": True,
        },
        headers=headers,
        timeout=timeout,
        retries=0,
    )
    if status in {401, 403}:
        raise FeedError(
            "sellercentral_blocked",
            f"{site} 的 Seller Central 帮助中心返回 HTTP {status}。",
            hint="该站点可能对当前网络地区限制；可改用 --provider public 或 linkfox。",
            exit_code=5,
        )
    if status != 200:
        raise FeedError(
            "sellercentral_http_error",
            f"{site} 的 Seller Central 帮助中心返回 HTTP {status}。",
            exit_code=5,
        )
    try:
        payload = json.loads(text.lstrip("\ufeff"))
    except json.JSONDecodeError as exc:
        raise FeedError(
            "sellercentral_bad_json",
            f"{site} 的 Seller Central 返回的不是 JSON，可能是登录页或风控页。",
            hint="稍后重试，或改用 --provider public / linkfox。",
            exit_code=5,
        ) from exc
    topic = payload.get("topic") or {}
    content = topic.get("content")
    if not isinstance(content, str) or not content.strip():
        raise FeedError(
            "sellercentral_empty",
            f"{site} 的 Seller Central 政策页没有正文。",
            exit_code=5,
        )
    page_url = _sc_page_url(base, locale)
    entries = parse_sellercentral_content(content, page_url, site)
    if not entries:
        raise FeedError(
            "sellercentral_parse_failed",
            f"{site} 的 Seller Central 政策页没有解析到条目。",
            hint="页面结构可能变化；请报告样例，或改用 public / linkfox。",
            exit_code=5,
        )
    return {
        "site": site,
        "pageVersion": topic.get("version"),
        "pageUrl": page_url,
        "entries": entries,
        "fetchedAt": _iso_now(),
    }


def _sc_filter_by_date(
    entries: list[dict[str, Any]],
    *,
    date_basis: str,
    start: datetime | None,
    end: datetime | None,
) -> tuple[list[dict[str, Any]], list[str]]:
    warnings: list[str] = []
    if date_basis == "all" or start is None or end is None:
        return entries, warnings

    if date_basis == "effective":
        kept: list[dict[str, Any]] = []
        missing = 0
        for entry in entries:
            value = entry.get("effectiveDate")
            if not value:
                missing += 1
                continue
            parsed = _date_or_none(value)
            if parsed is None:
                missing += 1
                continue
            if start.date() <= parsed <= end.date():
                kept.append(entry)
        if missing:
            warnings.append(
                f"{missing} 条政策未解析出生效日期，已从 effective 日期筛选中排除；"
                "可用 --date-basis all 查看全部。"
            )
        return kept, warnings

    if date_basis == "first-seen":
        start_ts, end_ts = start.timestamp(), end.timestamp()
        kept = []
        for entry in entries:
            stamps = [
                entry.get("firstSeenAt"),
                entry.get("updatedAt"),
            ]
            parsed_stamps = [
                _parse_iso_datetime(stamp)
                for stamp in stamps
                if isinstance(stamp, str)
            ]
            if any(
                stamp is not None and start_ts <= stamp.timestamp() <= end_ts
                for stamp in parsed_stamps
            ):
                kept.append(entry)
        return kept, warnings

    raise FeedError(
        "invalid_date_basis",
        f"未知日期口径：{date_basis!r}",
        exit_code=2,
    )


def sellercentral_list(
    *,
    sites: list[str],
    locale: str,
    start: datetime | None,
    end: datetime | None,
    date_basis: str,
    keyword: str | None,
    page: int,
    page_size: int,
    timeout: int,
    base_url: str | None,
    cache_dir: str | None,
    use_cache: bool,
) -> dict[str, Any]:
    if date_basis == "first-seen" and not use_cache:
        raise FeedError(
            "cache_required",
            "--date-basis first-seen 需要缓存；不要同时使用 --no-cache。",
            exit_code=2,
        )

    warnings: list[str] = []
    all_entries: list[dict[str, Any]] = []
    successes = 0
    page_urls: list[str] = []

    cache_path = _sc_cache_path(cache_dir)
    cache: dict[str, Any] = {"version": 1, "sites": {}}
    cache_existed = False
    if use_cache:
        cache, cache_existed, cache_warning = _sc_load_cache(cache_path)
        if cache_warning:
            warnings.append(cache_warning)

    now = _iso_now()
    for site in sites:
        try:
            payload = sellercentral_fetch_site(
                site, locale=locale, timeout=timeout, base_url=base_url
            )
        except FeedError as exc:
            warnings.append(f"{site}: {exc.message}")
            continue
        successes += 1
        page_urls.append(payload["pageUrl"])
        entries = payload["entries"]
        if use_cache:
            site_cache = _sc_apply_cache(
                entries,
                (cache.get("sites") or {}).get(site),
                now,
                cache_existed,
            )
            site_cache["pageVersion"] = payload.get("pageVersion")
            cache.setdefault("sites", {})[site] = site_cache
        else:
            for entry in entries:
                entry["firstSeenAt"] = None
                entry["updatedAt"] = None
                entry["isNew"] = False
        all_entries.extend(entries)

    if successes == 0:
        raise FeedError(
            "sellercentral_unavailable",
            "所有站点的 Seller Central 政策页都抓取失败。",
            hint="检查网络/地区限制；可改用 --provider public 或 linkfox。",
            exit_code=5,
        )

    if use_cache:
        save_warning = _sc_save_cache(cache_path, cache)
        if save_warning:
            warnings.append(save_warning)

    if date_basis == "first-seen":
        if not cache_existed:
            warnings.append(
                "首次运行没有历史基线；所有条目的 firstSeenAt 都是本次抓取时间，"
                "从下一次运行开始才能识别“新出现/已更新”。"
            )

    if keyword:
        needle = keyword.casefold()
        all_entries = [
            entry
            for entry in all_entries
            if needle in (entry.get("_searchText") or "").casefold()
        ]

    all_entries, date_warnings = _sc_filter_by_date(
        all_entries, date_basis=date_basis, start=start, end=end
    )
    warnings.extend(date_warnings)

    all_entries.sort(
        key=lambda entry: (
            entry.get("effectiveDate") is not None,
            entry.get("effectiveDate") or "",
            entry.get("year") or 0,
            entry.get("title") or "",
        ),
        reverse=True,
    )

    offset = (page - 1) * page_size
    page_entries = all_entries[offset : offset + page_size]
    next_page = page + 1 if offset + page_size < len(all_entries) else None

    items = [_sc_normalize_output(entry) for entry in page_entries]
    source_url = (
        page_urls[0]
        if len(page_urls) == 1
        else _sc_page_url("https://sellercentral.amazon.com", locale)
    )
    return {
        "provider": "sellercentral",
        "query": {
            "site": sites[0] if len(sites) == 1 else "all",
            "from": start.strftime("%Y-%m-%d") if start else None,
            "to": end.strftime("%Y-%m-%d") if end else None,
            "category": "policy",
            "keyword": keyword,
            "page": page,
            "pageSize": page_size,
            "dateBasis": date_basis,
            "locale": locale,
        },
        "returned": len(items),
        "items": items,
        "nextPage": next_page,
        "source": {
            "name": "Amazon Seller Central 计划政策变更",
            "url": source_url,
            "sites": sites,
            "fetchedAt": now,
        },
        "warnings": warnings,
    }


def sellercentral_detail(
    *,
    article_id: str,
    locale: str,
    timeout: int,
    base_url: str | None,
) -> dict[str, Any]:
    match = re.fullmatch(r"([A-Z]{2})-(\d{4})-([0-9a-f]{12})", article_id)
    if not match:
        raise FeedError(
            "invalid_id",
            f"Seller Central 的 id 应为 US-2026-xxxxxxxxxxxx 形式：{article_id!r}",
            hint="使用 list --provider sellercentral 返回的 id。",
            exit_code=2,
        )
    site = match.group(1)
    payload = sellercentral_fetch_site(
        site, locale=locale, timeout=timeout, base_url=base_url
    )
    for entry in payload["entries"]:
        if entry["id"] == article_id:
            normalized = _sc_normalize_output(entry, include_body=True)
            return {
                "provider": "sellercentral",
                **normalized,
                "warnings": [],
            }
    raise FeedError(
        "not_found",
        f"没有找到政策条目：{article_id}",
        hint="政策页可能已更新；请重新运行 list 获取最新 id。",
        exit_code=5,
    )


# ---------------------------------------------------------------------------
# LinkFox provider
# ---------------------------------------------------------------------------


def _api_key(explicit: str | None) -> str:
    key = (explicit or os.getenv("LINKFOXAGENT_API_KEY") or "").strip()
    if not key:
        raise FeedError(
            "missing_api_key",
            "linkfox provider 需要 LINKFOXAGENT_API_KEY。",
            hint=f"在 {LINKFOX_KEY_URL} 创建 Key，然后设置环境变量；不要写进代码。",
            exit_code=3,
        )
    return key


def _linkfox_post(
    path: str,
    payload: dict[str, Any],
    *,
    api_key: str,
    base_url: str,
    timeout: int,
) -> dict[str, Any]:
    url = base_url.rstrip("/") + path
    status, text, _ = http_request(
        url,
        method="POST",
        payload=payload,
        headers={
            "Authorization": api_key,
            "User-Agent": "LinkFox-Skill/2.0",
            "Accept": "application/json",
        },
        timeout=timeout,
        # Paid calls must not be retried automatically: a retry can double-charge.
        retries=0,
    )
    if status == 401:
        raise FeedError(
            "auth_failed",
            "LinkFox 认证失败（HTTP 401）。",
            hint=f"检查 LINKFOXAGENT_API_KEY 是否有效；可在 {LINKFOX_KEY_URL} 重新创建。",
            exit_code=3,
        )
    if status == 402:
        raise FeedError(
            "insufficient_credits",
            "LinkFox 积分不足（HTTP 402）。",
            hint="充值或更换套餐后重试；列表 15 积分/次，详情 15 积分/次。",
            exit_code=4,
        )
    if status != 200:
        raise FeedError(
            "linkfox_http_error",
            f"LinkFox 网关返回 HTTP {status}。",
            exit_code=5,
        )
    try:
        data = json.loads(text.lstrip("\ufeff"))
    except json.JSONDecodeError as exc:
        raise FeedError(
            "linkfox_bad_json",
            "LinkFox 返回的不是有效 JSON。",
            hint=f"响应片段：{text[:200]!r}",
            exit_code=5,
        ) from exc

    errcode = data.get("errcode")
    if errcode is None:
        errcode = data.get("code")
    if str(errcode) not in {"200", "0"}:
        message = data.get("errmsg") or data.get("msg") or f"业务错误码 {errcode}"
        raise FeedError(
            "linkfox_business_error",
            str(message),
            exit_code=5,
        )
    return data


def _normalize_linkfox_item(item: dict[str, Any], site: str | None) -> dict[str, Any]:
    return {
        "id": str(item.get("id") or ""),
        "title": str(item.get("title") or "").strip(),
        "summaryZh": item.get("summaryZh"),
        "publishedAt": item.get("publishedAt"),
        "url": item.get("originalUrl"),
        "source": "linkfox-amazon-policy-feed",
        "site": site,
        "category": "policy",
    }


def linkfox_list(
    *,
    api_key: str,
    base_url: str,
    site: str,
    start: datetime,
    end: datetime,
    keyword: str | None,
    page: int,
    page_size: int,
    timeout: int,
) -> dict[str, Any]:
    payload = {
        "site": site,
        "publishedAtGte": start.strftime("%Y-%m-%d %H:%M:%S"),
        "publishedAtLte": end.strftime("%Y-%m-%d %H:%M:%S"),
        "page": page,
        "pageSize": page_size,
    }
    data = _linkfox_post(
        "/amazon/policyFeed",
        payload,
        api_key=api_key,
        base_url=base_url,
        timeout=timeout,
    )
    raw_items = data.get("data")
    if not isinstance(raw_items, list):
        raise FeedError(
            "linkfox_bad_payload",
            "LinkFox 列表响应缺少 data 数组。",
            exit_code=5,
        )

    warnings: list[str] = []
    items: list[dict[str, Any]] = []
    for raw_item in raw_items:
        if not isinstance(raw_item, dict):
            continue
        item = _normalize_linkfox_item(raw_item, site)
        if not item["id"] or not item["title"]:
            warnings.append("跳过一条缺少 id/title 的记录。")
            continue
        if keyword and keyword.casefold() not in (
            item["title"] + " " + (item.get("summaryZh") or "")
        ).casefold():
            continue
        items.append(item)

    next_page = page + 1 if len(raw_items) >= page_size else None
    if next_page:
        warnings.append(
            "LinkFox 不返回总数；nextPage 仅按“本页条数 == pageSize”推断。"
        )
    if keyword:
        warnings.append(
            "keyword 只过滤本页返回结果，不会让 API 跨页搜索；"
            "需要全量匹配时先分页拉取再过滤。"
        )
    return {
        "provider": "linkfox",
        "query": {
            "site": site,
            "from": start.strftime("%Y-%m-%d %H:%M:%S"),
            "to": end.strftime("%Y-%m-%d %H:%M:%S"),
            "category": "policy",
            "keyword": keyword,
            "page": page,
            "pageSize": page_size,
        },
        "returned": len(items),
        "items": items,
        "nextPage": next_page,
        "source": {
            "name": "LinkFox 亚马逊政策资讯",
            "url": LINKFOX_SKILL_URL,
            "fetchedAt": _iso_now(),
        },
        "warnings": warnings,
    }


def linkfox_detail(
    *, api_key: str, base_url: str, article_id: str, timeout: int
) -> dict[str, Any]:
    if not re.fullmatch(r"[0-9a-zA-Z]{16,64}", article_id):
        raise FeedError(
            "invalid_id",
            f"LinkFox 的 id 应为列表返回的字符串：{article_id!r}",
            hint="先运行 list --provider linkfox，复制 items[].id。",
            exit_code=2,
        )
    data = _linkfox_post(
        "/amazon/policyFeedDetail",
        {"id": article_id},
        api_key=api_key,
        base_url=base_url,
        timeout=timeout,
    )
    markdown = data.get("stdout") or ""
    if not markdown.strip():
        raise FeedError(
            "linkfox_empty_detail",
            "LinkFox 详情响应没有正文。",
            exit_code=5,
        )
    return {
        "provider": "linkfox",
        "id": article_id,
        "title": data.get("title"),
        "summaryZh": data.get("summaryZh"),
        "publishedAt": None,
        "url": None,
        "markdown": markdown,
        "source": "linkfox-amazon-policy-feed",
        "costToken": data.get("costToken"),
    }


# ---------------------------------------------------------------------------
# Rendering
# ---------------------------------------------------------------------------


def render_list_markdown(result: dict[str, Any]) -> str:
    query = result["query"]
    provider = result["provider"]
    time_range = (
        f"{query['from']} → {query['to']}"
        if query.get("from") and query.get("to")
        else "全部"
    )
    lines = [
        "# 亚马逊政策资讯",
        "",
        f"- 数据源：{result['source']['name']}（{provider}）",
        f"- 时间范围：{time_range}",
        f"- 分类：{CATEGORY_LABELS.get(query['category'], query['category'])}",
        f"- 站点：{query.get('site') or '不限（public 源不区分站点）'}",
        f"- 关键词：{query.get('keyword') or '无'}",
        f"- 本页：{result['returned']} 条",
        "",
    ]
    if not result["items"]:
        lines.append("没有符合条件的资讯。")
    for item in result["items"]:
        date_label = item.get("effectiveDate") or item.get("publishedAt") or "日期未知"
        site_label = f" · {item['site']}" if item.get("site") else ""
        lines.append(f"## {date_label}{site_label} · {item['title']}")
        if item.get("effectiveDate"):
            lines.append("")
            lines.append(f"生效日期：{item['effectiveDate']}")
        if item.get("summaryZh"):
            lines.append("")
            lines.append(str(item["summaryZh"]).strip())
        if item.get("url"):
            lines.append("")
            lines.append(f"原文：{item['url']}")
        lines.append("")
    if result.get("nextPage"):
        lines.append(f"下一页：`--page {result['nextPage']}`")
    for warning in result.get("warnings") or []:
        lines.append(f"> 注意：{warning}")
    return "\n".join(lines).strip() + "\n"


def render_brief(result: dict[str, Any], limit: int) -> str:
    query = result["query"]
    time_range = (
        f"{query['from']} → {query['to']}"
        if query.get("from") and query.get("to")
        else "全部"
    )
    lines = [
        "# 亚马逊政策资讯简报",
        "",
        f"- 数据源：{result['source']['name']}",
        f"- 时间范围：{time_range}",
        f"- 分类：{CATEGORY_LABELS.get(query['category'], query['category'])}",
        f"- 站点：{query.get('site') or '不限'}",
        f"- 关键词：{query.get('keyword') or '无'}",
        f"- 本次纳入：{min(limit, result['returned'])} 条",
        "",
        "> 摘要用于快速筛选；生效日期、适用站点、豁免和过渡期请打开原文核对。",
        "",
    ]
    items = result["items"][:limit]
    has_summary = any(item.get("summaryZh") for item in items)
    if items and not has_summary:
        lines.append(
            "> 当前数据源不提供摘要，以下为标题清单；需要摘要时用 detail 读取原文后整理。"
        )
        lines.append("")
    if not items:
        lines.append("没有符合条件的资讯。")
    for item in items:
        date_label = item.get("effectiveDate") or item.get("publishedAt") or "日期未知"
        site_label = f" · {item['site']}" if item.get("site") else ""
        lines.append(f"## {date_label}{site_label} · {item['title']}")
        lines.append("")
        if item.get("effectiveDate"):
            lines.append(f"生效日期：{item['effectiveDate']}")
        if item.get("summaryZh"):
            lines.append(str(item["summaryZh"]).strip())
        if item.get("url"):
            lines.append("")
            lines.append(f"原文：{item['url']}")
        lines.append("")
    for warning in result.get("warnings") or []:
        lines.append(f"> 注意：{warning}")
    return "\n".join(lines).strip() + "\n"


def render_sites_markdown() -> str:
    lines = [
        "# 亚马逊站点代码",
        "",
        "| 代码 | 站点 | Seller Central 域名 |",
        "|---|---|---|",
    ]
    for code, name in SITE_CODES.items():
        domain = SELLER_CENTRAL_DOMAINS.get(code, "")
        lines.append(f"| `{code}` | {name} | `{domain}` |")
    lines.append("")
    lines.append(
        "`sellercentral` 和 `linkfox` 支持站点筛选；`public` 是全球开店中文资讯，不使用站点代码。"
    )
    return "\n".join(lines) + "\n"


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------


def _print_json(payload: dict[str, Any], pretty: bool) -> None:
    print(
        json.dumps(
            payload,
            ensure_ascii=False,
            indent=2 if pretty else None,
            sort_keys=False,
        )
    )


def _common_options(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        "--provider",
        choices=["sellercentral", "public", "linkfox", "auto"],
        default="auto",
        help=(
            "sellercentral（官方站点政策页，默认有 --site 时）、public（官方中文资讯，"
            "默认无 --site 时）、linkfox（需 Key）或 auto。"
        ),
    )
    parser.add_argument(
        "--timeout", type=int, default=30, help="单次请求超时秒数，默认 30。"
    )
    parser.add_argument(
        "--base-url",
        default=os.getenv("LINKFOX_BASE_URL", LINKFOX_GATEWAY),
        help="LinkFox 网关地址（测试/代理用）。",
    )
    parser.add_argument(
        "--summary-url",
        default=os.getenv("AMAZON_POLICY_SUMMARY_URL", PUBLIC_SUMMARY_URL),
        help="public provider 的列表页地址。",
    )
    parser.add_argument(
        "--sellercentral-base",
        default=None,
        help="Seller Central 基地址（测试/代理用；默认按站点域名）。",
    )
    parser.add_argument(
        "--locale",
        default="zh-CN",
        help="Seller Central 语言，例如 zh-CN、en-US、ja-JP。",
    )
    parser.add_argument(
        "--date-basis",
        choices=["effective", "first-seen", "all"],
        default="effective",
        help=(
            "sellercentral 的日期口径：effective（生效日期，默认）、"
            "first-seen（首次看到/最后更新，需要缓存）、all（不过滤）。"
        ),
    )
    parser.add_argument(
        "--cache-dir",
        default=None,
        help="sellercentral 缓存目录，默认 ~/.cache/amazon-policy-feed。",
    )
    parser.add_argument(
        "--no-cache",
        action="store_true",
        help="不读写 sellercentral 缓存（first-seen 口径将不可用）。",
    )
    parser.add_argument(
        "--api-key",
        default=None,
        help="LinkFox Key；优先用 LINKFOXAGENT_API_KEY 环境变量。",
    )


def _window_options(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--days", type=int, default=None, help="最近 N 天，默认 30。")
    parser.add_argument("--from", dest="from_value", default=None, help="开始日期。")
    parser.add_argument("--to", dest="to_value", default=None, help="结束日期。")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="policy_feed.py",
        description=(
            "Query Amazon seller policy news (Seller Central policy pages, "
            "public news feed, or LinkFox API)."
        ),
    )
    parser.add_argument("--version", action="version", version=VERSION)
    subparsers = parser.add_subparsers(dest="command", required=True)

    list_parser = subparsers.add_parser(
        "list", help="List policy news for a date range."
    )
    _common_options(list_parser)
    _window_options(list_parser)
    list_parser.add_argument(
        "--site",
        default=None,
        help="站点代码，如 US、UK、DE；sellercentral 可用 all 或逗号分隔。",
    )
    list_parser.add_argument(
        "--category",
        choices=["policy", "brand", "product", "all"],
        default="policy",
        help="public 源分类；sellercentral / linkfox 固定为 policy（all 等价）。",
    )
    list_parser.add_argument("--keyword", default=None, help="标题/摘要关键词过滤。")
    list_parser.add_argument("--page", type=int, default=1, help="页码，从 1 开始。")
    list_parser.add_argument(
        "--page-size", type=int, default=20, help="每页条数，1-100。"
    )
    list_parser.add_argument(
        "--format", choices=["json", "markdown"], default="json", help="输出格式。"
    )
    list_parser.add_argument("--pretty", action="store_true", help="JSON 缩进输出。")

    detail_parser = subparsers.add_parser("detail", help="Read one article.")
    _common_options(detail_parser)
    detail_parser.add_argument(
        "--site", default=None, help="可选站点代码；auto 模式下用于选择 provider。"
    )
    detail_parser.add_argument("--id", default=None, help="列表返回的 id。")
    detail_parser.add_argument("--url", default=None, help="public 原文链接。")
    detail_parser.add_argument(
        "--format", choices=["json", "markdown"], default="json", help="输出格式。"
    )
    detail_parser.add_argument("--pretty", action="store_true")

    brief_parser = subparsers.add_parser("brief", help="Render a Markdown briefing.")
    _common_options(brief_parser)
    _window_options(brief_parser)
    brief_parser.add_argument("--site", default=None)
    brief_parser.add_argument(
        "--category",
        choices=["policy", "brand", "product", "all"],
        default="policy",
    )
    brief_parser.add_argument("--keyword", default=None)
    brief_parser.add_argument("--limit", type=int, default=10, help="简报条数，默认 10。")
    brief_parser.add_argument("--format", choices=["markdown", "json"], default="markdown")

    sites_parser = subparsers.add_parser("sites", help="List marketplace codes.")
    sites_parser.add_argument(
        "--format", choices=["json", "markdown"], default="markdown"
    )

    return parser


def _validate_paging(page: int, page_size: int) -> None:
    if page < 1:
        raise FeedError("invalid_paging", "--page 必须 >= 1。", exit_code=2)
    if page_size < 1 or page_size > 100:
        raise FeedError(
            "invalid_paging", "--page-size 必须在 1 到 100 之间。", exit_code=2
        )


def _normalize_site(site: str | None) -> str | None:
    if site is None:
        return None
    code = site.strip().upper()
    if code not in SITE_CODES:
        raise FeedError(
            "invalid_site",
            f"未知站点代码：{site!r}",
            hint="运行 sites 查看可用代码，例如 US、UK、DE、JP。",
            exit_code=2,
        )
    return code


def _normalize_sites(site: str | None) -> list[str]:
    if site is None:
        return ["US"]
    value = site.strip()
    if value.lower() == "all":
        return list(SITE_CODES)
    codes = [part.strip().upper() for part in value.split(",") if part.strip()]
    if not codes:
        raise FeedError(
            "invalid_site",
            "站点不能为空。",
            exit_code=2,
        )
    for code in codes:
        if code not in SITE_CODES:
            raise FeedError(
                "invalid_site",
                f"未知站点代码：{code!r}",
                hint="运行 sites 查看可用代码，例如 US、UK、DE、JP。",
                exit_code=2,
            )
    return codes


def _effective_provider(requested: str, site: str | None) -> tuple[str, list[str]]:
    warnings: list[str] = []
    if requested == "auto":
        if site:
            return "sellercentral", warnings
        return "public", warnings
    if requested == "public" and site:
        warnings.append(
            "public provider 不支持站点筛选，--site 已忽略；要按站点查请用 "
            "--provider sellercentral。"
        )
    return requested, warnings


def command_list(args: argparse.Namespace) -> dict[str, Any]:
    _validate_paging(args.page, args.page_size)
    raw_site = (args.site or "").strip() or None
    if raw_site and (raw_site.lower() == "all" or "," in raw_site):
        site = None
        provider, warnings = _effective_provider(args.provider, raw_site)
    else:
        site = _normalize_site(raw_site)
        provider, warnings = _effective_provider(args.provider, site)

    if provider != "sellercentral" and raw_site and (
        raw_site.lower() == "all" or "," in raw_site
    ):
        raise FeedError(
            "invalid_site",
            "多站点（all 或逗号分隔）只支持 sellercentral provider。",
            exit_code=2,
        )

    if provider == "sellercentral":
        if args.date_basis == "all" and (
            args.days is not None or args.from_value or args.to_value
        ):
            raise FeedError(
                "invalid_date_basis",
                "--date-basis all 不能和 --days/--from/--to 同时使用。",
                exit_code=2,
            )
        if args.category not in {"policy", "all"}:
            raise FeedError(
                "unsupported_category",
                "Seller Central 政策页只有 policy 类；不能指定 brand/product。",
                exit_code=2,
            )
        if args.date_basis == "all":
            start, end = None, None
        else:
            start, end = resolve_window(args.days, args.from_value, args.to_value)
        try:
            result = sellercentral_list(
                sites=_normalize_sites(args.site),
                locale=args.locale,
                start=start,
                end=end,
                date_basis=args.date_basis,
                keyword=args.keyword,
                page=args.page,
                page_size=args.page_size,
                timeout=args.timeout,
                base_url=args.sellercentral_base,
                cache_dir=args.cache_dir,
                use_cache=not args.no_cache,
            )
        except FeedError as exc:
            if args.provider != "auto":
                raise
            warnings.append(
                f"sellercentral 抓取失败，已回退 public（不做站点筛选）：{exc.message}"
            )
            start, end = resolve_window(args.days, args.from_value, args.to_value)
            result = public_list(
                summary_url=args.summary_url,
                start=start,
                end=end,
                category=args.category,
                keyword=args.keyword,
                page=args.page,
                page_size=args.page_size,
                timeout=args.timeout,
            )
    elif provider == "linkfox":
        start, end = resolve_window(args.days, args.from_value, args.to_value)
        if args.date_basis != "effective":
            raise FeedError(
                "unsupported_date_basis",
                "LinkFox provider 只支持 --date-basis effective。",
                exit_code=2,
            )
        if args.category not in {"policy", "all"}:
            raise FeedError(
                "unsupported_category",
                "LinkFox 政策接口只返回政策类资讯，不能指定 brand/product。",
                exit_code=2,
            )
        result = linkfox_list(
            api_key=_api_key(args.api_key),
            base_url=args.base_url,
            site=site or "US",
            start=start,
            end=end,
            keyword=args.keyword,
            page=args.page,
            page_size=args.page_size,
            timeout=args.timeout,
        )
    else:
        start, end = resolve_window(args.days, args.from_value, args.to_value)
        if args.date_basis != "effective":
            raise FeedError(
                "unsupported_date_basis",
                "public provider 只支持 --date-basis effective。",
                exit_code=2,
            )
        result = public_list(
            summary_url=args.summary_url,
            start=start,
            end=end,
            category=args.category,
            keyword=args.keyword,
            page=args.page,
            page_size=args.page_size,
            timeout=args.timeout,
        )
    result["warnings"] = warnings + result.get("warnings", [])
    return result


def command_detail(args: argparse.Namespace) -> dict[str, Any]:
    site = _normalize_site(args.site)
    warnings: list[str] = []
    if args.provider == "auto":
        if args.id and re.fullmatch(r"[A-Z]{2}-\d{4}-[0-9a-f]{12}", args.id):
            provider = "sellercentral"
        elif args.id and re.fullmatch(r"[0-9a-zA-Z]{16,64}", args.id):
            provider = "linkfox"
        else:
            provider = "public"
    else:
        provider = args.provider
    if provider == "public" and site:
        warnings.append(
            "public provider 不支持站点筛选，--site 已忽略；要按站点查请用 "
            "--provider sellercentral。"
        )
    if provider == "sellercentral":
        if not args.id:
            raise FeedError(
                "missing_argument", "sellercentral detail 需要 --id。", exit_code=2
            )
        id_site = args.id.split("-", 1)[0].upper()
        if site and site != id_site:
            raise FeedError(
                "site_mismatch",
                f"--site {site} 与 id 里的站点 {id_site} 不一致。",
                exit_code=2,
            )
        result = sellercentral_detail(
            article_id=args.id,
            locale=args.locale,
            timeout=args.timeout,
            base_url=args.sellercentral_base,
        )
    elif provider == "linkfox":
        if not args.id:
            raise FeedError("missing_argument", "linkfox detail 需要 --id。", exit_code=2)
        result = linkfox_detail(
            api_key=_api_key(args.api_key),
            base_url=args.base_url,
            article_id=args.id,
            timeout=args.timeout,
        )
    else:
        result = public_detail(article_id=args.id, url=args.url, timeout=args.timeout)
    result["warnings"] = warnings + result.get("warnings", [])
    return result


def command_brief(args: argparse.Namespace) -> dict[str, Any]:
    if args.limit < 1 or args.limit > 100:
        raise FeedError("invalid_limit", "--limit 必须在 1 到 100 之间。", exit_code=2)
    # Reuse list with a page large enough for the requested brief.
    list_args = argparse.Namespace(**vars(args))
    list_args.page = 1
    list_args.page_size = args.limit
    list_args.pretty = False
    result = command_list(list_args)
    result["briefMarkdown"] = render_brief(result, args.limit)
    return result


def command_sites(args: argparse.Namespace) -> dict[str, Any]:
    return {
        "sites": [
            {
                "code": code,
                "name": name,
                "sellerCentralDomain": SELLER_CENTRAL_DOMAINS.get(code),
            }
            for code, name in SITE_CODES.items()
        ],
        "note": (
            "sellercentral 和 linkfox 支持站点筛选；"
            "public 为全球开店中文资讯，不使用站点代码。"
        ),
    }


def main(argv: Iterable[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(list(argv) if argv is not None else None)
    try:
        if args.command == "list":
            result = command_list(args)
        elif args.command == "detail":
            result = command_detail(args)
        elif args.command == "brief":
            result = command_brief(args)
        elif args.command == "sites":
            result = command_sites(args)
        else:  # pragma: no cover - argparse enforces choices
            raise FeedError("unknown_command", args.command, exit_code=2)
    except FeedError as exc:
        error = {
            "ok": False,
            "error": {
                "code": exc.code,
                "message": exc.message,
                "hint": exc.hint,
            },
        }
        print(json.dumps(error, ensure_ascii=False), file=sys.stderr)
        return exc.exit_code

    pretty = bool(getattr(args, "pretty", False))
    output_format = getattr(args, "format", "json")
    if args.command == "sites":
        if output_format == "json":
            _print_json(result, pretty)
        else:
            print(render_sites_markdown())
    elif args.command == "brief":
        if output_format == "json":
            _print_json(result, pretty)
        else:
            print(result["briefMarkdown"])
    elif output_format == "markdown":
        print(render_list_markdown(result) if args.command == "list" else result["markdown"])
    else:
        _print_json(result, pretty)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
