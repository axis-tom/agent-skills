"""Shared, dependency-free client for the NovaComply skill scripts.

Only the Python standard library is used so the skill runs out of the box.
"""

from __future__ import annotations

import hashlib
import json
import mimetypes
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
from datetime import datetime
from pathlib import Path
from typing import Any

DEFAULT_BASE_URL = "https://novacomply.mira-wlyl5698.workers.dev"
USER_AGENT = "NovaComply-Skill/1.0"
SLUG = "novacomply-listing-compliance"
SMALL_THRESHOLD = 8000
CACHE_TTL_SECONDS = 24 * 60 * 60

TERMINAL_JOB_STATES = {"completed", "failed", "cancelled"}
STATUS_ORDER = {"block": 0, "manual_review": 1, "pass": 2}


class SkillError(Exception):
    """Raised for usage, transport, or protocol failures."""


def base_url(override: str | None = None) -> str:
    value = override or os.getenv("NOVACOMPLY_API_BASE") or DEFAULT_BASE_URL
    return value.rstrip("/")


def _decode(raw: bytes) -> Any:
    text = raw.decode("utf-8", errors="replace")
    try:
        return json.loads(text)
    except json.JSONDecodeError as exc:
        raise SkillError(f"响应不是合法 JSON：{text[:300]!r}") from exc


def request_json(
    method: str,
    path: str,
    payload: Any = None,
    *,
    base: str | None = None,
    timeout: float = 120,
) -> Any:
    """Call a JSON endpoint and return the decoded body."""
    url = f"{base_url(base)}{path}"
    data = None
    headers = {"Accept": "application/json", "User-Agent": USER_AGENT}
    if payload is not None:
        data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        headers["Content-Type"] = "application/json; charset=utf-8"
    request = urllib.request.Request(url, data=data, method=method, headers=headers)
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            raw = response.read()
            status = response.status
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")
        raise SkillError(f"{method} {path} 返回 HTTP {exc.code}：{body[:500]}") from exc
    except urllib.error.URLError as exc:
        raise SkillError(
            f"无法连接 {url}：{exc.reason}。检查网络/代理（HTTPS_PROXY）"
            "或 NOVACOMPLY_API_BASE。"
        ) from exc
    except TimeoutError as exc:
        raise SkillError(f"{method} {path} 超时（{timeout}s）") from exc
    if not 200 <= status < 300:
        raise SkillError(f"{method} {path} 返回 HTTP {status}")
    return _decode(raw)


def get(path: str, query: dict[str, Any] | None = None, **kwargs: Any) -> Any:
    if query:
        clean = {key: value for key, value in query.items() if value is not None}
        path = f"{path}?{urllib.parse.urlencode(clean)}"
    return request_json("GET", path, **kwargs)


def post_file(
    path: str,
    file_path: str | Path,
    *,
    field: str = "file",
    base: str | None = None,
    timeout: float = 180,
) -> Any:
    """Upload one file as multipart/form-data using only the standard library."""
    file_path = Path(file_path)
    try:
        content = file_path.read_bytes()
    except OSError as exc:
        raise SkillError(f"无法读取文件 {file_path}：{exc}") from exc

    boundary = f"----novacomply{uuid.uuid4().hex}"
    filename = file_path.name.replace('"', "_")
    content_type = mimetypes.guess_type(filename)[0] or "application/octet-stream"
    head = (
        f"--{boundary}\r\n"
        f'Content-Disposition: form-data; name="{field}"; filename="{filename}"\r\n'
        f"Content-Type: {content_type}\r\n\r\n"
    ).encode("utf-8")
    tail = f"\r\n--{boundary}--\r\n".encode("utf-8")
    body = head + content + tail

    url = f"{base_url(base)}{path}"
    request = urllib.request.Request(
        url,
        data=body,
        method="POST",
        headers={
            "Accept": "application/json",
            "User-Agent": USER_AGENT,
            "Content-Type": f"multipart/form-data; boundary={boundary}",
        },
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            raw = response.read()
            status = response.status
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")
        raise SkillError(f"{path} 返回 HTTP {exc.code}：{detail[:500]}") from exc
    except urllib.error.URLError as exc:
        raise SkillError(f"无法连接 {url}：{exc.reason}。检查网络/代理。") from exc
    if not 200 <= status < 300:
        raise SkillError(f"{path} 返回 HTTP {status}")
    return _decode(raw)


def build_review_request(obj: dict[str, Any], market: str | None = None) -> dict[str, Any]:
    """Accept either a bare listing or a full review request."""
    if not isinstance(obj, dict):
        raise SkillError("输入必须是 JSON 对象")
    if "listing" in obj:
        request = dict(obj)
    else:
        request = {"listing": obj}
    if market:
        request["market"] = market
    if not request.get("market"):
        request["market"] = "NovaMart-US"
    return request


def review(obj: dict[str, Any], market: str | None = None, **kwargs: Any) -> Any:
    return request_json("POST", "/v1/reviews", build_review_request(obj, market), **kwargs)


# ---------------------------------------------------------------------------
# Batch jobs


def create_job(
    items: list[dict[str, Any]], market: str | None = None, **kwargs: Any
) -> dict[str, Any]:
    body: dict[str, Any] = {"items": items}
    if market:
        body["market"] = market
    return request_json("POST", "/v1/batch-jobs", body, **kwargs)


def poll_job(
    job_id: str,
    *,
    interval: float = 1.5,
    max_wait: float = 1800,
    base: str | None = None,
    timeout: float = 120,
    on_progress: Any = None,
) -> dict[str, Any]:
    deadline = time.monotonic() + max_wait
    while True:
        job = request_json("GET", f"/v1/batch-jobs/{job_id}", base=base, timeout=timeout)
        if not isinstance(job, dict):
            raise SkillError("任务状态响应格式异常")
        if on_progress:
            on_progress(job)
        if job.get("status") in TERMINAL_JOB_STATES:
            return job
        if time.monotonic() >= deadline:
            raise SkillError(
                f"任务 {job_id} 在 {max_wait}s 内未完成，最后状态：{job.get('status')}"
            )
        time.sleep(interval)


def fetch_job_results(
    job: dict[str, Any],
    *,
    page_size: int = 200,
    base: str | None = None,
    timeout: float = 120,
) -> list[dict[str, Any]]:
    job_id = job.get("job_id")
    if not job_id:
        raise SkillError("任务响应缺少 job_id")
    total = int(job.get("processed") or job.get("total") or 0)
    results: list[dict[str, Any]] = []
    offset = 0
    while offset < total:
        # Pass offset/limit explicitly so the loop is independent of any
        # server-side default.
        page = get(
            f"/v1/batch-jobs/{job_id}/results",
            {"offset": offset, "limit": page_size},
            base=base,
            timeout=timeout,
        )
        if not isinstance(page, dict):
            raise SkillError("任务结果响应格式异常")
        batch = page.get("results") or []
        if not batch:
            break
        results.extend(batch)
        offset += len(batch)
        if len(batch) < page_size:
            break
    return results


# ---------------------------------------------------------------------------
# Output, cache, and printing


def session_name() -> str:
    raw = os.getenv("SESSION_ID") or "default"
    cleaned = re.sub(r"[^A-Za-z0-9._-]+", "-", raw).strip("-._")
    return cleaned or "default"


def data_dir(out_dir: str | Path | None = None) -> Path:
    if out_dir:
        directory = Path(out_dir)
    else:
        directory = (
            Path.cwd()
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
        raise SkillError(
            f"输出目录不可写：{directory}（按约定不回退到临时目录）"
        ) from exc
    return directory


def save_json(payload: Any, stem: str, out_dir: str | Path | None = None) -> Path:
    directory = data_dir(out_dir)
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    path = directory / f"{stem}-{stamp}.json"
    counter = 1
    while path.exists():
        counter += 1
        path = directory / f"{stem}-{stamp}-{counter}.json"
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return path


def _cache_file(namespace: str, key: Any) -> Path:
    raw = json.dumps(key, sort_keys=True, ensure_ascii=False)
    digest = hashlib.sha256(raw.encode("utf-8")).hexdigest()[:16]
    directory = Path.cwd() / "novacomply" / ".cache" / namespace
    try:
        directory.mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        raise SkillError(f"缓存目录不可写：{directory}") from exc
    return directory / f"{digest}.json"


def load_cache(namespace: str, key: Any) -> Any | None:
    path = _cache_file(namespace, key)
    if not path.is_file():
        return None
    try:
        if time.time() - path.stat().st_mtime > CACHE_TTL_SECONDS:
            return None
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    if isinstance(payload, dict):
        payload["_cache"] = {"hit": True}
    return payload


def save_cache(namespace: str, key: Any, payload: Any) -> None:
    path = _cache_file(namespace, key)
    try:
        temp = path.with_name(f".{uuid.uuid4().hex}.tmp")
        temp.write_text(
            json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        temp.replace(path)
    except OSError:
        # Cache is an optimization; never fail the review because of it.
        pass


def summarize(payload: Any) -> Any:
    if not isinstance(payload, dict):
        if isinstance(payload, list):
            return {
                "type": "list",
                "count": len(payload),
                "sample": payload[:3],
            }
        return payload
    summary: dict[str, Any] = {"top_level_keys": list(payload)}
    scalars = (
        "status",
        "review_id",
        "market",
        "markets",
        "degraded_reason",
        "review_reason",
        "format",
        "total_rows",
        "total",
        "processed",
        "status_counts",
        "degraded_count",
        "elapsed_ms",
        "issues",
        "mapping",
        "ignored_columns",
        "sheets",
        "job_id",
    )
    for key in scalars:
        if key in payload:
            summary[key] = payload[key]
    for key, value in payload.items():
        if isinstance(value, list) and key not in summary:
            summary[f"{key}_count"] = len(value)
            if value:
                summary[f"{key}_sample"] = value[:3]
    return summary


def print_payload(payload: Any, path: Path, *, inline: bool = False) -> None:
    serialized = json.dumps(payload, ensure_ascii=False, indent=2)
    size = len(serialized.encode("utf-8"))
    print(f"Saved full response: {path} ({size} bytes)")
    if inline or size <= SMALL_THRESHOLD:
        print(serialized)
    else:
        print(f"Response exceeds {SMALL_THRESHOLD} bytes; summary:")
        print(json.dumps(summarize(payload), ensure_ascii=False, indent=2))


def sort_results(results: list[dict[str, Any]]) -> list[dict[str, Any]]:
    def key(item: dict[str, Any]) -> tuple[int, str]:
        status = (item.get("review") or {}).get("status")
        return STATUS_ORDER.get(status, 9), str(item.get("case_id") or item.get("sku") or "")

    return sorted(results, key=key)


def status_counts(results: list[dict[str, Any]]) -> dict[str, int]:
    counts = {"block": 0, "manual_review": 0, "pass": 0}
    for item in results:
        status = (item.get("review") or {}).get("status")
        if status in counts:
            counts[status] += 1
    return counts


def degraded_count(results: list[dict[str, Any]]) -> int:
    return sum(
        1
        for item in results
        if (item.get("review") or {}).get("degraded_reason")
    )


def file_digest(path: str | Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def print_progress(job: dict[str, Any]) -> None:
    total = job.get("total") or 0
    processed = job.get("processed") or 0
    print(
        f"[job {job.get('job_id')}] {job.get('status')} "
        f"{processed}/{total}",
        file=sys.stderr,
    )
