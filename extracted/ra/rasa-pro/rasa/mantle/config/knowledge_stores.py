"""Connect ``knowledge_stores`` entries from the live integrations file.

The section is read at agent load, not from the packaged snapshot. An external
collection is not built by ``rasa train``, so a URL or key change is a restart.
``${VAR}`` placeholders expand inside each entry only. One entry that fails to
expand, import, or connect is skipped. Startup continues.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import structlog
from ruamel import yaml

from rasa.api.knowledge.v1.constants import DEFAULT_SEARCH_TIMEOUT_SECONDS
from rasa.mantle.config.integrations import KnowledgeStoreConfig
from rasa.mantle.config.integrations_file import integrations_yaml_path
from rasa.mantle.config.sections import read_integrations_section_node
from rasa.mantle.snapshot_lib import snapshot_root_on_sys_path
from rasa.shared.exceptions import RasaException, YamlException
from rasa.shared.project_structure import MANTLE_INTEGRATIONS_FILE

structlogger = structlog.get_logger()

_KNOWLEDGE_STORES_KEY = "knowledge_stores"
_SECTION_READ_ERRORS = (RasaException, YamlException, OSError)

# Stamped on local-index hits. Not a valid ``knowledge_stores`` id: a store
# with this id would be indistinguishable from the packaged index.
REFERENCES_STORE_ID = "references"


@dataclass(frozen=True)
class ConnectedKnowledgeStore:
    """A knowledge store that connected during agent load.

    Attributes:
        id: ``knowledge_stores[].id``. Stamped on each hit from this store.
        store: Connected store. ``search`` accepts a ``SearchRequest``.
    """

    id: str
    store: Any


def load_connected_knowledge_stores(
    project_root: str | Path | None,
    model_groups: Sequence[dict[str, Any]],
) -> tuple[ConnectedKnowledgeStore, ...]:
    """Connect every readable ``knowledge_stores`` entry, skipping failures.

    Args:
        project_root: Directory whose integrations file declares the stores.
            ``None`` uses the working directory. ``--integrations`` is honored.
        model_groups: Live ``model_groups`` used to build each entry's
            embeddings client. The packaged snapshot is not consulted.

    Returns:
        Connected stores in file order. Entries that fail are omitted.
    """
    root = Path(project_root) if project_root is not None else Path.cwd()
    try:
        section = read_integrations_section_node(
            root, _KNOWLEDGE_STORES_KEY, allow_list=True
        )
    except _SECTION_READ_ERRORS as error:
        # The message can quote the YAML line, which may hold a secret.
        # No entry was read, so there is no store id or type to name.
        _log_section_skipped(error)
        return ()
    if not isinstance(section, yaml.SequenceNode):
        if section is not None:
            # A mapping here is one store written where a list belongs.
            _log_skipped(
                store_id=_scalar_field(section, "id"),
                store_type=_scalar_field(section, "type"),
                entry_index=None,
                error=TypeError("knowledge_stores"),
            )
        return ()

    filename = integrations_yaml_path(root)
    connected: list[ConnectedKnowledgeStore] = []
    with snapshot_root_on_sys_path(root):
        for index, entry_node in enumerate(section.value):
            store = _connect_entry(entry_node, filename, root, model_groups, index)
            if store is not None:
                connected.append(store)
    if connected:
        structlogger.info(
            "mantle.knowledge_stores.load.connected",
            store_count=len(connected),
            store_ids=[store.id for store in connected],
        )
    return tuple(connected)


def _connect_entry(
    entry_node: yaml.Node,
    filename: Path,
    root: Path,
    model_groups: Sequence[dict[str, Any]],
    entry_index: int,
) -> ConnectedKnowledgeStore | None:
    """Connect one entry. Returns ``None`` when it cannot be used."""
    from rasa.api.knowledge._factory import create_knowledge_store
    from rasa.api.knowledge.v1.types import KnowledgeStoreSettings
    from rasa.shared.utils.yaml import construct_yaml_node

    store_id = _scalar_field(entry_node, "id")
    store_type = _scalar_field(entry_node, "type")
    try:
        raw = construct_yaml_node(entry_node, filename=filename)
        if isinstance(raw, dict) and isinstance(raw.get("id"), str):
            store_id = raw["id"]
        config = KnowledgeStoreConfig.model_validate(raw)
        store_id = config.id
        missing = _missing_required_settings(config)
        if missing:
            _log_skipped(
                store_id=store_id,
                store_type=store_type,
                entry_index=entry_index,
                missing_settings=missing,
            )
            return None
        embeddings = _embeddings_client(config.embeddings, model_groups)
        store = create_knowledge_store(
            config.type,
            embeddings,
            KnowledgeStoreSettings(params=_connection_params(config, root)),
        )
    except Exception as error:
        # Customer connect code and client libraries raise arbitrary errors.
        # The text is not logged: it can contain a URL, a key, or the query.
        _log_skipped(
            store_id=store_id,
            store_type=store_type,
            entry_index=entry_index,
            error=error,
        )
        return None
    return ConnectedKnowledgeStore(id=config.id, store=store)


def _connection_params(config: KnowledgeStoreConfig, root: Path) -> dict[str, Any]:
    """Return the entry's connection settings, with Mantle's defaults applied.

    A relative FAISS ``index_path`` is anchored at the project root, because
    ``rasa run`` can start from any directory. A Milvus entry gets the search
    timeout unless it sets one: the Milvus class is shared with CALM, which has
    never bounded its client, so the default belongs to this loader.
    """
    params = dict(config.params)
    index_path = params.get("index_path")
    if config.type == "faiss" and isinstance(index_path, str) and index_path:
        params["index_path"] = str(root / index_path)
    if config.type == "milvus" and params.get("timeout") is None:
        params["timeout"] = DEFAULT_SEARCH_TIMEOUT_SECONDS
    return params


def _missing_required_settings(config: KnowledgeStoreConfig) -> list[str]:
    """Return required builtin settings the entry leaves unset or empty.

    A builtin without them connects anyway (CALM relies on that), but could
    never return a hit, so ``search_knowledge`` would be offered for nothing.
    A custom class decides in its own ``connect``.
    """
    from rasa.api.knowledge._factory import builtin_required_connect_param_keys

    required = builtin_required_connect_param_keys().get(config.type, frozenset())
    return sorted(key for key in required if config.params.get(key) in (None, ""))


def _embeddings_client(group_id: str, model_groups: Sequence[dict[str, Any]]) -> Any:
    """Build the embeddings client named by one store entry."""
    from rasa.core.policies.enterprise_search_policy_config import (
        DEFAULT_EMBEDDINGS_CONFIG,
    )
    from rasa.mantle.config.model_group_lookup import resolve_named_model_group
    from rasa.mantle.config.speech_model_group import (
        reject_speech_model_group_as_llm,
    )
    from rasa.shared.providers.model_group_validation import (
        validate_model_group_credentials,
    )
    from rasa.shared.utils.llm import embedder_factory

    group = resolve_named_model_group(
        group_id, list(model_groups), part="knowledge_stores"
    )
    reject_speech_model_group_as_llm(
        group_id,
        group,
        where=(
            f"The knowledge store embeddings model group '{group_id}' in "
            f"'{MANTLE_INTEGRATIONS_FILE}'"
        ),
    )
    validate_model_group_credentials([group])
    return embedder_factory(group, DEFAULT_EMBEDDINGS_CONFIG)


def _scalar_field(entry_node: yaml.Node, field_name: str) -> str | None:
    """Return one scalar field from an entry node, without expanding it."""
    if not isinstance(entry_node, yaml.MappingNode):
        return None
    for key_node, value_node in entry_node.value:
        if not isinstance(key_node, yaml.ScalarNode) or key_node.value != field_name:
            continue
        if isinstance(value_node, yaml.ScalarNode) and value_node.value:
            return value_node.value
    return None


def _log_section_skipped(error: BaseException) -> None:
    """Log a ``knowledge_stores`` section that could not be read at all."""
    structlogger.warning(
        "mantle.knowledge_stores.load.section_skipped",
        error_type=type(error).__name__,
    )


def _log_skipped(
    *,
    store_id: str | None,
    store_type: str | None,
    entry_index: int | None,
    error: BaseException | None = None,
    missing_settings: list[str] | None = None,
) -> None:
    structlogger.warning(
        "mantle.knowledge_store.load.skipped",
        store_id=store_id,
        store_type=store_type,
        entry_index=entry_index,
        error_type=type(error).__name__ if error is not None else None,
        missing_settings=missing_settings,
    )
