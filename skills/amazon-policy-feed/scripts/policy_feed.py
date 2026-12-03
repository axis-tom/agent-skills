#!/usr/bin/env python3
"""Amazon seller policy feed.

Two providers:

* ``public``  - Amazon Global Selling China's public news feed (no key).
* ``linkfox`` - LinkFox policy feed API (``LINKFOXAGENT_API_KEY``).

Only the Python standard library is used so the skill works from a zip.
"""

from __future__ import annotations

import argparse
import gzip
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
from pathlib import Path
from typing import Any, Iterable

VERSION = "0.1.0"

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
    lines = [
        "# 亚马逊政策资讯",
        "",
        f"- 数据源：{result['source']['name']}（{provider}）",
        f"- 时间范围：{query['from']} → {query['to']}",
        f"- 分类：{CATEGORY_LABELS.get(query['category'], query['category'])}",
        f"- 站点：{query.get('site') or '不限（public 源不区分站点）'}",
        f"- 关键词：{query.get('keyword') or '无'}",
        f"- 本页：{result['returned']} 条",
        "",
    ]
    if not result["items"]:
        lines.append("没有符合条件的资讯。")
    for item in result["items"]:
        lines.append(f"## {item.get('publishedAt') or '日期未知'} · {item['title']}")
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
    lines = [
        "# 亚马逊政策资讯简报",
        "",
        f"- 数据源：{result['source']['name']}",
        f"- 时间范围：{query['from']} → {query['to']}",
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
        lines.append(f"## {item.get('publishedAt') or '日期未知'} · {item['title']}")
        lines.append("")
        if item.get("summaryZh"):
            lines.append(str(item["summaryZh"]).strip())
        if item.get("url"):
            lines.append("")
            lines.append(f"原文：{item['url']}")
        lines.append("")
    return "\n".join(lines).strip() + "\n"


def render_sites_markdown() -> str:
    lines = ["# 亚马逊站点代码", "", "| 代码 | 站点 |", "|---|---|"]
    for code, name in SITE_CODES.items():
        lines.append(f"| `{code}` | {name} |")
    lines.append("")
    lines.append("`public` provider 不使用站点代码；站点筛选请用 `--provider linkfox`。")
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
        choices=["public", "linkfox", "auto"],
        default="public",
        help="public（免费官方源，默认）、linkfox（需 Key）或 auto。",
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
        description="Query Amazon seller policy news (public feed or LinkFox API).",
    )
    parser.add_argument("--version", action="version", version=VERSION)
    subparsers = parser.add_subparsers(dest="command", required=True)

    list_parser = subparsers.add_parser(
        "list", help="List policy news for a date range."
    )
    _common_options(list_parser)
    _window_options(list_parser)
    list_parser.add_argument("--site", default=None, help="LinkFox 站点代码，如 US。")
    list_parser.add_argument(
        "--category",
        choices=["policy", "brand", "product", "all"],
        default="policy",
        help="public 源分类；linkfox 固定为 policy。",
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


def _effective_provider(requested: str, site: str | None) -> tuple[str, list[str]]:
    warnings: list[str] = []
    if requested == "auto":
        if site and (os.getenv("LINKFOXAGENT_API_KEY") or "").strip():
            return "linkfox", warnings
        if site:
            warnings.append(
                "指定了 --site 但没有 LINKFOXAGENT_API_KEY；已回退到 public，"
                "public 不支持站点筛选。"
            )
        return "public", warnings
    if requested == "public" and site:
        warnings.append(
            "public provider 不支持站点筛选，--site 已忽略；要按站点查请用 "
            "--provider linkfox。"
        )
    return requested, warnings


def command_list(args: argparse.Namespace) -> dict[str, Any]:
    _validate_paging(args.page, args.page_size)
    start, end = resolve_window(args.days, args.from_value, args.to_value)
    site = _normalize_site(args.site)
    provider, warnings = _effective_provider(args.provider, site)
    if provider == "linkfox":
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
    provider, warnings = _effective_provider(args.provider, site)
    if provider == "linkfox":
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
        "sites": [{"code": code, "name": name} for code, name in SITE_CODES.items()],
        "note": "站点筛选仅 linkfox provider 支持；public 为全球开店中文资讯。",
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
