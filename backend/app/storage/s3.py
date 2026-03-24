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


def get_storage(settings: Settings) -> S3ObjectStorage:
    return S3ObjectStorage(settings)
