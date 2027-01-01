"""Resolve a Mantle agent build into the static data an agent load needs."""

from __future__ import annotations

import functools
from pathlib import Path
from typing import Any, Callable, Mapping, Optional, Union, cast

import structlog
from pydantic import BaseModel, ConfigDict, Field

from rasa.core.information_retrieval import InformationRetrieval
from rasa.engine.storage.local_model_storage import (
    LocalModelStorage,
    windows_safe_temporary_directory,
)
from rasa.exceptions import ValidationError
from rasa.mantle.agent_archive.embedding_drift import warn_if_embedding_config_drifted
from rasa.mantle.config.agent_privacy import extract_privacy_mapping
from rasa.mantle.config.agent_spec import (
    AgentSpec,
    ModelGroupOverride,
    agent_spec_from_config,
)
from rasa.mantle.config.integrations import LEFTOVER_LLM_SECTION_MESSAGE
from rasa.mantle.config.integrations_file import read_integrations_mapping
from rasa.mantle.config.knowledge_stores import ConnectedKnowledgeStore
from rasa.mantle.config.mcp import MCPServersSettings, load_integration_mcp_servers
from rasa.mantle.config.model_group_lookup import resolve_named_model_group
from rasa.mantle.config.session_spec import SessionSpec, session_spec_from_config
from rasa.mantle.content.responses import RESPONSES_FILENAME, ResponseRegistry
from rasa.mantle.hooks.registry import HookRegistry
from rasa.mantle.llm.custom_tool_schemas import (
    CustomToolSchemaBuilder,
    custom_tool_schema_builder,
    llm_offerable_tool_funcs,
)
from rasa.mantle.memory.schema import ProjectMemorySchema
from rasa.mantle.memory.validation import (
    validate_categorical_enum_values,
    validate_memory_field_types,
)
from rasa.mantle.prompts.token_budget import MAX_PROMPT_TOKENS_CONFIG_KEY
from rasa.mantle.skills.catalog import SkillCatalog
from rasa.mantle.tools.mcp_import_spec import MCPToolImport, parse_mcp_imports
from rasa.mantle.tools.parameter_schema_check import tool_parameter_schema_findings
from rasa.shared.engine_version import MANTLE_ENGINE_VERSION
from rasa.shared.exceptions import InvalidConfigException
from rasa.shared.project_structure import (
    MANTLE_AGENT_FILE,
    MANTLE_INTEGRATIONS_FILE,
    MANTLE_SNAPSHOT_DIR,
)
from rasa.shared.providers.model_group_validation import (
    validate_model_group_credentials,
)
from rasa.shared.utils.yaml import read_yaml_file

logger = structlog.get_logger()

# Caller label for the shared model-group lookup, not a required group id.
_ORCHESTRATOR_COMPONENT_NAME = "orchestrator"

V2_RESPONSES_ARTIFACT_PATH = f"{MANTLE_SNAPSHOT_DIR}/{RESPONSES_FILENAME}"
V2_PROJECT_MEMORY_ARTIFACT_PATH = f"{MANTLE_SNAPSHOT_DIR}/memory.yml"
V2_AGENT_ARTIFACT_PATH = f"{MANTLE_SNAPSHOT_DIR}/{MANTLE_AGENT_FILE}"


class AgentBootstrap(BaseModel):
    """Immutable bootstrap bundle for one loaded agent.

    Built once at agent load from the packaged snapshot; shared across all
    turns served by the same processor instance.
    """

    model_config = ConfigDict(frozen=True, arbitrary_types_allowed=True)

    llm: dict[str, Any]
    """Resolved orchestrator client config from the packaged group id and live
    ``model_groups``.
    """

    rephrase_llm: dict[str, Any] | None = None
    """Resolved rephrase group. ``None`` means rephrase uses ``llm``."""

    tool_funcs: dict[str, dict[str, Callable[..., Any]]] = Field(default_factory=dict)
    """Skill-scoped local tool registry: ``{skill_id: {tool_name: func}}``.

    Populated at model-load time by importing each ``skills/<id>/tools.py``
    from bundled default skills and the packaged archive snapshot (snapshot
    overrides defaults on duplicate tool names).  Two skills may define tools
    with the same name without conflict because lookup is always scoped to the
    active skill ID.  Empty for skills that do not declare any builder-defined
    LLM tools. MCP tool allowlists are stored separately in ``mcp_tool_allowlist``.
    """

    mcp_tool_allowlist: dict[str, tuple[MCPToolImport, ...]] = Field(
        default_factory=dict
    )
    """Skill-scoped MCP allowlist: ``{skill_id: (concrete import or pattern, ...)}``.

    Parsed from ``import_tools`` at agent load. Schemas and connections are
    not stored here; they live on the processor-owned MCP runtime.
    """

    mcp_servers: Optional[MCPServersSettings] = None
    """Validated ``mcp_servers`` block from ``integrations.yml``, if any."""

    skill_catalog: SkillCatalog = Field(default_factory=SkillCatalog)
    """Skill catalog loaded from ``<snapshot>/skills/`` merged with built-in
    default skills.  Empty catalog when no skills are packaged.
    """

    response_registry: ResponseRegistry = Field(default_factory=ResponseRegistry)
    """Response registry loaded from ``<snapshot>/responses.yml``.
    Empty registry when the snapshot does not include a top-level responses file.
    """

    project_memory: ProjectMemorySchema = Field(default_factory=ProjectMemorySchema)
    """Project-wide memory schema from ``<snapshot>/memory.yml``.

    Shared across all skills; defines cross-skill namespaced slots prefixed
    with ``project.``.  Empty schema when the snapshot has no such file.
    """

    agent: AgentSpec
    """Agent identity and orchestrator settings parsed from the packaged
    ``agent.yml``. Required: the orchestrator group id lives here."""

    session: SessionSpec = Field(default_factory=SessionSpec)
    """Conversation-session settings (expiration, start-after-expiry) parsed from
    the ``session_config`` block of the packaged ``agent.yml``.  Defaults when
    the snapshot carries no session block.  Read by
    ``MantleMessageProcessor.session_config`` (ENG-2875)."""

    references_index: InformationRetrieval | None = None
    """Local FAISS index over the packaged ``references/`` files, or ``None`` when
    the project ships no reference files. Built at train time
    (``references_index.build_references_index``) and loaded here at agent load;
    the ``search_knowledge`` tool queries it as a knowledge source."""

    knowledge_stores: tuple[ConnectedKnowledgeStore, ...] = ()
    """Knowledge stores connected from the live ``integrations.yml``.

    One entry that fails to import or connect is omitted. Empty when the
    project declares none. ``search_knowledge`` queries these with the local
    index."""

    skills_index: InformationRetrieval | None = None
    """Local FAISS index over startable skills, or ``None`` when
    retrieval cannot filter. Built at train time
    (``skills_index.build_skills_index``) and loaded here at agent load."""

    hooks: HookRegistry = Field(default_factory=HookRegistry.empty)
    """Project-wide hook registry loaded from ``hooks.py`` and ``hooks/**/*.py``.

    Populated at model-load time. Empty when the project defines no hooks.
    """

    privacy: dict[str, Any] | None = None
    """Optional ``privacy`` block from packaged ``agent.yml`` (Mantle PII pipeline)."""

    @functools.cached_property
    def custom_tool_schema(self) -> CustomToolSchemaBuilder:
        """Build the LLM schema of a local tool once for this model.

        Called as ``custom_tool_schema(tool_name, func)``. The cache belongs to
        this model, so a reload drops it together with the old tool functions.
        It is not a field: it does not take part in equality or dumps.
        """
        return custom_tool_schema_builder()


def _require_loadable_memory_declarations(
    skill_catalog: SkillCatalog, project_memory: ProjectMemorySchema
) -> None:
    """Refuse an agent whose memory declarations the engine rejects on every write.

    Models trained before memory types were enforced can declare an unknown type
    or a ``categorical`` without ``enum_values``. Loading one would only surface
    as failed writes in conversations, so fail here with the way to fix it.

    Raises:
        ValidationError: When any such declaration is found.
    """
    findings = [
        *validate_memory_field_types(skill_catalog, project_memory),
        *validate_categorical_enum_values(skill_catalog, project_memory),
    ]
    if not findings:
        return
    for finding in findings:
        logger.error(finding.code, event_info=finding.message)
    problems = "\n".join(f"  - [{item.code}] {item.message}" for item in findings)
    raise ValidationError(
        code="mantle.agent_archive.bootstrap.memory_declaration_invalid",
        event_info=(
            f"This agent has {len(findings)} memory declaration(s) the engine "
            f"rejects:\n{problems}\n"
            "Fix them in the project's memory.yml files and rebuild the agent "
            "with `rasa train`."
        ),
        finding_count=len(findings),
    )


def _warn_about_unschemable_tool_parameters(
    skill_catalog: SkillCatalog,
    tool_funcs: dict[str, dict[str, Callable[..., Any]]],
    response_registry: ResponseRegistry,
) -> None:
    """Log each tool parameter the LLM schema cannot describe, and keep loading.

    An agent trained before the check existed described such a parameter as a
    string, and its tool receives the text the LLM sends, as it did then. The
    check still fails ``rasa train``, which is where the annotation is fixed.

    Only tools the LLM can be offered are checked; the others never get a schema.
    """
    findings = tool_parameter_schema_findings(
        llm_offerable_tool_funcs(skill_catalog, tool_funcs, response_registry)
    )
    for finding in findings:
        logger.warning(
            finding.code,
            event_info=(
                f"{finding.message} This agent was trained before this check "
                "existed, so the parameter gets the raw text the LLM sends, not a "
                "typed value. Fix the annotation and run `rasa train` to get the "
                "typed value."
            ),
        )


def _load_failure_cause(error: BaseException) -> str:
    """Return a one-line cause that does not quote file contents.

    Parser errors include the offending line and, for a duplicate key, both
    values. A line from ``integrations.yml`` can hold a secret, so the logged
    cause keeps the problem statement and drops quoted values and snippets.
    """
    problem = _yaml_problem(error)
    message = problem or _first_line(str(error)) or type(error).__name__
    marker = " with value "
    if "found duplicate key " in message and marker in message:
        return message.split(marker, 1)[0].strip()
    return message


def _yaml_problem(error: BaseException) -> str:
    problem = getattr(error, "problem", None)
    if isinstance(problem, str) and problem.strip():
        return _first_line(problem)
    underlying = getattr(error, "underlying_yaml_exception", None)
    if isinstance(underlying, BaseException):
        return _yaml_problem(underlying)
    return ""


def _first_line(message: str) -> str:
    return next((line.strip() for line in message.splitlines() if line.strip()), "")


def resolve_static_data_from_archive(
    agent_archive_path: Union[str, Path],
    engine_version: str,
    project_root: Union[str, Path, None] = None,
) -> AgentBootstrap:
    """Resolve static inputs from the packaged snapshot and project.

    Only valid for Mantle models. Raises ``ValueError`` when called for any other
    engine version (a programming error — the snapshot only exists for v2), and
    ``ValidationError`` when a v2 snapshot is missing required artifacts.
    ``InvalidConfigException`` from the live integrations file is raised unchanged
    so ``rasa run`` and ``rasa inspect`` show the config message.

    The archive is extracted once to a temporary directory; all artifact reads
    and the skill catalog load are performed against that directory before
    it is cleaned up.
    """
    if engine_version != MANTLE_ENGINE_VERSION:
        raise ValueError(
            "resolve_static_data_from_archive is only valid for Mantle models, "
            f"but was called with engine_version={engine_version!r}."
        )

    archive_path = Path(agent_archive_path)

    try:
        with windows_safe_temporary_directory() as tmp_dir:
            tmp_path = Path(tmp_dir)
            # Intentional private-API use: no public extraction helper exists.
            LocalModelStorage._extract_archive_to_directory(archive_path, tmp_path)
            return _resolve_from_extracted(tmp_path, project_root)
    except (ValidationError, InvalidConfigException):
        raise
    except Exception as error:
        raise ValidationError(
            code="mantle.agent_archive.bootstrap.config_load_failed",
            event_info=(
                "Failed to load Mantle agent metadata from agent build "
                f"'{archive_path}'."
            ),
            error_type=type(error).__name__,
            error=_load_failure_cause(error),
        ) from error


def _resolve_from_extracted(
    tmp_path: Path,
    project_root: Union[str, Path, None],
) -> AgentBootstrap:
    """Build :class:`AgentBootstrap` from an already-extracted archive directory.

    Separated from :func:`resolve_static_data_from_archive` so that tests can
    call it directly with a pre-populated temp directory.
    """
    # Packaged snapshot root — reused across the artifact reads below.
    snapshot_root = tmp_path / MANTLE_SNAPSHOT_DIR

    # The group id is packaged; model definitions stay on the live integrations file.
    config_data = _read_agent_yaml_from_archive(tmp_path)
    # A snapshot trained before completed_enabled existed omits the key.
    # That omission keeps the old behavior. A new train writes the key.
    agent = agent_spec_from_config(config_data, completed_enabled_when_omitted=False)
    privacy = extract_privacy_mapping(config_data)
    session = session_spec_from_config(config_data)
    llm_config = resolve_integration_llm_config(agent, project_root)
    rephrase_llm = resolve_integration_override_llm_config(
        agent, project_root, key="rephrase", override=agent.rephrase
    )

    # --- skill catalog ---
    from rasa.mantle.skills.catalog import (
        load_builtin_skill_catalog,
        load_skill_catalog,
        project_supplies_builtin_skills,
    )

    snapshot_skills_root = snapshot_root / "skills"
    # Snapshots trained before the built-in copies existed are missing at
    # least one skills/<id>/ directory. Those still merge the packaged skills.
    # A snapshot that has every copy loads built-ins only from skills/<id>/.
    #
    # defaults_skills_root is only the packaged tool fallback. Old archives
    # never copied built-in tools.py files into the snapshot, so those tools
    # still load from rasa/mantle/builtin_skills. When the snapshot supplies
    # every built-in, each skill's tools already live at skills/<id>/ and
    # snapshot_skills_root finds them. Pointing the fallback at that folder
    # would load the same tools a second time.
    if project_supplies_builtin_skills(snapshot_root):
        skill_catalog = load_skill_catalog(snapshot_root)
        defaults_skills_root = None
    else:
        skill_catalog = load_skill_catalog(
            snapshot_root,
            defaults=load_builtin_skill_catalog(),
        )
        defaults_skills_root = Path(__file__).parent.parent / "builtin_skills"

    # --- project memory schema ---
    project_memory = ProjectMemorySchema.from_yaml(
        tmp_path / V2_PROJECT_MEMORY_ARTIFACT_PATH
    )
    # Authoring checks run at *training* time (see
    # rasa.mantle.validation.validate_project, called from package_agent_archive).
    # Declarations are re-checked here because an agent trained earlier skipped
    # them. This runs before tool modules are imported and MCP servers are built,
    # so an agent that cannot load never runs its own code.
    _require_loadable_memory_declarations(skill_catalog, project_memory)

    # --- tool funcs (skill-scoped) ---
    from rasa.mantle.tools.loader import load_tools_for_skill_catalog

    tool_funcs: dict[str, dict[str, Callable[..., Any]]] = {}
    if skill_catalog.skills:
        # Not gated on ``snapshot_skills_root.is_dir()``: a project may ship only
        # a shared root ``tools/`` and no ``skills/`` dir. The loader tolerates a
        # missing skills dir (skill-local discovery returns empty) and still
        # discovers the shared tools that each skill declares.
        tool_funcs = load_tools_for_skill_catalog(
            skill_catalog,
            snapshot_skills_root,
            defaults_skills_root=defaults_skills_root,
        )

    mcp_tool_allowlist = parse_mcp_imports(skill_catalog, tool_funcs)
    mcp_servers = (
        load_integration_mcp_servers(project_root)
        if project_root is not None
        else load_integration_mcp_servers(Path.cwd())
    )

    # --- response registry (default skills → project skills → top-level) ---
    # Priority (highest wins): top-level snapshot/responses.yml overrides project
    # skill responses, which override default skill responses.
    response_registry = load_response_registry(
        snapshot_skills_root=snapshot_skills_root,
        top_level_path=tmp_path / V2_RESPONSES_ARTIFACT_PATH,
    )
    # After the registry: button-source tools are found through responses.
    _warn_about_unschemable_tool_parameters(
        skill_catalog, tool_funcs, response_registry
    )

    # Classify write-once condition fields so unset ones are evaluated plainly
    # instead of failing closed. Without this, every condition field stays locked.
    skill_catalog = skill_catalog.with_project_memory(project_memory)

    # --- local references FAISS index (file-based knowledge tier) ---
    # Deferred import avoids a bootstrap <-> references_index module cycle
    # (references_index imports resolve_integration_model_groups from here).
    from rasa.mantle.agent_archive.references_index import (
        V2_REFERENCES_INDEX_DIR,
        load_references_index,
    )

    # Resolve the embeddings model groups from the packaged snapshot's
    # integrations.yml (not project_root/cwd): the index was built at train time
    # against that copy, so query-time embeddings must resolve from the same
    # source or the query vectors will not match the indexed vectors.
    snapshot_model_groups = resolve_integration_model_groups(snapshot_root)
    live_model_groups = resolve_integration_model_groups(
        project_root, use_configured_file=True
    )
    has_references_index = (
        snapshot_root / V2_REFERENCES_INDEX_DIR / "documents_faiss"
    ).is_dir()
    warn_if_embedding_config_drifted(
        agent,
        snapshot_model_groups,
        live_model_groups,
        has_references_index=has_references_index,
    )
    references_index = load_references_index(
        snapshot_root,
        agent,
        snapshot_model_groups,
    )

    from rasa.mantle.config.knowledge_stores import load_connected_knowledge_stores

    # Live file, not the snapshot: a store URL or key changes without retraining.
    knowledge_stores = load_connected_knowledge_stores(
        project_root,
        resolve_integration_model_groups(project_root, use_configured_file=True),
    )

    # Deferred import avoids a bootstrap <-> skills_index module cycle
    # (skills_index imports resolve_integration_model_groups from here).
    from rasa.mantle.agent_archive.skills_index import load_skills_index

    skills_index = load_skills_index(
        snapshot_root,
        agent,
        snapshot_model_groups,
        skill_catalog,
    )

    from rasa.mantle.hooks.loader import load_hooks_for_agent

    hooks = load_hooks_for_agent(snapshot_root, agent.hooks, evict_lib=False)

    return AgentBootstrap(
        llm=dict(llm_config),
        rephrase_llm=rephrase_llm,
        tool_funcs=tool_funcs,
        mcp_tool_allowlist=mcp_tool_allowlist,
        mcp_servers=mcp_servers,
        skill_catalog=skill_catalog,
        response_registry=response_registry,
        project_memory=project_memory,
        agent=agent,
        session=session,
        references_index=references_index,
        knowledge_stores=knowledge_stores,
        skills_index=skills_index,
        hooks=hooks,
        privacy=privacy,
    )


def load_default_system_responses() -> ResponseRegistry:
    """Load the packaged engine messages.

    The file is ``rasa/mantle/builtin_skills/responses.yml``. It is the
    lowest-priority layer, so a same-named response in the project
    ``responses.yml`` overrides it.
    This module lives in the ``agent_archive`` subpackage, so the bundled
    file sits one level up under ``rasa/mantle/builtin_skills``.
    """
    path = Path(__file__).parent.parent / "builtin_skills" / RESPONSES_FILENAME
    return ResponseRegistry.from_yaml(path)


def load_bundled_response_registry() -> ResponseRegistry:
    """Load packaged system and default-skill responses (no project files).

    Used as the base layer before merging project ``skills/*/responses.yml``
    and top-level ``responses.yml`` at agent load or during validation.
    """
    registry = load_default_system_responses()
    default_skills_dir = Path(__file__).parent.parent / "builtin_skills"
    return _merge_skill_directory_responses(default_skills_dir, registry)


def load_response_registry(
    snapshot_skills_root: Path,
    top_level_path: Path,
) -> ResponseRegistry:
    """Build a merged :class:`ResponseRegistry` from all response sources.

    The single source of truth for response merging — used at agent load after
    project validation passes. Validation parses project ``responses.yml`` via
    :func:`~rasa.mantle.content.validation.load_project_responses_for_validation`.

    Loading order (later sources override earlier ones):

    0. Packaged engine messages and packaged skill responses.
    1. Per-skill ``responses.yml`` files directly under *snapshot_skills_root*.
    2. *top_level_path* (project-wide overrides, including engine messages).

    Args:
        snapshot_skills_root: The ``skills/`` directory to scan for per-skill
            ``responses.yml`` files (extracted snapshot or project source tree).
        top_level_path: The top-level ``responses.yml`` file, which may not
            exist.
    """
    registry = load_bundled_response_registry()
    registry = _merge_skill_directory_responses(snapshot_skills_root, registry)
    return _merge_response_file(registry, top_level_path)


def _merge_response_file(registry: ResponseRegistry, path: Path) -> ResponseRegistry:
    """Return *registry* with *path* merged on top when that file exists."""
    if not path.is_file():
        return registry
    return ResponseRegistry.from_yaml(path).merge(registry)


def _merge_skill_directory_responses(
    skills_dir: Path,
    registry: ResponseRegistry,
    *,
    skip_dir_names: frozenset[str] = frozenset(),
) -> ResponseRegistry:
    """Merge ``responses.yml`` from each skill directory under *skills_dir*."""
    if not skills_dir.is_dir():
        return registry
    for skill_dir in sorted(skills_dir.iterdir()):
        if (
            not skill_dir.is_dir()
            or skill_dir.name.startswith("_")
            or skill_dir.name in skip_dir_names
        ):
            continue
        registry = _merge_response_file(registry, skill_dir / RESPONSES_FILENAME)
    return registry


def _resolve_integration_section(
    project_root: Union[str, Path, None],
    key: str,
    expected_type: type,
    default: Any,
    *,
    use_configured_file: bool = False,
) -> Any:
    """Return one section of an ``integrations.yml``.

    Returns the ``key`` section of the first ``integrations.yml`` that parses to a
    mapping and whose section matches *expected_type*; otherwise *default*. Shared
    by the live model-group readers so they use the same file lookup.

    When *project_root* is given, that root is the *only* source — there is no
    fall-through to the current working directory. This matters at agent load,
    where callers pass the packaged snapshot root explicitly: a missing or
    non-matching section (including YAML ``null``) must resolve to *default*, not
    silently pick up a different ``integrations.yml`` from the serving host's cwd
    (which would drive query embeddings that mismatch the train-time index). The
    cwd is used only when no root is given at all.
    """
    raw = read_integrations_mapping(
        project_root, use_configured_file=use_configured_file
    )
    if raw is None:
        return default
    section = raw.get(key, default)
    if isinstance(section, expected_type):
        return section
    return default


def resolve_integration_llm_config(
    agent: AgentSpec,
    project_root: Union[str, Path, None],
) -> Mapping[str, Any]:
    """Resolve the orchestrator LLM from the packaged spec and live model groups.

    The group id and optional prompt budget come from ``agent.orchestrator``.
    Definitions are read from the live ``integrations.yml`` selected by
    ``--integrations`` when that flag was set, otherwise from
    ``<project_root>/integrations.yml``. The agent snapshot is not consulted.
    A lookup failure propagates unchanged. ``max_prompt_tokens`` stays on the
    returned mapping.

    Raises:
        InvalidConfigException: When the live file still contains ``llm:``,
            when the named group cannot be resolved, when that group is a
            speech model group, or when credentials on the resolved group are
            invalid.
    """
    raw = read_integrations_mapping(project_root, use_configured_file=True)
    if raw is not None and "llm" in raw:
        raise InvalidConfigException(LEFTOVER_LLM_SECTION_MESSAGE)
    orchestrator = agent.orchestrator
    model_groups = resolve_integration_model_groups(
        project_root, use_configured_file=True
    )
    subject = (
        f"The orchestrator model group '{orchestrator.model_group}' in "
        f"'{MANTLE_INTEGRATIONS_FILE}'"
    )
    result = _resolve_llm_group(
        orchestrator.model_group,
        model_groups,
        part=_ORCHESTRATOR_COMPONENT_NAME,
        subject=subject,
    )
    if orchestrator.max_prompt_tokens is not None:
        result[MAX_PROMPT_TOKENS_CONFIG_KEY] = orchestrator.max_prompt_tokens
    return result


def resolve_integration_override_llm_config(
    agent: AgentSpec,
    project_root: Union[str, Path, None],
    *,
    key: str,
    override: ModelGroupOverride,
) -> dict[str, Any] | None:
    """Resolve one optional model-group override against the live integrations file.

    An empty id returns ``None`` so the caller keeps the orchestrator config.
    When the orchestrator sets a prompt budget, that budget replaces any
    budget on the group, the same as the main model.

    Raises:
        InvalidConfigException: When the named group cannot be resolved, when
            that group is a speech model group, or when its credentials are
            invalid.
    """
    group_id = override.model_group
    if not group_id:
        return None
    model_groups = resolve_integration_model_groups(
        project_root, use_configured_file=True
    )
    subject = (
        f"The '{key}.model_group' model group '{group_id}' in "
        f"'{MANTLE_INTEGRATIONS_FILE}'"
    )
    result = _resolve_llm_group(
        group_id,
        model_groups,
        part=f"{key}.model_group",
        subject=subject,
    )
    if agent.orchestrator.max_prompt_tokens is not None:
        result[MAX_PROMPT_TOKENS_CONFIG_KEY] = agent.orchestrator.max_prompt_tokens
    return result


def _resolve_llm_group(
    group_id: str,
    model_groups: list[dict[str, Any]],
    *,
    part: str,
    subject: str,
) -> dict[str, Any]:
    """Resolve ``group_id``, reject a speech group, and check credentials."""
    from rasa.mantle.config.speech_model_group import (
        reject_speech_model_group_as_llm,
    )

    resolved = resolve_named_model_group(group_id, model_groups, part=part)
    reject_speech_model_group_as_llm(group_id, resolved, where=subject)
    result = dict(resolved)
    try:
        validate_model_group_credentials([result])
    except ValidationError as error:
        raise InvalidConfigException(
            f"{subject} has invalid credentials: {error.info or error}"
        ) from error
    return result


def resolve_integration_model_groups(
    project_root: Union[str, Path, None],
    *,
    use_configured_file: bool = False,
) -> list[dict[str, Any]]:
    """Load ``model_groups`` from an ``integrations.yml``.

    Returns the raw list of model-group declarations (``{id, models: [...],
    router?}``) so it can be handed to
    :func:`rasa.shared.utils.llm.resolve_model_client_config` as its
    ``model_groups`` argument. The default reads ``<project_root>/integrations.yml``
    and does not follow ``--integrations``, which snapshot loads rely on.
    Live orchestrator resolution passes ``use_configured_file=True``.

    Returns ``[]`` when no ``model_groups`` section is present.
    """
    return cast(
        "list[dict[str, Any]]",
        _resolve_integration_section(
            project_root,
            "model_groups",
            list,
            [],
            use_configured_file=use_configured_file,
        ),
    )


def _read_agent_yaml_from_archive(extracted_dir: Path) -> Mapping[str, Any] | None:
    """Read packaged agent identity from ``mantle_snapshot/agent.yml``.

    Archives that only contain the pre-M0.1 ``config.yml`` artifact are rejected.
    """
    if (extracted_dir / V2_AGENT_ARTIFACT_PATH).is_file():
        return _read_yaml_from_dir(extracted_dir, V2_AGENT_ARTIFACT_PATH)

    return None


def _read_yaml_from_dir(
    extracted_dir: Path,
    relative_path: str,
) -> Mapping[str, Any] | None:
    """Read a YAML file from an already-extracted archive directory."""
    payload_path = extracted_dir / relative_path
    if not payload_path.is_file():
        return None

    parsed_yaml = read_yaml_file(payload_path, expand_env_vars=False)
    if parsed_yaml is None:
        return None

    if not isinstance(parsed_yaml, Mapping):
        raise ValidationError(
            code="config.project_structure.invalid_generated_metadata",
            event_info=(
                "Mantle agent metadata must be a mapping when loaded "
                "from the agent build."
            ),
        )

    return cast(Mapping[str, Any], parsed_yaml)
