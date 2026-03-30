"""S3-compatible storage (AWS S3, MinIO, etc.)."""

from __future__ import annotations

import logging
from typing import TYPE_CHECKING

import boto3
from botocore.client import BaseClient
from botocore.exceptions import ClientError

from app.core.config import Settings

if TYPE_CHECKING:
    pass

logger = logging.getLogger(__name__)


class S3ObjectStorage:
    """Boto3-backed object storage implementing ObjectStorage protocol."""

    def __init__(self, settings: Settings) -> None:
        self._bucket = settings.s3_bucket
        self._prefix = settings.s3_key_prefix.strip().strip("/")
        session = boto3.session.Session()
        client_kw: dict = {
            "service_name": "s3",
            "region_name": settings.s3_region,
            "aws_access_key_id": settings.s3_access_key or None,
            "aws_secret_access_key": settings.s3_secret_key or None,
        }
        if settings.s3_endpoint_url:
            client_kw["endpoint_url"] = settings.s3_endpoint_url
        self._client: BaseClient = session.client(**client_kw)

    def _full_key(self, key: str) -> str:
        key = key.lstrip("/")
        if self._prefix:
            return f"{self._prefix}/{key}"
        return key

    def put_bytes(self, key: str, data: bytes, content_type: str | None = None) -> str:
        fk = self._full_key(key)
        extra: dict = {}
        if content_type:
            extra["ContentType"] = content_type
        self._client.put_object(Bucket=self._bucket, Key=fk, Body=data, **extra)
        return self.uri_for_key(key)

    def get_bytes(self, key: str) -> bytes:
        fk = self._full_key(key)
        resp = self._client.get_object(Bucket=self._bucket, Key=fk)
        return resp["Body"].read()

    def exists(self, key: str) -> bool:
        fk = self._full_key(key)
        try:
            self._client.head_object(Bucket=self._bucket, Key=fk)
            return True
        except ClientError as e:
            code = e.response.get("Error", {}).get("Code", "")
            if code in ("404", "NoSuchKey", "NotFound"):
                return False
            logger.exception("head_object failed for %s", fk)
            raise

    def uri_for_key(self, key: str) -> str:
        fk = self._full_key(key)
        return f"s3://{self._bucket}/{fk}"

    def delete_object(self, key: str) -> None:
        fk = self._full_key(key)
        self._client.delete_object(Bucket=self._bucket, Key=fk)

    def delete_keys(self, keys: list[str]) -> None:
        """Batch delete logical keys (best-effort; ignores missing keys)."""
        if not keys:
            return
        # S3 DeleteObjects allows up to 1000 keys per call
        batch_size = 900
        for i in range(0, len(keys), batch_size):
            chunk = keys[i : i + batch_size]
            objs = [{"Key": self._full_key(k)} for k in chunk]
            self._client.delete_objects(
                Bucket=self._bucket,
                Delete={"Objects": objs, "Quiet": True},
            )

    def list_logical_keys_under_prefix(self, prefix: str) -> list[str]:
        """Return logical keys (without ``S3_KEY_PREFIX``) for objects under logical ``prefix``."""
        prefix = prefix.lstrip("/")
        full_prefix = self._full_key(prefix)
        out: list[str] = []
        token = None
        strip = f"{self._prefix}/" if self._prefix else ""
        while True:
            kw: dict = {"Bucket": self._bucket, "Prefix": full_prefix}
            if token:
                kw["ContinuationToken"] = token
            resp = self._client.list_objects_v2(**kw)
            for obj in resp.get("Contents") or []:
                fk = obj["Key"]
                if strip and fk.startswith(strip):
                    out.append(fk[len(strip) :])
                elif not strip:
                    out.append(fk)
            if not resp.get("IsTruncated"):
                break
            token = resp.get("NextContinuationToken")
        return out


def get_storage(settings: Settings) -> S3ObjectStorage:
    return S3ObjectStorage(settings)
