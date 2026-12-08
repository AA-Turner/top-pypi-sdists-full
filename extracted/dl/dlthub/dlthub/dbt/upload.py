"""Sends dbt's `manifest.json` and `run_results.json` to the dltHub platform as dbt wrote them."""

import gzip
from pathlib import Path
from typing import Optional
from uuid import UUID

from dlt.common import logger
from dlt.pipeline import platform

from dlthub.dbt.artifacts import MANIFEST_FILE, RUN_RESULTS_FILE

MAX_ARTIFACT_BODY_SIZE = 25_000_000
"""Largest gzipped file the platform stores."""
PAYLOAD_TYPES = {MANIFEST_FILE: "dbt_manifest", RUN_RESULTS_FILE: "dbt_run_results"}
"""Beacon payload type of each file"""
STATUS_STORED = "ok"


def _canonical_uuid(value: Optional[str]) -> Optional[str]:
    """`value` in the lowercase hyphenated form, None when it is not a UUID."""
    try:
        return str(UUID(value))
    except (AttributeError, TypeError, ValueError):
        return None


def send_artifact(dsn: str, path: Path, invocation_id: Optional[str]) -> bool:
    """Sends a dbt artifact, gzipped, to the beacon at `dsn` under the id of the invocation that
    wrote it. Returns True when the platform stored it: a failed request is logged, not raised."""
    payload_type = PAYLOAD_TYPES[path.name]
    key = _canonical_uuid(invocation_id)
    if key is None:
        logger.warning(
            f"dbt's `{path.name}` is not sent to dltHub: its invocation id `{invocation_id}` is"
            " not a UUID"
        )
        return False
    content = path.read_bytes()
    body = gzip.compress(content)
    if len(body) > MAX_ARTIFACT_BODY_SIZE:
        logger.warning(
            f"dbt's `{path.name}` is not sent to dltHub: it takes {len(body)} bytes gzipped"
            f" ({len(content)} bytes on disk) and the limit is {MAX_ARTIFACT_BODY_SIZE} bytes"
        )
        return False

    # no-op when the tracker runs already: sets the http client the trace is sent with
    platform.init_platform_tracker()
    try:
        response = platform.requests.put(
            f"{dsn}/{payload_type}/{key}", data=body, headers={"Content-Type": "application/gzip"}
        )
        answer = response.json().get("status")
    except Exception as exc:
        # the message of a request error holds the url, which holds the run token
        status_code = getattr(getattr(exc, "response", None), "status_code", None)
        reason = f"HTTP {status_code}" if status_code else type(exc).__name__
        logger.warning(f"dltHub did not store dbt's `{path.name}` ({len(body)} bytes): {reason}")
        return False
    if answer != STATUS_STORED:
        logger.warning(f"dltHub did not store dbt's `{path.name}`: it answered `{answer}`")
        return False
    logger.info(
        f"Sent dbt's `{path.name}` of invocation {key} to dltHub: {len(body)} bytes gzipped,"
        f" {len(content)} bytes on disk"
    )
    return True
