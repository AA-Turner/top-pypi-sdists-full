# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"A minimal S3 client for the kernel object store."

from __future__ import annotations

import datetime as _dt
import hashlib
import hmac
import importlib.util
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from pathlib import Path


def _errors_by_path():
    "Load the store errors module without importing the package."
    alias = "_tkv_store_errors"
    if alias not in sys.modules:
        path = Path(__file__).resolve().parents[1] / "errors.py"
        spec = importlib.util.spec_from_file_location(alias, path)
        mod = importlib.util.module_from_spec(spec)
        sys.modules[alias] = mod
        spec.loader.exec_module(mod)
    return sys.modules[alias]


if __package__:
    from tkv.errors import TkvStoreError
else:  # loaded by path: scripts/kernel_store.py, scripts/publish_ladder_report.py
    TkvStoreError = _errors_by_path().TkvStoreError

EMPTY_SHA256 = hashlib.sha256(b"").hexdigest()
_S3_NS = "{http://s3.amazonaws.com/doc/2006-03-01/}"


class StoreError(TkvStoreError):
    """A request the store answered with an error, or could not be reached."""

    def __init__(self, message: str, status: int | None = None):
        super().__init__(message)
        self.status = status


@dataclass(frozen=True)
class Credentials:
    access_key: str
    secret_key: str


def region_of(base_url: str) -> str:
    "Return the SigV4 region implied by an endpoint, or ``us-east-1``."
    host = urllib.parse.urlsplit(base_url).hostname or ""
    # A virtual-hosted URL puts the bucket in front: ``<bucket>.s3.<region>...``.
    m = re.match(
        r"(?:[a-z0-9.-]+\.)?s3[.-]([a-z0-9-]+)\.(?:io\.cloud\.ovh\.net|amazonaws\.com)$", host
    )
    return m.group(1) if m else "us-east-1"


def _quote(s: str, safe: str = "-_.~") -> str:
    return urllib.parse.quote(s, safe=safe)


def _hmac(key: bytes, msg: str) -> bytes:
    return hmac.new(key, msg.encode(), hashlib.sha256).digest()


def sign_v4(
    method: str,
    url: str,
    headers: dict[str, str],
    payload_sha256: str,
    creds: Credentials,
    region: str,
    now: _dt.datetime | None = None,
    service: str = "s3",
) -> dict[str, str]:
    """``headers`` plus the SigV4 ``Authorization``, ``x-amz-date`` and
    ``x-amz-content-sha256`` for one request. The URL's path must already be
    URI-encoded, as it will be sent."""
    now = now or _dt.datetime.now(_dt.timezone.utc)
    amz_date = now.strftime("%Y%m%dT%H%M%SZ")
    day = amz_date[:8]
    parts = urllib.parse.urlsplit(url)
    host = parts.netloc
    out = dict(headers)
    out["x-amz-date"] = amz_date
    out["x-amz-content-sha256"] = payload_sha256
    canon_headers = {k.lower().strip(): " ".join(str(v).split()) for k, v in out.items()}
    canon_headers["host"] = host
    signed = ";".join(sorted(canon_headers))
    query = urllib.parse.parse_qsl(parts.query, keep_blank_values=True)
    canon_query = "&".join(f"{_quote(k)}={_quote(v)}" for k, v in sorted(query))
    canonical = "\n".join(
        [
            method,
            parts.path or "/",
            canon_query,
            "".join(f"{k}:{canon_headers[k]}\n" for k in sorted(canon_headers)),
            signed,
            payload_sha256,
        ]
    )
    scope = f"{day}/{region}/{service}/aws4_request"
    to_sign = "\n".join(
        ["AWS4-HMAC-SHA256", amz_date, scope, hashlib.sha256(canonical.encode()).hexdigest()]
    )
    k = _hmac(("AWS4" + creds.secret_key).encode(), day)
    for part in (region, service, "aws4_request"):
        k = _hmac(k, part)
    signature = hmac.new(k, to_sign.encode(), hashlib.sha256).hexdigest()
    out["Authorization"] = (
        f"AWS4-HMAC-SHA256 Credential={creds.access_key}/{scope}, "
        f"SignedHeaders={signed}, Signature={signature}"
    )
    return out


@dataclass(frozen=True)
class ObjectInfo:
    key: str
    size: int
    last_modified: _dt.datetime | None
    metadata: dict[str, str]


class S3Client:
    """Path-style S3 at ``base_url`` (endpoint + bucket)."""

    def __init__(
        self,
        base_url: str,
        creds: Credentials | None = None,
        region: str | None = None,
        timeout: float = 30.0,
        retries: int = 2,
    ):
        self.base_url = base_url.rstrip("/")
        self.creds = creds
        self.region = region or region_of(base_url)
        self.timeout = timeout
        self.retries = retries

    def url_of(self, key: str, query: dict[str, str] | None = None) -> str:
        # A bucket-level request (LIST) addresses the bucket itself, with no
        # trailing slash, as the AWS SDKs send it.
        url = f"{self.base_url}/{_quote(key, safe='/-_.~')}" if key else self.base_url
        if query:
            url += "?" + "&".join(f"{_quote(k)}={_quote(v)}" for k, v in sorted(query.items()))
        return url

    def _request(
        self,
        method: str,
        key: str,
        *,
        query: dict[str, str] | None = None,
        body: bytes | None = None,
        headers: dict[str, str] | None = None,
        stream: bool = False,
    ):
        url = self.url_of(key, query)
        hdrs = dict(headers or {})
        if self.creds is not None:
            payload = hashlib.sha256(body).hexdigest() if body is not None else EMPTY_SHA256
            hdrs = sign_v4(method, url, hdrs, payload, self.creds, self.region)
        attempt = 0
        while True:
            req = urllib.request.Request(url, data=body, method=method, headers=hdrs)
            try:
                resp = urllib.request.urlopen(req, timeout=self.timeout)  # noqa: S310 -- https/http store
                if stream:
                    return resp
                with resp:
                    return resp.status, dict(resp.headers.items()), resp.read()
            except urllib.error.HTTPError as exc:
                status = exc.code
                detail = exc.read()[:300].decode("utf-8", "replace") if exc.fp else ""
                if status >= 500 and attempt < self.retries:
                    attempt += 1
                    time.sleep(0.5 * attempt)
                    continue
                raise StoreError(
                    f"{method} {url}: HTTP {status} {detail}".strip(), status
                ) from None
            except (urllib.error.URLError, OSError, TimeoutError) as exc:
                if attempt < self.retries:
                    attempt += 1
                    time.sleep(0.5 * attempt)
                    continue
                raise StoreError(f"{method} {url}: {exc}") from None

    def get(self, key: str) -> bytes:
        return self._request("GET", key)[2]

    def open(self, key: str):
        """A streaming response for ``key``; the caller closes it."""
        return self._request("GET", key, stream=True)

    def head(self, key: str) -> ObjectInfo | None:
        """``None`` when ``key`` does not exist."""
        try:
            _, hdrs, _ = self._request("HEAD", key)
        except StoreError as exc:
            if exc.status == 404:
                return None
            raise
        low = {k.lower(): v for k, v in hdrs.items()}
        meta = {k[len("x-amz-meta-") :]: v for k, v in low.items() if k.startswith("x-amz-meta-")}
        return ObjectInfo(key, int(low.get("content-length", 0)), None, meta)

    def put(
        self,
        key: str,
        body: bytes,
        *,
        metadata: dict[str, str] | None = None,
        content_type: str = "application/octet-stream",
        if_none_match: bool = True,
        acl: str | None = None,
        cache_control: str | None = None,
    ) -> bool:
        "Upload an object, returning false if a conditional write finds it already exists."
        hdrs = {"Content-Type": content_type, "Content-Length": str(len(body))}
        if acl:
            hdrs["x-amz-acl"] = acl
        if cache_control:
            hdrs["Cache-Control"] = cache_control
        for k, v in (metadata or {}).items():
            hdrs[f"x-amz-meta-{k}"] = v
        if if_none_match:
            hdrs["If-None-Match"] = "*"
        try:
            self._request("PUT", key, body=body, headers=hdrs)
        except StoreError as exc:
            if exc.status in (409, 412):
                return False
            raise
        return True

    def delete(self, key: str) -> None:
        self._request("DELETE", key)

    def list(self, prefix: str):
        """Every object under ``prefix`` (ListObjectsV2, all pages)."""
        token = None
        while True:
            query = {"list-type": "2", "prefix": prefix}
            if token:
                query["continuation-token"] = token
            _, _, body = self._request("GET", "", query=query)
            root = ET.fromstring(body)
            ns = _S3_NS if root.tag.startswith(_S3_NS) else ""
            for item in root.iter(f"{ns}Contents"):
                lm = item.findtext(f"{ns}LastModified")
                when = None
                if lm:
                    when = _dt.datetime.fromisoformat(lm.replace("Z", "+00:00"))
                yield ObjectInfo(
                    item.findtext(f"{ns}Key") or "",
                    int(item.findtext(f"{ns}Size") or 0),
                    when,
                    {},
                )
            if (root.findtext(f"{ns}IsTruncated") or "").lower() != "true":
                return
            token = root.findtext(f"{ns}NextContinuationToken")
            if not token:
                return
