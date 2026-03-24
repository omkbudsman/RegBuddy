"""Shared helpers for openFDA ETL scripts (HTTP, hashing, S3 bucket ensure)."""

from __future__ import annotations

import hashlib
import logging
import time
from typing import Any

import requests

logger = logging.getLogger(__name__)


def sha256_bytes(data: bytes) -> str:
    """Return lowercase hex SHA-256 of *data*."""
    return hashlib.sha256(data).hexdigest()


def sha256_text(text: str) -> str:
    """Return lowercase hex SHA-256 of *text* encoded as UTF-8."""
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def fetch_json(url: str, *, params: dict[str, Any] | None = None) -> dict[str, Any]:
    """GET *url* with JSON response; raises on non-2xx."""
    response = requests.get(
        url,
        params=params,
        timeout=60,
        headers={"User-Agent": "RegBuddy-ETL/0.1"},
    )
    response.raise_for_status()
    return response.json()


def fetch_url(
    url: str,
    *,
    timeout: int = 120,
    headers: dict[str, str] | None = None,
    retries: int = 3,
    backoff_sec: float = 2.0,
) -> tuple[bytes, str | None]:
    """GET *url*; return body bytes and Content-Type. Retries on transient failures."""
    hdrs = headers or {
        "User-Agent": "RegBuddy-ETL/0.1 (+https://github.com/)",
        "Accept": "*/*",
    }
    last_err: Exception | None = None
    for attempt in range(retries):
        try:
            r = requests.get(url, timeout=timeout, headers=hdrs)
            r.raise_for_status()
            ct = r.headers.get("Content-Type")
            return r.content, ct.split(";")[0].strip() if ct else None
        except Exception as e:
            last_err = e
            logger.warning("fetch attempt %s failed for %s: %s", attempt + 1, url, e)
            if attempt < retries - 1:
                time.sleep(backoff_sec * (attempt + 1))
    assert last_err is not None
    raise last_err


def s3_key_from_uri(uri: str, bucket: str) -> str | None:
    """Extract object key from ``s3://bucket/key...`` URI."""
    if not uri.startswith("s3://"):
        return None
    rest = uri[5:]
    if "/" not in rest:
        return None
    b, key = rest.split("/", 1)
    if b != bucket:
        return None
    return key


def ensure_bucket(storage: Any) -> None:
    """Ensure the configured S3 bucket exists (creates it for MinIO when missing)."""
    client = storage._client
    bucket = storage._bucket
    try:
        client.head_bucket(Bucket=bucket)
    except Exception:
        try:
            client.create_bucket(Bucket=bucket)
            logger.info("created bucket %s", bucket)
        except Exception as exc:
            logger.warning("could not ensure bucket %s: %s", bucket, exc)
