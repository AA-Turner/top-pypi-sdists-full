"""Small progress snapshots shared by Docker and Kubernetes reviews."""

import json
import logging
import os
from dataclasses import asdict
from pathlib import Path

from cosmosforge.core.images.policy.dependencies import reported_dependency_error
from cosmosforge.core.images.policy.gpu import rejected


def write_progress(root: Path, completed: dict[str, str], current: list[str],
                   attempt: int | None = None) -> None:
    path = root / "review-progress.json"
    temporary = path.with_suffix(".tmp")
    try:
        root.mkdir(parents=True, exist_ok=True)
        temporary.write_text(json.dumps(
            {"completed": completed, "current": current, "attempt": attempt}))
        temporary.replace(path)
    except OSError:
        logging.getLogger(__name__).warning("Could not write review progress to %s", path)


def retry_limit():
    retries = int(os.environ.get("COSMOSFORGE_REVIEW_RETRIES", "2"))
    if not 0 <= retries <= 5:
        raise ValueError("COSMOSFORGE_REVIEW_RETRIES must be between 0 and 5")
    return retries


def can_retry(result, number, retries):
    return (result.status == "error" and number <= retries and not rejected(result.details)
            and not reported_dependency_error(result.details)
            and not any("Oracle missing Python dependency:" in detail for detail in result.details))


def save_attempt(path, result, runs):
    path.write_text(json.dumps({"check": asdict(result), "runs": [asdict(run) for run in runs]}, indent=2))
