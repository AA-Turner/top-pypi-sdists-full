from __future__ import annotations

import json
from pathlib import Path
from typing import Any


def known_metadata(*, inputs: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    return {
        "schema_version": 2,
        "artifact": {
            "kind": "source",
            "source_digest": "a" * 64,
            "source_format": "authored",
            "source_file": "program.py",
            "entrypoint": "program",
        },
        "module": {"class_name": "Program"},
        "interface": {
            "status": "known",
            "provenance": "inspected",
            "signature_name": "Answer",
            "inputs": inputs
            if inputs is not None
            else [
                {
                    "name": "question",
                    "description": "Question to answer",
                    "prefix": "Question:",
                    "annotation": "str",
                    "schema": {"type": "string"},
                }
            ],
            "outputs": [{"name": "answer", "annotation": "str", "schema": {"type": "string"}}],
            "definitions": {},
        },
        "provenance": {"kind": "kernel_inspection", "version": 1},
    }


def forward_derived_metadata() -> dict[str, Any]:
    """The shared fixture for a composed module whose interface the worker read from forward()."""
    corpus = json.loads(
        (
            Path(__file__).resolve().parents[2] / "docs" / "schemas" / "deployment-artifact-metadata.fixtures.json"
        ).read_text()
    )
    return next(
        fixture["value"]
        for fixture in corpus["valid"]
        if fixture["name"] == "a composed module's forward() names its inputs and leaves its outputs open"
    )


def available_signature(
    deployment_id: str = "d_0123456789abcdef0123456789abcdef",
    *,
    metadata: dict[str, Any] | None = None,
    litellm_model: str | None = "custom/model",
) -> dict[str, Any]:
    return {
        "status": "available",
        "deployment_id": deployment_id,
        "litellm_model": litellm_model,
        "metadata": metadata if metadata is not None else known_metadata(),
    }
