"""Dataset sync utilities for pre-flight checks and payload building.

Functions:
- check_dataset_exists: Quick check if a dataset hash already exists on the backend
- build_dataset_payload: Build the dataset payload for eval/optimization exports
"""

from __future__ import annotations

import logging
from typing import Any

from . import _http, configuration, helpers, identity, models

logger = logging.getLogger(__name__)


def check_dataset_exists(dataset_hash: str, config: configuration.Config | None = None) -> bool:
    """Check if a dataset with this hash already exists on the backend.

    Makes a GET request to /api/v1/datasets/check/{dataset_hash}.
    Uses a short timeout (5s) since this is in the eval hot path.

    Args:
        dataset_hash: The SHA256[:16] hash of the dataset.
        config: The account to ask, which must be the account the run publishes
            to. None asks the process-global account.

    Returns:
        True if the dataset exists, False otherwise (including on errors).
    """
    if config is None:
        try:
            config = configuration.require_config()
        except RuntimeError:
            return False

    url = config.endpoints.url("GET", f"/api/v1/datasets/check/{dataset_hash}")

    try:
        with _http.new_client(timeout=5.0) as client:
            response = client.get(
                url,
                headers={"Authorization": f"Bearer {config.api_key}"},
            )
            if response.status_code == 200:
                data = response.json()
                return data.get("exists", False)
            return False
    except Exception:
        logger.debug(f"Dataset existence check failed for {dataset_hash}", exc_info=True)
        return False


def build_dataset_payload(
    devset: list[Any],
    dataset_hash: str,
    include_examples: bool,
    role: str | None = None,
) -> dict[str, Any]:
    """Build the dataset payload for API export.

    Args:
        devset: The examples, each split as its ``with_inputs`` states (`helpers.split_example`).
        dataset_hash: Pre-computed SHA256[:16] hash of the dataset.
        include_examples: Whether to include full example data.
        role: Optional role label for the dataset (e.g. "train", "val").

    Returns:
        Dict with dataset_hash, dataset_size, and optionally examples. ``input_fields``
        and ``output_fields`` name every field some example states as an input or a
        label; a field may be both, when rows state different splits.
    """
    payload: dict[str, Any] = {
        "dataset_hash": dataset_hash,
        "dataset_size": len(devset),
    }

    if role is not None:
        payload["role"] = role

    if not include_examples:
        return payload

    input_fields: set[str] = set()
    output_fields: set[str] = set()
    examples = []
    for ex in devset:
        inputs, expected_outputs = helpers.split_example(ex)
        input_fields.update(inputs)
        output_fields.update(expected_outputs)

        # Hashed from the example as given, deliberately: this hash keys dataset
        # dedup and the per-run split-membership join (train/val_example_hashes,
        # computed elsewhere from the same unscrubbed example), so it is the
        # example's identity and must not move with a storage concern.
        example_hash = identity.compute_example_hash(inputs) if inputs else ""

        examples.append(
            {
                # Both land in jsonb columns, so they go through the same
                # serializer the trace path uses — which also makes a
                # non-JSON-native field value (a Pydantic model, an image) exportable
                # instead of failing the encode at send time.
                "inputs": models._safe_serialize(inputs),
                "expected_outputs": models._safe_serialize(expected_outputs),
                "example_hash": example_hash,
            }
        )

    payload["input_fields"] = sorted(input_fields)
    payload["output_fields"] = sorted(output_fields)
    payload["examples"] = examples
    return payload
