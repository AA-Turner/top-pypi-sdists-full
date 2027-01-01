"""Detect when live embedding model identity drifts from the packaged snapshot.

Query embeddings always resolve from the packaged ``integrations.yml``. This
module compares that snapshot against the live file and logs a warning when the
embedding identity used for knowledge answering or skill retrieval has changed,
so a silent no-op after train is visible.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

import structlog

from rasa.core.policies.enterprise_search_policy_config import DEFAULT_EMBEDDINGS_CONFIG
from rasa.mantle.config.agent_spec import AgentSpec
from rasa.shared.constants import (
    DEPLOYMENT_CONFIG_KEY,
    DEPLOYMENT_NAME_CONFIG_KEY,
    MODEL_CONFIG_KEY,
    MODELS_CONFIG_KEY,
    PROVIDER_CONFIG_KEY,
)
from rasa.shared.project_structure import MANTLE_INTEGRATIONS_FILE

logger = structlog.get_logger()

# Credential-free fields that identify an embedding model for vector
# compatibility. api_key / api_base / timeout changes do not count as drift.
DIMENSIONS_CONFIG_KEY = "dimensions"
EMBEDDING_IDENTITY_KEYS = (
    PROVIDER_CONFIG_KEY,
    MODEL_CONFIG_KEY,
    DEPLOYMENT_CONFIG_KEY,
    DEPLOYMENT_NAME_CONFIG_KEY,
    DIMENSIONS_CONFIG_KEY,
)


def warn_if_embedding_config_drifted(
    agent: AgentSpec,
    packaged_model_groups: list[dict[str, Any]],
    live_model_groups: list[dict[str, Any]],
    *,
    has_references_index: bool,
) -> None:
    """Warn when a used live embedding model differs from the packaged one.

    Query embeddings still come from the packaged ``integrations.yml``. A change
    in the live file does not take effect until retrain. Edits to ``api_key``,
    ``api_base``, or similar connection settings are ignored so secret rotation
    does not warn.

    ``knowledge_answering`` is checked only when a references index was packaged.
    ``skill_retrieval`` is checked only when retrieval is active.
    """
    checks: list[tuple[str, str]] = []
    if has_references_index:
        checks.append(
            ("knowledge_answering", agent.knowledge_answering.embeddings.strip())
        )
    if agent.skill_retrieval.active:
        checks.append(("skill_retrieval", agent.skill_retrieval.embeddings.strip()))

    for purpose, group_id in checks:
        packaged = embedding_identity(group_id, packaged_model_groups)
        live = embedding_identity(group_id, live_model_groups)
        if packaged == live:
            continue
        logger.warning(
            "mantle.agent_archive.embeddings_config_drift",
            event_info=(
                f"The live '{MANTLE_INTEGRATIONS_FILE}' embedding model for "
                f"{purpose} differs from the model packaged at train time. "
                "Query embeddings still use the packaged model. Retrain to "
                "apply the live change."
            ),
            purpose=purpose,
            group_id=group_id or None,
            packaged=packaged,
            live=live,
        )


def embedding_identity(
    group_id: str, model_groups: list[dict[str, Any]]
) -> dict[str, Any]:
    """Return a credential-free identity for one embeddings group.

    An empty ``group_id`` is the built-in default embedder. A named group that
    is missing from ``model_groups`` is reported as unresolved so a removed
    live group compares as drift against the packaged definition.
    """
    if not group_id:
        return {"models": [model_identity(DEFAULT_EMBEDDINGS_CONFIG)]}

    for group in model_groups:
        if not isinstance(group, Mapping):
            continue
        if group.get("id") != group_id:
            continue
        models = group.get(MODELS_CONFIG_KEY)
        if isinstance(models, list) and models:
            return {
                "models": [
                    model_identity(model)
                    for model in models
                    if isinstance(model, Mapping)
                ]
            }
        return {"models": [model_identity(group)]}
    return {"unresolved": True, "group_id": group_id}


def model_identity(config: Mapping[str, Any]) -> dict[str, Any]:
    """Return the credential-free identity fields from one model config."""
    return {
        key: config[key]
        for key in EMBEDDING_IDENTITY_KEYS
        if key in config and config[key] is not None
    }
