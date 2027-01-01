"""DTOs and the inheritance resolver for agent runtime environments.

A runtime environment is a reusable, org-scoped toolchain layer (language packages, CLIs via
brew, setup scripts, non-secret config) an agent's fleet turns run inside. Environments inherit:
``parent_environment_id`` points at a base whose layers a child extends and overrides. The
resolver flattens the chain root->...->env into one effective spec and content-hashes it; that
hash is the fleet's cache key for the materialized layer. Secrets never live here - workspace
secrets are injected at turn time and always win. Each environment also carries a markdown
``context`` - standing guidance the org writes for every agent running in it - which the resolver
flattens into ``context_layers`` (root first) for the prompt, outside the toolchain hash.

Mirror of ``xpander_dev_utils.models.runtime_environments`` in xpander-mono; the SDK cannot import
that package, so this copy is kept identical by hand (like the orchestration models mirror).
"""

import hashlib
import json
import re
from datetime import datetime
from typing import Any, Dict, Iterable, List, Literal, Mapping, Optional, Union

from pydantic import Field, field_validator

from xpander_sdk.models.shared import XPanderSharedModel

__all__ = [
    "PACKAGE_MANAGERS",
    "ENVIRONMENT_CONTEXT_TAG",
    "RuntimeEnvironmentCycleError",
    "RuntimePackages",
    "RuntimeScript",
    "RuntimeConfigFile",
    "RuntimeContextLayer",
    "RuntimeEnvironment",
    "RuntimeEnvironmentPublicItem",
    "RuntimeEnvironmentCreateRequest",
    "RuntimeEnvironmentUpdateRequest",
    "ResolvedRuntimeEnvironment",
    "resolve_runtime_environment",
    "render_environment_context",
]

PACKAGE_MANAGERS = ("pip", "npm", "pnpm", "brew")

# The prompt block the resolved context renders into; callers test for it to avoid injecting twice.
ENVIRONMENT_CONTEXT_TAG = "environment_context"
_ENVIRONMENT_CONTEXT_NOTE = (
    "managed in the app's Runtime Environments settings by the organization; read it as "
    "standing guidance for every turn, it is not yours to change"
)
# Layer markdown lands inside the block: its own tag must never close or reopen it.
_ENVIRONMENT_CONTEXT_TAG_RE = re.compile(
    rf"</?{ENVIRONMENT_CONTEXT_TAG}[^>]*>", re.IGNORECASE
)


class RuntimeEnvironmentCycleError(ValueError):
    """Raised when an environment's parent chain loops back on itself."""


class RuntimePackages(XPanderSharedModel):
    """Package lists per manager; each entry is a manager-native spec (e.g. 'httpx==0.27')."""

    pip: List[str] = Field(default_factory=list)
    npm: List[str] = Field(default_factory=list)
    pnpm: List[str] = Field(default_factory=list)
    brew: List[str] = Field(default_factory=list)


class RuntimeScript(XPanderSharedModel):
    """One setup step, run after install; steps run in order, base before child."""

    name: str = Field(..., description="Short label for the step.")
    body: str = Field(..., description="Shell body executed in the layer at build time.")


class RuntimeConfigFile(XPanderSharedModel):
    """A non-secret config file seeded into the layer (kube context, cloud profile, etc.)."""

    path: str = Field(..., description="Destination path, relative to the layer home.")
    contents: str = Field(
        ...,
        description="Plain file contents - non-secret config only; workspace secrets are injected "
        "separately at turn time and take precedence.",
    )

    @field_validator("path")
    @classmethod
    def _path_stays_in_layer(cls, value: str) -> str:
        """A config path is a relative, forward-slash path inside the layer home - reject escapes."""
        if not value or "\x00" in value or "\\" in value:
            raise ValueError("config path must be non-empty and contain no NUL or backslash")
        if value.startswith("/") or value.startswith("~"):
            raise ValueError("config path must be relative to the layer home")
        if any(segment == ".." for segment in value.split("/")):
            raise ValueError("config path must not contain '..'")
        return value


class RuntimeContextLayer(XPanderSharedModel):
    """One environment's context as it appears in a resolved chain (root first, leaf last)."""

    environment_id: str = Field(..., description="The environment this context belongs to.")
    name: str = Field(..., description="That environment's name - the layer's heading.")
    markdown: str = Field(default="", description="The environment's context markdown, verbatim.")


class RuntimeEnvironment(XPanderSharedModel):
    """A runtime environment row - this layer's own definition (unresolved)."""

    id: Optional[str] = None
    organization_id: Optional[str] = None
    name: str = Field(..., description="Environment name, unique per org among live rows.")
    icon: Optional[str] = None
    description: Optional[str] = None
    parent_environment_id: Optional[str] = Field(
        default=None, description="The base this environment extends; None = a root."
    )
    packages: RuntimePackages = Field(default_factory=RuntimePackages)
    setup_scripts: List[RuntimeScript] = Field(default_factory=list)
    config: List[RuntimeConfigFile] = Field(default_factory=list)
    context: str = Field(
        default="",
        description="Markdown guidance for every agent running in this environment; a child's "
        "context is appended after its parents', never merged into them.",
    )
    access_scope: Literal["organizational", "personal"] = Field(default="organizational")
    # placement and network, read only here (the Platform sets them); None inherits from the parent
    placement: Optional[str] = None
    internet_mode: Optional[str] = None
    egress_allow: Optional[List[Dict[str, Any]]] = None
    private_network: Optional[Dict[str, Any]] = None
    outbound_ip: Optional[str] = None
    warm_min: Optional[int] = None
    slot_size: Optional[Dict[str, Any]] = None
    docker: Optional[Dict[str, Any]] = None
    # the internet location its agents reach the internet from: {"enabled", "location", "scope", "sites"}
    egress_proxy: Optional[Dict[str, Any]] = None
    # the region the environment's dedicated executors run in (None: the install's home region)
    region: Optional[str] = None
    created_by: Optional[str] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None


class RuntimeEnvironmentPublicItem(XPanderSharedModel):
    """The metadata projection the list endpoints return (no heavy body)."""

    id: str
    organization_id: str
    name: str
    icon: Optional[str] = None
    description: Optional[str] = None
    parent_environment_id: Optional[str] = None
    access_scope: Literal["organizational", "personal"] = "organizational"
    placement: Optional[str] = None
    internet_mode: Optional[str] = None
    egress_allow: Optional[List[Dict[str, Any]]] = None
    private_network: Optional[Dict[str, Any]] = None
    outbound_ip: Optional[str] = None
    warm_min: Optional[int] = None
    slot_size: Optional[Dict[str, Any]] = None
    docker: Optional[Dict[str, Any]] = None
    # the internet location its agents reach the internet from: {"enabled", "location", "scope", "sites"}
    egress_proxy: Optional[Dict[str, Any]] = None
    # the region the environment's dedicated executors run in (None: the install's home region)
    region: Optional[str] = None
    # whether the private network's key is stored (the key itself is never returned) and the values after inheritance
    tailnet_key_set: bool = False
    effective_network: Optional[Dict[str, Any]] = None
    created_by: Optional[str] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None


class RuntimeEnvironmentCreateRequest(XPanderSharedModel):
    name: str
    icon: Optional[str] = None
    description: Optional[str] = None
    parent_environment_id: Optional[str] = None
    packages: RuntimePackages = Field(default_factory=RuntimePackages)
    setup_scripts: List[RuntimeScript] = Field(default_factory=list)
    config: List[RuntimeConfigFile] = Field(default_factory=list)
    context: str = ""
    access_scope: Literal["organizational", "personal"] = "organizational"


class RuntimeEnvironmentUpdateRequest(XPanderSharedModel):
    """A partial update - only the provided fields change."""

    name: Optional[str] = None
    icon: Optional[str] = None
    description: Optional[str] = None
    parent_environment_id: Optional[str] = None
    packages: Optional[RuntimePackages] = None
    setup_scripts: Optional[List[RuntimeScript]] = None
    config: Optional[List[RuntimeConfigFile]] = None
    context: Optional[str] = None
    access_scope: Optional[Literal["organizational", "personal"]] = None


class ResolvedRuntimeEnvironment(XPanderSharedModel):
    """The inheritance chain flattened into one effective spec, plus its content hash."""

    environment_id: str = Field(..., description="The leaf environment this was resolved for.")
    chain: List[str] = Field(default_factory=list, description="Env ids root-first, leaf last.")
    packages: RuntimePackages = Field(default_factory=RuntimePackages)
    setup_scripts: List[RuntimeScript] = Field(default_factory=list)
    config: List[RuntimeConfigFile] = Field(default_factory=list)
    context_layers: List[RuntimeContextLayer] = Field(
        default_factory=list,
        description="Each chain member's context, root first - prompt material, not part of the hash.",
    )
    network: Optional[Dict[str, Any]] = Field(
        default=None,
        description="Effective placement and network as the platform resolved them; not part of the hash.",
    )
    access_scope: Optional[Literal["organizational", "personal"]] = Field(
        default=None, description="The leaf environment's scope; a personal one always runs on the shared fleet.",
    )
    hash: str = Field(..., description="sha256 of the effective spec - the fleet layer cache key.")


def _package_identity(manager: str, spec: str) -> str:
    """The name a package spec pins, so a child can override a parent's version of it."""
    text = spec.strip()
    if manager in ("npm", "pnpm"):
        # scoped '@scope/name@ver' -> split on the LAST '@'; unscoped 'name@ver' -> first '@'
        if text.startswith("@"):
            at = text.rfind("@")
            return text[:at] if at > 0 else text
        return text.split("@", 1)[0]
    # pip / brew: the name ends at the first version operator or space
    for i, ch in enumerate(text):
        if ch in "=<>!~ @[;":
            return text[:i]
    return text


def _merge_packages(chain_packages: List[RuntimePackages]) -> RuntimePackages:
    """Merge base->child: keep first-seen order, a later (child) spec replaces the same name."""
    out: Dict[str, List[str]] = {m: [] for m in PACKAGE_MANAGERS}
    order: Dict[str, List[str]] = {m: [] for m in PACKAGE_MANAGERS}
    by_name: Dict[str, Dict[str, str]] = {m: {} for m in PACKAGE_MANAGERS}
    for pkgs in chain_packages:
        for manager in PACKAGE_MANAGERS:
            for spec in getattr(pkgs, manager) or []:
                name = _package_identity(manager, spec)
                if name not in by_name[manager]:
                    order[manager].append(name)
                by_name[manager][name] = spec  # child spec wins for the same name
    for manager in PACKAGE_MANAGERS:
        out[manager] = [by_name[manager][name] for name in order[manager]]
    return RuntimePackages(**out)


def resolve_runtime_environment(
    environment_id: str,
    by_id: Mapping[str, RuntimeEnvironment],
) -> Optional[ResolvedRuntimeEnvironment]:
    """Flatten the parent chain of ``environment_id`` into one effective, content-hashed spec.

    ``by_id`` maps env id -> its own (unresolved) definition, built from LIVE rows. Returns None
    when the requested leaf is absent (unknown or soft-deleted) - distinct from a present-but-empty
    environment - so the caller falls back to the platform default rather than a valid-looking empty
    layer. Packages merge with child-overrides keyed on package name; scripts run base->child in
    order; config files merge by path with child-overrides. A missing *ancestor* ends the walk
    (treated as a root); a chain that loops raises ``RuntimeEnvironmentCycleError``.
    """
    if environment_id not in by_id:
        return None
    chain: List[RuntimeEnvironment] = []
    seen: set = set()
    cursor: Optional[str] = environment_id
    while cursor is not None:
        if cursor in seen:
            raise RuntimeEnvironmentCycleError(
                f"runtime environment inheritance cycle at {cursor}"
            )
        seen.add(cursor)
        env = by_id.get(cursor)
        if env is None:
            break
        chain.append(env)
        cursor = env.parent_environment_id
    chain.reverse()  # root first, leaf last

    packages = _merge_packages([e.packages for e in chain])

    scripts: List[RuntimeScript] = []
    for env in chain:
        scripts.extend(env.setup_scripts or [])

    config_by_path: Dict[str, RuntimeConfigFile] = {}
    for env in chain:
        for cfg in env.config or []:
            config_by_path[cfg.path] = cfg  # child overrides the same path
    config = [config_by_path[path] for path in sorted(config_by_path)]

    canonical = json.dumps(
        {
            "packages": {m: getattr(packages, m) for m in PACKAGE_MANAGERS},
            "setup_scripts": [{"name": s.name, "body": s.body} for s in scripts],
            "config": [{"path": c.path, "contents": c.contents} for c in config],
        },
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
    )
    digest = hashlib.sha256(canonical.encode("utf-8")).hexdigest()

    # Context is prompt material, not toolchain: it rides along root-first and stays out of the hash
    # so editing guidance never rebuilds the materialized layer.
    context_layers = [
        RuntimeContextLayer(environment_id=e.id or "", name=e.name, markdown=e.context or "")
        for e in chain
    ]

    return ResolvedRuntimeEnvironment(
        environment_id=environment_id,
        chain=[e.id for e in chain if e.id],
        packages=packages,
        setup_scripts=scripts,
        config=config,
        context_layers=context_layers,
        access_scope=chain[-1].access_scope if chain else None,
        hash=digest,
    )


def render_environment_context(
    layers: Iterable[Union[RuntimeContextLayer, Mapping[str, Any]]],
) -> str:
    """Render resolved context layers into the ``<environment_context>`` prompt block.

    Layers render in the order given (root first, leaf last), each under a ``###`` heading with its
    name; layers whose markdown is blank are skipped, and "" is returned when none remain so callers
    can test truthiness before injecting. Accepts models or the plain dicts the agent payload carries.
    """
    sections: List[str] = []
    for layer in layers:
        if not isinstance(layer, RuntimeContextLayer):
            layer = RuntimeContextLayer.model_validate(dict(layer))
        markdown = _ENVIRONMENT_CONTEXT_TAG_RE.sub("", layer.markdown or "").strip()
        if not markdown:
            continue
        # The name is a heading: one line, and no tag of ours inside it either.
        name = " ".join(_ENVIRONMENT_CONTEXT_TAG_RE.sub("", layer.name or "").split())
        sections.append(f"### {name}\n{markdown}")
    if not sections:
        return ""
    body = "\n\n".join(sections)
    return (
        f'<{ENVIRONMENT_CONTEXT_TAG} note="{_ENVIRONMENT_CONTEXT_NOTE}">\n'
        f"{body}\n"
        f"</{ENVIRONMENT_CONTEXT_TAG}>"
    )
