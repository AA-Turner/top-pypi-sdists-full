"""Layer 2A ``UploadTarget`` and control-plane client for streaming dataset recordings.

Talks exclusively to ``/v1/dataset-recordings/*`` using stdlib ``urllib`` so it is
thread-safe on ``PacedUploader``'s control worker thread and requires zero optional
dependencies (no ``pyarrow``). Strictly independent of provider rollout archival or consent.
"""

from __future__ import annotations

import json
import ssl
import urllib.error
import urllib.parse
import urllib.request
from collections.abc import Mapping, Sequence
from typing import Any

from dreamscale_transport.archival_ring import parse_segment_name
from dreamscale_transport.paced_uploader import (
    COMPLETE_TIMEOUT_S,
    MAX_START_PARTS_BATCH,
    PERMANENT_REQUEST_HTTP_STATUSES,
    PERMANENT_START_HTTP_STATUSES,
    IntegrityMismatchError,
    PermanentRequestError,
    PermanentStartError,
    SessionAbortedError,
    TerminalUploadError,
)

from dreamscale import errors

API_PREFIX = "/v1/dataset-recordings"
_DEFAULT_TIMEOUT_S = 30.0


def _decode_error_payload(raw: bytes) -> tuple[str, dict[str, Any]]:
    try:
        info = json.loads(raw.decode("utf-8", errors="ignore") or "{}")
    except Exception:
        info = {}
    err_block = info.get("error") if isinstance(info, dict) else None
    if isinstance(err_block, dict):
        return str(err_block.get("code") or ""), err_block
    if isinstance(info, dict) and isinstance(info.get("error"), str):
        return str(info["error"]), {}
    return "", {}


def _request_json(
    base_url: str,
    api_key: str,
    method: str,
    path: str,
    *,
    body: Mapping[str, Any] | None = None,
    timeout_s: float = _DEFAULT_TIMEOUT_S,
    ssl_context: ssl.SSLContext | None = None,
) -> dict[str, Any]:
    headers: dict[str, str] = {}
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"
    data: bytes | None = None
    if body is not None:
        headers["Content-Type"] = "application/json"
        data = json.dumps(dict(body)).encode("utf-8")
    req = urllib.request.Request(
        base_url.rstrip("/") + path,
        data=data,
        headers=headers,
        method=method,
    )
    with urllib.request.urlopen(req, timeout=timeout_s, context=ssl_context) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _raise_sdk_error(exc: urllib.error.HTTPError, path: str) -> None:
    raw = b""
    try:
        raw = exc.read(65_536)
    except Exception:
        pass
    err_code, err_block = _decode_error_payload(raw)
    problem = str(err_block.get("problem") or f"HTTP {exc.code} on {path}")
    cause = str(err_block.get("cause") or err_code or f"HTTP {exc.code}")
    fix = str(err_block.get("fix") or "Check your API key, dataset name, and network connection.")
    next_step = err_block.get("next_step")
    raise errors.DreamscaleError(
        errors.ErrorInfo(
            code=err_code or f"http_{exc.code}",
            problem=problem,
            cause=cause,
            fix=fix,
            next_step=str(next_step) if next_step else None,
        )
    ) from exc


def create_recording_session(
    base_url: str,
    api_key: str,
    *,
    dataset: str,
    tags: Sequence[str] | None = None,
    deployment_id: str | None = None,
    timeout_s: float = _DEFAULT_TIMEOUT_S,
    ssl_context: ssl.SSLContext | None = None,
) -> dict[str, Any]:
    body: dict[str, Any] = {"dataset": dataset}
    if tags:
        body["tags"] = list(tags)
    if deployment_id:
        body["deployment_id"] = deployment_id
    path = f"{API_PREFIX}/sessions"
    try:
        return _request_json(
            base_url, api_key, "POST", path,
            body=body, timeout_s=timeout_s, ssl_context=ssl_context,
        )
    except urllib.error.HTTPError as exc:
        _raise_sdk_error(exc, path)
        raise AssertionError("unreachable") from exc


def finalize_recording_session(
    base_url: str,
    api_key: str,
    recording_session_id: str,
    *,
    timeout_s: float = _DEFAULT_TIMEOUT_S,
    ssl_context: ssl.SSLContext | None = None,
) -> dict[str, Any]:
    path = f"{API_PREFIX}/{urllib.parse.quote(recording_session_id, safe='')}/finalize"
    try:
        return _request_json(
            base_url, api_key, "POST", path,
            body={}, timeout_s=timeout_s, ssl_context=ssl_context,
        )
    except urllib.error.HTTPError as exc:
        _raise_sdk_error(exc, path)
        raise AssertionError("unreachable") from exc


def get_recording_status(
    base_url: str,
    api_key: str,
    *,
    recording_session_id: str | None = None,
    dataset: str | None = None,
    timeout_s: float = _DEFAULT_TIMEOUT_S,
    ssl_context: ssl.SSLContext | None = None,
) -> dict[str, Any]:
    params: dict[str, str] = {}
    if recording_session_id:
        params["recording_session_id"] = recording_session_id
    if dataset:
        params["dataset"] = dataset
    qs = urllib.parse.urlencode(params)
    path = f"{API_PREFIX}/status" + (f"?{qs}" if qs else "")
    try:
        return _request_json(
            base_url, api_key, "GET", path,
            body=None, timeout_s=timeout_s, ssl_context=ssl_context,
        )
    except urllib.error.HTTPError as exc:
        _raise_sdk_error(exc, path)
        raise AssertionError("unreachable") from exc


def _target_post(
    base_url: str,
    api_key: str,
    path: str,
    body: Mapping[str, Any],
    *,
    timeout_s: float = _DEFAULT_TIMEOUT_S,
    ssl_context: ssl.SSLContext | None = None,
) -> dict[str, Any]:
    try:
        return _request_json(
            base_url, api_key, "POST", path,
            body=body, timeout_s=timeout_s, ssl_context=ssl_context,
        )
    except urllib.error.HTTPError as exc:
        raw = b""
        try:
            raw = exc.read(65_536)
        except Exception:
            pass
        err_code, _ = _decode_error_payload(raw)

        if exc.code == 403 and err_code == "dataset_recordings_forbidden":
            raise SessionAbortedError(f"HTTP 403 {err_code} on {path}") from exc
        if exc.code == 404:
            if err_code in ("dataset_recording_upload_not_found", "NoSuchUpload") or (
                b"NoSuchUpload" in raw
            ):
                raise TerminalUploadError(f"HTTP 404 NoSuchUpload on {path}") from exc
            if err_code == "dataset_recording_not_found":
                raise SessionAbortedError(f"HTTP 404 {err_code} on {path}") from exc
            # Unmounted router (dataset_recordings_orgs="off") -> retryable pause, never quarantine.
            raise
        if exc.code == 422 and err_code == "dataset_recording_integrity_mismatch":
            raise IntegrityMismatchError(f"HTTP 422 integrity mismatch on {path}") from exc
        if exc.code == 409:
            if path.endswith("/complete") and err_code == "dataset_recording_integrity_mismatch":
                raise IntegrityMismatchError(f"HTTP 409 integrity mismatch on {path}") from exc
            raise SessionAbortedError(f"HTTP 409 {err_code or 'conflict'} on {path}") from exc
        if exc.code in PERMANENT_START_HTTP_STATUSES and path.endswith("/start"):
            raise PermanentStartError(exc.code, f"HTTP {exc.code} {err_code} on {path}") from exc
        if exc.code in PERMANENT_REQUEST_HTTP_STATUSES and path.endswith(("/refresh", "/complete")):
            raise PermanentRequestError(
                exc.code, err_code, f"HTTP {exc.code} {err_code} on {path}"
            ) from exc
        raise


class DatasetIngestTarget:
    """``UploadTarget`` implementation for ``/v1/dataset-recordings/*``."""

    def __init__(
        self,
        base_url: str,
        api_key: str,
        *,
        ssl_context: ssl.SSLContext | None = None,
    ) -> None:
        self._base_url = base_url.rstrip("/")
        self._api_key = api_key
        self._ssl_context = ssl_context

    def start(
        self,
        segment_name: str,
        num_parts: int,
        part_size_bytes: int,
        content_type: str,
        *,
        content_length: int | None = None,
    ) -> dict[str, Any]:
        parsed = parse_segment_name(segment_name)
        if parsed is None:
            raise PermanentStartError(422, f"invalid recording segment name: {segment_name!r}")
        recording_session_id = parsed[0]
        capped_parts = max(1, min(int(num_parts), MAX_START_PARTS_BATCH))
        body: dict[str, Any] = {
            "recording_session_id": recording_session_id,
            "segment_name": segment_name,
            "num_parts": capped_parts,
            "start_part": 1,
            "part_size_bytes": int(part_size_bytes),
            "content_type": content_type,
        }
        if content_length is not None and capped_parts == 1:
            body["content_length"] = int(content_length)
        return _target_post(
            self._base_url,
            self._api_key,
            f"{API_PREFIX}/start",
            body,
            ssl_context=self._ssl_context,
        )

    def refresh(
        self,
        key: str,
        upload_id: str,
        part_numbers: list[int],
        *,
        content_length: int | None = None,
    ) -> list[dict[str, Any]]:
        body: dict[str, Any] = {
            "key": key,
            "upload_id": upload_id,
            "part_numbers": [int(p) for p in part_numbers],
        }
        if content_length is not None and len(part_numbers) == 1:
            body["content_length"] = int(content_length)
        resp = _target_post(
            self._base_url,
            self._api_key,
            f"{API_PREFIX}/refresh",
            body,
            ssl_context=self._ssl_context,
        )
        return list(resp.get("part_urls") or [])

    def complete(
        self,
        key: str,
        upload_id: str,
        parts: list[dict[str, Any]],
        expected_bytes: int,
        expected_sha256: str,
        *,
        metadata: Mapping[str, Any] | None = None,
    ) -> dict[str, Any]:
        payload_parts: list[dict[str, Any]] = []
        for p in parts:
            pn = p["PartNumber"] if "PartNumber" in p else p["part_number"]
            etag = p["ETag"] if "ETag" in p else p["etag"]
            sha = p.get("ChecksumSHA256") or p.get("checksum_sha256")
            entry: dict[str, Any] = {"part_number": int(pn), "etag": str(etag)}
            if sha:
                entry["checksum_sha256"] = str(sha)
            payload_parts.append(entry)
        body: dict[str, Any] = {
            "key": key,
            "upload_id": upload_id,
            "parts": payload_parts,
            "expected_bytes": int(expected_bytes),
            "expected_sha256": str(expected_sha256),
        }
        if metadata is not None:
            body["metadata"] = dict(metadata)
        return _target_post(
            self._base_url,
            self._api_key,
            f"{API_PREFIX}/complete",
            body,
            timeout_s=COMPLETE_TIMEOUT_S,
            ssl_context=self._ssl_context,
        )

    def abort(self, key: str, upload_id: str) -> str:
        try:
            _target_post(
                self._base_url,
                self._api_key,
                f"{API_PREFIX}/abort",
                {"key": key, "upload_id": upload_id},
                ssl_context=self._ssl_context,
            )
            return "ok"
        except (SessionAbortedError, TerminalUploadError, PermanentRequestError):
            return "permanent"
        except urllib.error.HTTPError as exc:
            if exc.code in (400, 403, 404, 422):
                return "permanent"
            return "retry"
        except Exception:
            return "retry"
