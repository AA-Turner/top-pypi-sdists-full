"""Runtime-owned skill preparation and managed-sandbox access."""

import base64
import hashlib
import json
import posixpath
import re
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import PurePosixPath
from typing import Annotated, Literal, Protocol
from uuid import UUID

import yaml
from pydantic import ConfigDict, Field, ValidationError

from ...core import protocol as core_protocol
from ..model import RuntimeModel
from ..sandbox_loss import SANDBOX_LOST_MESSAGE, is_sandbox_lost_error
from ..tools.handler import BuiltinToolHandler
from ..tools.models import ToolExecutionResult, ToolExecutionSucceeded, build_tool_execution_failure

MAX_SKILL_MARKDOWN_BYTES = 512 * 1024
"""The largest ``SKILL.md`` accepted: the skill tool returns it whole, in one tool result."""
MAX_SKILL_DESCRIPTION_LENGTH = 1024
"""The Agent Skills limit on a skill's description, which the vibe CLI also applies."""
MAX_SKILL_ASSET_COUNT = 200
MAX_SKILL_ASSET_BYTES = 256 * 1024
MAX_TOTAL_SKILL_ASSET_BYTES = 1024 * 1024
_SKILL_ENTRY_FILE = "SKILL.md"
_SKILL_ROOT = ".vibe/skills"
_NON_NAME_CHARS = re.compile(r"[^a-z0-9]+")
_MAX_SKILL_NAME_LENGTH = 64
# A file or folder name a sandbox holds as it is: no separator, no dot segment, nothing a shell or a
# URL would change.
_SAFE_PATH_SEGMENT = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,127}")

type Sha256Hex = Annotated[str, Field(pattern=r"^[0-9a-f]{64}$")]
"""A SHA-256 digest as lowercase hex."""


class SkillSourceFile(RuntimeModel):
    path: Annotated[str, Field(min_length=1)]
    content_base64: str

    def content_bytes(self) -> bytes:
        return base64.b64decode(self.content_base64.encode("ascii"), validate=True)


class LocalSkillSource(RuntimeModel):
    type: Literal["local"] = "local"
    files: list[SkillSourceFile] = Field(default_factory=list)


class RegistrySkillSource(RuntimeModel):
    type: Literal["registry"] = "registry"
    id: UUID
    version: Annotated[int | None, Field(ge=1)] = None


type SkillSourceConfiguration = Annotated[
    LocalSkillSource | RegistrySkillSource,
    Field(discriminator="type"),
]


class RegistrySkillPin(RuntimeModel):
    id: UUID
    version: Annotated[int, Field(ge=1)]
    digest: Sha256Hex


class RegistrySkillAsset(RuntimeModel):
    path: Annotated[str, Field(min_length=1)]
    content_base64: str

    def content_bytes(self) -> bytes:
        return base64.b64decode(self.content_base64.encode("ascii"), validate=True)


class RegistrySkillContent(RuntimeModel):
    id: UUID
    version: Annotated[int, Field(ge=1)]
    digest: Sha256Hex
    name: str | None = None
    display_name: Annotated[str, Field(min_length=1)]
    description: Annotated[str, Field(min_length=1)]
    body: Annotated[str, Field(min_length=1)]
    assets: list[RegistrySkillAsset] = Field(default_factory=list)


class MaterializedSkillFile(RuntimeModel):
    path: Annotated[str, Field(min_length=1)]
    size_bytes: Annotated[int, Field(ge=0)]


class SkillCatalogEntry(RuntimeModel):
    name: Annotated[str, Field(min_length=1)]
    description: Annotated[str, Field(min_length=1)]
    path: Annotated[str, Field(min_length=1)]


class SkillMaterializationReceipt(RuntimeModel):
    entry: SkillCatalogEntry
    mountpoint: Annotated[str, Field(min_length=1)]
    workspace: Annotated[str, Field(min_length=1)]
    digest: Sha256Hex
    files: list[MaterializedSkillFile] = Field(default_factory=list)


class SkillSourceMaterialization(RuntimeModel):
    source: SkillSourceConfiguration
    pin: RegistrySkillPin | None = None
    receipt: SkillMaterializationReceipt


class SkillSnapshot(RuntimeModel):
    materializations: list[SkillSourceMaterialization] = Field(default_factory=list)
    fingerprint: Sha256Hex = "0" * 64

    @property
    def entries(self) -> list[SkillCatalogEntry]:
        return [materialization.receipt.entry for materialization in self.materializations]


class SkillWriteFile(RuntimeModel):
    path: Annotated[str, Field(min_length=1)]
    content_base64: str


class SkillWriteRequest(RuntimeModel):
    files: list[SkillWriteFile] = Field(default_factory=list)
    replace_existing_runtime_owned_paths: list[str] = Field(default_factory=list)
    readonly_paths: list[str] = Field(default_factory=list)
    timeout_seconds: Annotated[int, Field(gt=0)] = 60


class SkillVerificationRequest(RuntimeModel):
    command: Annotated[str, Field(min_length=1)]
    timeout_seconds: Annotated[int, Field(gt=0)] = 60


class SkillReadRequest(RuntimeModel):
    path: Annotated[str, Field(min_length=1)]
    max_bytes: Annotated[int, Field(gt=0)] = MAX_SKILL_MARKDOWN_BYTES
    timeout_seconds: Annotated[int, Field(gt=0)] = 60


class SkillHost(Protocol):
    @property
    def workspace(self) -> str: ...

    async def pin_registry_skills(
        self,
        sources: list[RegistrySkillSource],
    ) -> list[RegistrySkillPin]: ...

    async def fetch_registry_skills(
        self,
        pins: list[RegistrySkillPin],
    ) -> list[RegistrySkillContent]: ...

    async def write_materialized_skills(self, request: SkillWriteRequest) -> None: ...

    async def verify_materialized_skills(self, request: SkillVerificationRequest) -> bool: ...

    async def read_materialized_skill(self, request: SkillReadRequest) -> bytes: ...


class SkillCatalogState:
    """Live catalog consumed by one Runtime skill-read handler."""

    def __init__(self) -> None:
        self.entries: list[core_protocol.SkillDefinition] = []

    def replace(self, entries: list[core_protocol.SkillDefinition]) -> None:
        self.entries = list(entries)


def find_skill(
    skills: Sequence[core_protocol.SkillDefinition], name: str
) -> core_protocol.SkillDefinition | None:
    """The catalog entry a `skill.read` call's `name` argument selects."""
    return next((skill for skill in skills if skill.name == name), None)


class _SkillReadArguments(RuntimeModel):
    model_config = ConfigDict(extra="forbid")

    name: Annotated[str, Field(min_length=1)]


class SkillReadHandler(BuiltinToolHandler):
    def __init__(self, *, host: SkillHost, catalog_state: SkillCatalogState) -> None:
        self._host = host
        self._catalog_state = catalog_state

    async def execute(
        self,
        action: core_protocol.RuntimeBuiltinToolCallAction,
    ) -> ToolExecutionResult:
        if action.call.name != core_protocol.SKILL_READ_TOOL_NAME:
            raise ValueError(f"skill.read handler cannot execute {action.call.name}")
        try:
            arguments = _SkillReadArguments.model_validate(action.call.arguments)
        except ValidationError:
            return build_tool_execution_failure(
                "skill requires a skill name", code="invalid_arguments"
            )
        entry = find_skill(self._catalog_state.entries, arguments.name)
        if entry is None:
            return build_tool_execution_failure(
                f"Unknown skill: {arguments.name}", code="unknown_skill"
            )
        try:
            content = (
                await self._host.read_materialized_skill(SkillReadRequest(path=entry.path))
            ).decode("utf-8")
        except UnicodeDecodeError:
            return build_tool_execution_failure(
                f"Skill file is not valid UTF-8: {arguments.name}",
                code="invalid_skill_content",
            )
        except Exception as error:
            if is_sandbox_lost_error(error):
                return build_tool_execution_failure(
                    SANDBOX_LOST_MESSAGE,
                    code="sandbox_lost",
                    # A replacement sandbox does not rewrite skills, so a retry cannot succeed.
                    retryable=False,
                    details={"tool": core_protocol.SKILL_READ_TOOL_NAME},
                )
            return build_tool_execution_failure(
                f"Could not read materialized skill: {arguments.name}",
                code="skill_read_failed",
            )
        # The prompt catalog lists only names and descriptions, so the result
        # names the path that the skill's support files are relative to.
        return ToolExecutionSucceeded(
            content=[core_protocol.TextContentBlock(text=f"Skill path: {entry.path}\n\n{content}")]
        )


@dataclass(frozen=True, slots=True)
class _PreparedSkillSources:
    snapshot: SkillSnapshot
    obsolete_runtime_owned_paths: list[str]


async def prepare_skill_sources(
    sources: list[SkillSourceConfiguration],
    *,
    host: SkillHost | None,
    previous: SkillSnapshot | None = None,
) -> SkillSnapshot:
    prepared = await _prepare_skill_sources(sources, host=host, previous=previous)
    if prepared.obsolete_runtime_owned_paths:
        assert host is not None
        await _remove_materialized_skills(prepared.obsolete_runtime_owned_paths, host=host)
    return prepared.snapshot


async def _prepare_skill_sources(
    sources: list[SkillSourceConfiguration],
    *,
    host: SkillHost | None,
    previous: SkillSnapshot | None = None,
) -> _PreparedSkillSources:
    if host is None:
        if sources or (previous is not None and previous.materializations):
            raise ValueError("skill sources require a SkillHost")
        return _PreparedSkillSources(
            snapshot=SkillSnapshot(),
            obsolete_runtime_owned_paths=[],
        )
    _validate_sources(sources)
    retained = await _retained_materializations(sources, host=host, previous=previous)
    retained_keys = {_source_key(item.source) for item in retained}
    additions = [source for source in sources if _source_key(source) not in retained_keys]
    additions_by_source = await _materialize_sources(
        additions,
        host=host,
        retained_entries=[item.receipt.entry for item in retained],
    )
    materializations = [*retained, *additions_by_source]
    entries = [item.receipt.entry for item in materializations]
    _validate_catalog(entries)
    snapshot = SkillSnapshot(
        materializations=materializations,
        fingerprint=skill_catalog_fingerprint(entries),
    )
    return _PreparedSkillSources(
        snapshot=snapshot,
        obsolete_runtime_owned_paths=_obsolete_runtime_owned_paths(
            previous,
            snapshot,
            workspace=host.workspace,
        ),
    )


def skill_catalog_fingerprint(entries: list[SkillCatalogEntry]) -> str:
    digest = hashlib.sha256()
    for entry in sorted(entries, key=lambda item: item.name.encode("utf-8")):
        for value in (entry.name, entry.description, entry.path):
            encoded = value.encode("utf-8")
            digest.update(len(encoded).to_bytes(4, "big"))
            digest.update(encoded)
    return digest.hexdigest()


def skill_definitions(snapshot: SkillSnapshot) -> list[core_protocol.SkillDefinition]:
    return [
        core_protocol.SkillDefinition(
            name=entry.name,
            description=entry.description,
            path=entry.path,
        )
        for entry in snapshot.entries
    ]


async def _retained_materializations(
    sources: list[SkillSourceConfiguration],
    *,
    host: SkillHost,
    previous: SkillSnapshot | None,
) -> list[SkillSourceMaterialization]:
    if previous is None:
        return []
    requested_keys = {_source_key(source) for source in sources}
    retained = [
        materialization
        for materialization in previous.materializations
        if _source_key(materialization.source) in requested_keys
        and materialization.receipt.workspace == host.workspace
    ]
    if len(retained) != len(previous.materializations):
        return []
    if not retained:
        return []
    if await host.verify_materialized_skills(
        SkillVerificationRequest(command=_verification_command([item.receipt for item in retained]))
    ):
        return retained
    return []


async def _materialize_sources(
    sources: list[SkillSourceConfiguration],
    *,
    host: SkillHost,
    retained_entries: list[SkillCatalogEntry],
) -> list[SkillSourceMaterialization]:
    if not sources:
        return []
    registry_sources = [source for source in sources if isinstance(source, RegistrySkillSource)]
    pins = await host.pin_registry_skills(registry_sources) if registry_sources else []
    _validate_registry_pins(registry_sources, pins)
    contents = await host.fetch_registry_skills(pins) if pins else []
    content_by_id = {content.id: content for content in contents}
    if len(content_by_id) != len(contents) or set(content_by_id) != {pin.id for pin in pins}:
        raise SkillMaterializationError("Fetched skills do not match the pinned skill set")
    prepared: list[tuple[SkillSourceConfiguration, RegistrySkillPin | None, _PreparedSkill]] = []
    pins_by_id = {pin.id: pin for pin in pins}
    for source in sources:
        if isinstance(source, LocalSkillSource):
            prepared.append((source, None, _prepare_local_skill(source, workspace=host.workspace)))
            continue
        pin = pins_by_id[source.id]
        prepared.append(
            (
                source,
                pin,
                _prepare_registry_skill(pin, content_by_id[pin.id], workspace=host.workspace),
            )
        )
    _validate_catalog([*retained_entries, *(item[2].receipt.entry for item in prepared)])
    await _write_prepared_skills([item[2] for item in prepared], host=host)
    return [
        SkillSourceMaterialization(source=source, pin=pin, receipt=item.receipt)
        for source, pin, item in prepared
    ]


class SkillMaterializationError(ValueError):
    pass


class _PreparedFile(RuntimeModel):
    path: str
    content: bytes


class _PreparedSkill(RuntimeModel):
    receipt: SkillMaterializationReceipt
    files: list[_PreparedFile]


async def restore_materialized_skills(
    snapshot: SkillSnapshot,
    *,
    host: SkillHost | None,
) -> None:
    """Verify or rehydrate one persisted skill snapshot without registry repinning."""
    if not snapshot.materializations:
        return
    if host is None:
        raise ValueError("restoring skills requires a SkillHost")

    workspace = _absolute_path(host.workspace, label="workspace")
    receipts = [materialization.receipt for materialization in snapshot.materializations]
    if any(receipt.workspace != workspace for receipt in receipts):
        raise SkillMaterializationError("restored skill workspace does not match the SkillHost")
    for receipt in receipts:
        _validate_restored_receipt(receipt, workspace=workspace)
    if await host.verify_materialized_skills(
        SkillVerificationRequest(command=_verification_command(receipts))
    ):
        return

    prepared = await _prepare_restored_skills(snapshot.materializations, host=host)
    if [item.receipt for item in prepared] != receipts:
        raise SkillMaterializationError(
            "restored skill content does not match the persisted snapshot"
        )
    await _write_prepared_skills(prepared, host=host)


async def _write_prepared_skills(
    prepared: list[_PreparedSkill],
    *,
    host: SkillHost,
) -> None:
    if not prepared:
        return
    await host.write_materialized_skills(
        SkillWriteRequest(
            files=[
                SkillWriteFile(
                    path=posixpath.join(skill.receipt.mountpoint, file.path),
                    content_base64=base64.b64encode(file.content).decode("ascii"),
                )
                for skill in prepared
                for file in skill.files
            ],
            replace_existing_runtime_owned_paths=[skill.receipt.mountpoint for skill in prepared],
            readonly_paths=[skill.receipt.mountpoint for skill in prepared],
        )
    )


async def _remove_materialized_skills(
    paths: list[str],
    *,
    host: SkillHost,
) -> None:
    if not paths:
        return
    await host.write_materialized_skills(
        SkillWriteRequest(
            replace_existing_runtime_owned_paths=paths,
        )
    )


def _obsolete_runtime_owned_paths(
    previous: SkillSnapshot | None,
    current: SkillSnapshot,
    *,
    workspace: str,
) -> list[str]:
    if previous is None:
        return []
    current_paths = {
        materialization.receipt.mountpoint for materialization in current.materializations
    }
    return list(
        dict.fromkeys(
            materialization.receipt.mountpoint
            for materialization in previous.materializations
            if materialization.receipt.workspace == workspace
            and materialization.receipt.mountpoint not in current_paths
        )
    )


async def _prepare_restored_skills(
    materializations: list[SkillSourceMaterialization],
    *,
    host: SkillHost,
) -> list[_PreparedSkill]:
    registry_materializations = [
        materialization
        for materialization in materializations
        if isinstance(materialization.source, RegistrySkillSource)
    ]
    pins: list[RegistrySkillPin] = []
    for materialization in registry_materializations:
        source = materialization.source
        if not isinstance(source, RegistrySkillSource):
            raise SkillMaterializationError(
                "persisted registry materialization has an invalid source"
            )
        pin = materialization.pin
        if pin is None or pin.id != source.id:
            raise SkillMaterializationError("persisted registry skill is missing its matching pin")
        pins.append(pin)
    contents = await host.fetch_registry_skills(pins) if pins else []
    content_by_id = {content.id: content for content in contents}
    if len(content_by_id) != len(contents) or set(content_by_id) != {pin.id for pin in pins}:
        raise SkillMaterializationError(
            "Fetched skills do not match the persisted pinned skill set"
        )

    prepared: list[_PreparedSkill] = []
    for materialization in materializations:
        source = materialization.source
        if isinstance(source, LocalSkillSource):
            if materialization.pin is not None:
                raise SkillMaterializationError(
                    "persisted local skill unexpectedly has a registry pin"
                )
            prepared.append(
                _prepare_local_skill(
                    source,
                    workspace=host.workspace,
                    mountpoint=materialization.receipt.mountpoint,
                )
            )
            continue
        pin = materialization.pin
        if pin is None:
            raise SkillMaterializationError("persisted registry skill is missing its pin")
        prepared.append(
            _prepare_registry_skill(
                pin,
                content_by_id[pin.id],
                workspace=host.workspace,
                mountpoint=materialization.receipt.mountpoint,
            )
        )
    _validate_catalog([item.receipt.entry for item in prepared])
    return prepared


def _prepare_local_skill(
    source: LocalSkillSource,
    *,
    workspace: str,
    mountpoint: str | None = None,
) -> _PreparedSkill:
    folder = local_skill_folder(source.files)
    return _prepared_skill(
        name=folder.name,
        description=folder.description,
        files=folder.files,
        workspace=workspace,
        mountpoint=mountpoint,
    )


def _prepare_registry_skill(
    pin: RegistrySkillPin,
    content: RegistrySkillContent,
    *,
    workspace: str,
    mountpoint: str | None = None,
) -> _PreparedSkill:
    if content.version != pin.version:
        raise SkillMaterializationError(
            f"Pinned version unavailable for {pin.id}: "
            f"expected={pin.version}, got={content.version}"
        )
    if _registry_digest(content) != pin.digest:
        raise SkillMaterializationError(f"AIS digest mismatch for skill {pin.id}")
    folder = registry_skill_folder(
        identifier=str(content.id),
        name=content.name,
        display_name=content.display_name,
        description=content.description,
        body=content.body,
        assets=content.assets,
    )
    return _prepared_skill(
        name=folder.name,
        description=folder.description,
        files=folder.files,
        workspace=workspace,
        mountpoint=mountpoint,
    )


@dataclass(frozen=True, slots=True)
class SkillFolder:
    """One validated skill: its catalog metadata and the files of its folder.

    Every Host that turns a skill source into files goes through these builders, so a skill is
    accepted, named and laid out the same way whatever serves it.
    """

    name: str
    description: str
    body: str
    files: dict[str, bytes]
    """Contents keyed by normalized POSIX path relative to the folder, ``SKILL.md`` included."""


def local_skill_folder(files: Sequence[SkillSourceFile]) -> SkillFolder:
    """Read one local skill folder, checking its files and its ``SKILL.md``.

    A size error raised before ``SKILL.md`` is parsed cannot name the skill: the caller names
    the folder it read.
    """
    normalized = _normalized_source_files(files)
    markdown = normalized.get(_SKILL_ENTRY_FILE)
    if markdown is None:
        raise SkillMaterializationError(f"Local skill is missing {_SKILL_ENTRY_FILE}")
    name, description, body = _parse_local_skill_markdown(markdown)
    return SkillFolder(name=name, description=description, body=body, files=normalized)


def registry_skill_folder(
    *,
    identifier: str,
    name: str | None,
    display_name: str | None,
    description: str,
    body: str,
    assets: Sequence[RegistrySkillAsset],
) -> SkillFolder:
    """Lay out one AI Registry skill version as the folder of a local skill."""

    if not description.strip() or not body.strip():
        raise SkillMaterializationError(f"Skill {identifier} is missing required content")
    normalized_name = _normalized_skill_name(name, display_name, identifier)
    if len(description) > MAX_SKILL_DESCRIPTION_LENGTH:
        raise SkillMaterializationError(
            f"Skill {normalized_name!r} description is {len(description)} characters,"
            f" over the {MAX_SKILL_DESCRIPTION_LENGTH}-character limit"
        )
    normalized_assets = _normalized_source_files(
        [SkillSourceFile(path=asset.path, content_base64=asset.content_base64) for asset in assets],
        disallow_entry=True,
        skill=normalized_name,
    )
    quoted_description = json.dumps(description.strip(), ensure_ascii=False)
    markdown = (
        f"---\nname: {normalized_name}\ndescription: {quoted_description}\n---\n\n{body.rstrip()}\n"
    ).encode()
    if len(markdown) > MAX_SKILL_MARKDOWN_BYTES:
        raise SkillMaterializationError(
            f"{_SKILL_ENTRY_FILE} for skill {normalized_name!r} is {_format_size(len(markdown))},"
            f" over the {_format_size(MAX_SKILL_MARKDOWN_BYTES)} limit"
        )
    return SkillFolder(
        name=normalized_name,
        description=description.strip(),
        body=body.strip(),
        files={_SKILL_ENTRY_FILE: markdown, **normalized_assets},
    )


def _prepared_skill(
    *,
    name: str,
    description: str,
    files: dict[str, bytes],
    workspace: str,
    mountpoint: str | None = None,
) -> _PreparedSkill:
    normalized_workspace = _absolute_path(workspace, label="workspace")
    ordered_files = [
        _PreparedFile(path=path, content=content)
        for path, content in sorted(files.items(), key=lambda item: item[0].encode("utf-8"))
    ]
    digest = _materialization_digest([(item.path, item.content) for item in ordered_files])
    if mountpoint is None:
        mountpoint = _canonical_mountpoint(
            name=name,
            digest=digest,
            workspace=normalized_workspace,
        )
    else:
        mountpoint = _validated_restored_mountpoint(
            name=name,
            digest=digest,
            workspace=normalized_workspace,
            mountpoint=mountpoint,
        )
    return _PreparedSkill(
        receipt=SkillMaterializationReceipt(
            entry=SkillCatalogEntry(
                name=name,
                description=description,
                path=posixpath.join(mountpoint, _SKILL_ENTRY_FILE),
            ),
            mountpoint=mountpoint,
            workspace=normalized_workspace,
            digest=digest,
            files=[
                MaterializedSkillFile(path=item.path, size_bytes=len(item.content))
                for item in ordered_files
            ],
        ),
        files=ordered_files,
    )


def _normalized_source_files(
    files: Sequence[SkillSourceFile],
    *,
    disallow_entry: bool = False,
    skill: str | None = None,
) -> dict[str, bytes]:
    """The files by normalized path.

    ``skill`` names the skill in errors, when it is known before its ``SKILL.md`` is read.
    """
    owner = f"Skill {skill!r}" if skill else "Skill"
    normalized: dict[str, bytes] = {}
    total_asset_bytes = 0
    asset_count = 0
    for file in files:
        path = normalized_skill_file_path(file.path)
        if disallow_entry and path == _SKILL_ENTRY_FILE:
            raise SkillMaterializationError(
                f"asset path collides with generated {_SKILL_ENTRY_FILE}"
            )
        if path in normalized:
            raise SkillMaterializationError(f"Duplicate skill file {path!r}")
        content = file.content_bytes()
        if path == _SKILL_ENTRY_FILE:
            if len(content) > MAX_SKILL_MARKDOWN_BYTES:
                raise SkillMaterializationError(
                    f"{_SKILL_ENTRY_FILE} is {_format_size(len(content))},"
                    f" over the {_format_size(MAX_SKILL_MARKDOWN_BYTES)} limit"
                )
        else:
            asset_count += 1
            total_asset_bytes += len(content)
            if asset_count > MAX_SKILL_ASSET_COUNT:
                raise SkillMaterializationError(
                    f"{owner} has more than {MAX_SKILL_ASSET_COUNT} assets"
                )
            if len(content) > MAX_SKILL_ASSET_BYTES:
                raise SkillMaterializationError(
                    f"{owner} asset {path!r} is {_format_size(len(content))},"
                    f" over the {_format_size(MAX_SKILL_ASSET_BYTES)} limit"
                )
            if total_asset_bytes > MAX_TOTAL_SKILL_ASSET_BYTES:
                raise SkillMaterializationError(
                    f"{owner} assets total more than {_format_size(MAX_TOTAL_SKILL_ASSET_BYTES)}"
                )
        normalized[path] = content
    return dict(sorted(normalized.items(), key=lambda item: item[0].encode("utf-8")))


def skill_md_frontmatter_source(markdown: bytes) -> str:
    """The YAML source of a ``SKILL.md``'s frontmatter: the lines between its two ``---`` lines,
    each with its line break.

    Raises ``SkillMaterializationError`` for a file that is not UTF-8 or has no frontmatter.
    """

    # YAML 1.2 breaks lines only on \n, \r\n and \r, so the frontmatter's lines are split as it
    # does: a U+2028 inside a quoted value stays in that value.
    frontmatter, _body = _split_skill_markdown(markdown, yaml_1_2_line_breaks=True)
    return "".join(f"{line}\n" for line in frontmatter)


def _parse_local_skill_markdown(markdown: bytes) -> tuple[str, str, str]:
    frontmatter, body_lines = _split_skill_markdown(markdown)
    try:
        metadata = yaml.safe_load("\n".join(frontmatter))
    except yaml.YAMLError as exc:
        raise SkillMaterializationError(
            f"{_SKILL_ENTRY_FILE} frontmatter is not valid YAML: {exc}"
        ) from exc
    # A frontmatter nested deep enough makes the YAML parser exceed the recursion limit.
    except RecursionError as exc:
        raise SkillMaterializationError(
            f"{_SKILL_ENTRY_FILE} frontmatter is nested too deeply"
        ) from exc
    if not isinstance(metadata, dict):
        raise SkillMaterializationError(f"{_SKILL_ENTRY_FILE} frontmatter must be a YAML mapping")

    body = "\n".join(body_lines).strip()
    if not body:
        raise SkillMaterializationError(f"{_SKILL_ENTRY_FILE} metadata or content is invalid")
    try:
        # The mountpoint is not known yet; the path only satisfies the model's absolute-path rule.
        definition = core_protocol.SkillDefinition(
            **{field: metadata[field] for field in ("name", "description") if field in metadata},
            path=f"/{_SKILL_ENTRY_FILE}",
        )
    except ValidationError as exc:
        fields = "; ".join(
            f"{'.'.join(str(part) for part in error['loc'])}:"
            f" {error['msg'].removeprefix('Value error, ')}"
            for error in exc.errors()
        )
        # Only a short string is echoed: YAML aliases can make any other value's repr huge.
        name = metadata.get("name")
        skill = repr(name[:64]) if isinstance(name, str) and name else "a skill with no name"
        raise SkillMaterializationError(f"Invalid skill metadata for {skill}: {fields}") from exc
    if len(definition.description) > MAX_SKILL_DESCRIPTION_LENGTH:
        description_length = len(definition.description)
        raise SkillMaterializationError(
            f"Skill {definition.name[:64]!r} description is {description_length} characters,"
            f" over the {MAX_SKILL_DESCRIPTION_LENGTH}-character limit"
        )
    return definition.name, definition.description, body


def _split_skill_markdown(
    markdown: bytes, *, yaml_1_2_line_breaks: bool = False
) -> tuple[list[str], list[str]]:
    """The lines of a ``SKILL.md``'s frontmatter and of its body."""

    try:
        text = markdown.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise SkillMaterializationError(f"{_SKILL_ENTRY_FILE} must be valid UTF-8") from exc
    lines = re.split(r"\r\n|\r|\n", text) if yaml_1_2_line_breaks else text.splitlines()
    if not lines or lines[0].strip() != "---":
        raise SkillMaterializationError(f"{_SKILL_ENTRY_FILE} must start with YAML frontmatter")
    try:
        closing = next(
            index for index, line in enumerate(lines[1:], start=1) if line.rstrip() == "---"
        )
    except StopIteration as exc:
        raise SkillMaterializationError(f"{_SKILL_ENTRY_FILE} must close YAML frontmatter") from exc
    return lines[1:closing], lines[closing + 1 :]


def _format_size(count: int) -> str:
    """``count`` bytes for a person: ``512 KiB``, ``2.1 MiB``, ``300 bytes``.

    A size that is not a whole unit is rounded up, so one byte over a limit never reads as
    the limit.
    """
    for unit, scale in (("MiB", 1024 * 1024), ("KiB", 1024)):
        tenths = -(-count * 10 // scale)
        if tenths >= 10:
            if count % scale == 0:
                return f"{count // scale} {unit}"
            return f"{tenths // 10}.{tenths % 10} {unit}"
    return f"{count} bytes"


def _validate_sources(sources: list[SkillSourceConfiguration]) -> None:
    keys = [_source_key(source) for source in sources]
    if len(keys) != len(set(keys)):
        raise SkillMaterializationError("Skill sources contain duplicate entries")


def _validate_registry_pins(
    sources: list[RegistrySkillSource],
    pins: list[RegistrySkillPin],
) -> None:
    by_id = {pin.id: pin for pin in pins}
    if len(by_id) != len(pins) or set(by_id) != {source.id for source in sources}:
        raise SkillMaterializationError("Registry resolver returned invalid pins")
    for source in sources:
        if source.version is not None and by_id[source.id].version != source.version:
            raise SkillMaterializationError(
                f"requested version {source.version} is unavailable for skill {source.id}"
            )


def _validate_catalog(entries: list[SkillCatalogEntry]) -> None:
    names = [entry.name for entry in entries]
    paths = [entry.path for entry in entries]
    if len(names) != len(set(names)):
        raise SkillMaterializationError("Skill catalog contains duplicate names")
    if len(paths) != len(set(paths)):
        raise SkillMaterializationError("Skill catalog contains duplicate paths")


def _source_key(source: SkillSourceConfiguration) -> str:
    if isinstance(source, RegistrySkillSource):
        return f"registry:{source.id}:{source.version}"
    digest = hashlib.sha256()
    for file in source.files:
        digest.update(file.path.encode())
        digest.update(file.content_base64.encode())
    return f"local:{digest.hexdigest()}"


def _normalized_skill_name(name: str | None, display_name: str | None, identifier: str) -> str:
    for candidate in (name, display_name, f"skill-{identifier.replace('-', '')}"):
        if candidate is None:
            continue
        normalized = _NON_NAME_CHARS.sub("-", candidate.strip().lower()).strip("-")
        normalized = normalized[:_MAX_SKILL_NAME_LENGTH].rstrip("-")
        if normalized:
            return normalized
    raise SkillMaterializationError("Skill does not have a usable name")


def _skill_root(workspace: str) -> str:
    return posixpath.join(_absolute_path(workspace, label="workspace"), _SKILL_ROOT)


def _canonical_mountpoint(*, name: str, digest: str, workspace: str) -> str:
    slug = _normalized_skill_name(name, name, digest)
    return _direct_skill_mountpoint(
        posixpath.join(_skill_root(workspace), f"{slug}-{digest}"),
        workspace=workspace,
    )


def _legacy_mountpoint(*, name: str, workspace: str) -> str:
    return _direct_skill_mountpoint(
        posixpath.join(_skill_root(workspace), name),
        workspace=workspace,
    )


def _direct_skill_mountpoint(mountpoint: str, *, workspace: str) -> str:
    normalized_mountpoint = _absolute_path(mountpoint, label="skill mountpoint")
    root = _skill_root(workspace)
    if PurePosixPath(normalized_mountpoint).parent != PurePosixPath(root):
        raise SkillMaterializationError(
            f"skill mountpoint must be a direct child of the skill root: {mountpoint!r}"
        )
    return normalized_mountpoint


def _validated_restored_mountpoint(
    *,
    name: str,
    digest: str,
    workspace: str,
    mountpoint: str,
) -> str:
    normalized_mountpoint = _direct_skill_mountpoint(mountpoint, workspace=workspace)
    allowed_mountpoints = {
        _canonical_mountpoint(name=name, digest=digest, workspace=workspace),
        _legacy_mountpoint(name=name, workspace=workspace),
    }
    if normalized_mountpoint not in allowed_mountpoints:
        raise SkillMaterializationError(
            f"restored skill mountpoint does not match skill metadata: {mountpoint!r}"
        )
    return normalized_mountpoint


def _validate_restored_receipt(receipt: SkillMaterializationReceipt, *, workspace: str) -> None:
    mountpoint = _validated_restored_mountpoint(
        name=receipt.entry.name,
        digest=receipt.digest,
        workspace=workspace,
        mountpoint=receipt.mountpoint,
    )
    if receipt.entry.path != posixpath.join(mountpoint, _SKILL_ENTRY_FILE):
        raise SkillMaterializationError("restored skill entry path does not match its mountpoint")


def normalized_skill_file_path(path: str) -> str:
    """Normalize a path relative to a skill folder, or reject one that could leave it."""

    if not path or "\0" in path or "\\" in path or path.endswith("/"):
        raise SkillMaterializationError(f"Invalid skill file path {path!r}")
    pure_path = PurePosixPath(path)
    if pure_path.is_absolute() or ".." in pure_path.parts:
        raise SkillMaterializationError(f"Invalid skill file path {path!r}")
    normalized = posixpath.normpath(path)
    if normalized in {"", "."}:
        raise SkillMaterializationError(f"Invalid skill file path {path!r}")
    return normalized


def is_safe_path_segment(segment: str) -> bool:
    """Whether ``segment`` can name a file or folder in a sandbox as it is, as a skill's folder
    under the skills root does."""

    return _SAFE_PATH_SEGMENT.fullmatch(segment) is not None


def _absolute_path(path: str, *, label: str) -> str:
    pure_path = PurePosixPath(path)
    if not path or "\0" in path or not pure_path.is_absolute() or ".." in pure_path.parts:
        raise SkillMaterializationError(f"{label} must be an absolute sandbox path: {path!r}")
    return posixpath.normpath(path)


def _registry_digest(content: RegistrySkillContent) -> str:
    digest = hashlib.sha256()
    body = content.body.encode()
    digest.update(b"B")
    digest.update(len(body).to_bytes(8, "big"))
    digest.update(body)
    for path, asset in sorted(
        ((asset.path, asset.content_bytes()) for asset in content.assets),
        key=lambda item: item[0].encode(),
    ):
        normalized = normalized_skill_file_path(path)
        path_bytes = normalized.encode()
        digest.update(b"A")
        digest.update(len(path_bytes).to_bytes(4, "big"))
        digest.update(path_bytes)
        digest.update(len(asset).to_bytes(8, "big"))
        digest.update(asset)
    return digest.hexdigest()


def _materialization_digest(files: list[tuple[str, bytes]]) -> str:
    digest = hashlib.sha256()
    for path, content in sorted(files, key=lambda item: item[0].encode()):
        path_bytes = path.encode()
        digest.update(len(path_bytes).to_bytes(4, "big"))
        digest.update(path_bytes)
        digest.update(len(content).to_bytes(8, "big"))
        digest.update(content)
    return digest.hexdigest()


def _verification_command(receipts: list[SkillMaterializationReceipt]) -> str:
    expected = [
        {
            "mountpoint": receipt.mountpoint,
            "digest": receipt.digest,
            "files": [{"path": file.path, "size": file.size_bytes} for file in receipt.files],
        }
        for receipt in receipts
    ]
    return (
        "python3 - <<'PY'\n"
        "import hashlib, json, os, stat\n"
        f"expected = json.loads({json.dumps(json.dumps(expected))})\n"
        "for receipt in expected:\n"
        "  observed = {}\n"
        "  try:\n"
        "    root = receipt['mountpoint']; info = os.lstat(root)\n"
        "    if stat.S_ISLNK(info.st_mode) or not stat.S_ISDIR(info.st_mode): raise ValueError()\n"
        "    wanted = {item['path']: item['size'] for item in receipt['files']}\n"
        "    marker = '.nuage-runtime-owned'\n"
        "    for current, dirs, files in os.walk(root, followlinks=False):\n"
        "      for filename in files:\n"
        "        path = os.path.join(current, filename); info = os.lstat(path)\n"
        "        if stat.S_ISLNK(info.st_mode) or not stat.S_ISREG(info.st_mode):\n"
        "          raise ValueError()\n"
        "        relative = os.path.relpath(path, root).replace(os.sep, '/')\n"
        "        if relative == marker:\n"
        "          continue\n"
        "        if relative not in wanted or info.st_size != wanted[relative]:\n"
        "          raise ValueError()\n"
        "        observed[relative] = path\n"
        "    if set(observed) != set(wanted): raise ValueError()\n"
        "    digest = hashlib.sha256()\n"
        "    for relative in sorted(observed, key=lambda value: value.encode()):\n"
        "      encoded = relative.encode()\n"
        "      digest.update(len(encoded).to_bytes(4, 'big'))\n"
        "      digest.update(encoded)\n"
        "      digest.update(wanted[relative].to_bytes(8, 'big'))\n"
        "      with open(observed[relative], 'rb') as file:\n"
        "        while chunk := file.read(65536): digest.update(chunk)\n"
        "    if digest.hexdigest() != receipt['digest']: raise ValueError()\n"
        "  except (OSError, ValueError): print('invalid'); raise SystemExit()\n"
        "print('valid')\n"
        "PY"
    )


__all__ = [
    "LocalSkillSource",
    "MAX_SKILL_DESCRIPTION_LENGTH",
    "MAX_SKILL_MARKDOWN_BYTES",
    "RegistrySkillContent",
    "RegistrySkillAsset",
    "RegistrySkillPin",
    "RegistrySkillSource",
    "Sha256Hex",
    "SkillCatalogEntry",
    "SkillCatalogState",
    "SkillFolder",
    "SkillHost",
    "SkillMaterializationError",
    "SkillMaterializationReceipt",
    "SkillReadHandler",
    "SkillReadRequest",
    "SkillSnapshot",
    "SkillSourceConfiguration",
    "SkillSourceFile",
    "SkillVerificationRequest",
    "SkillWriteFile",
    "SkillWriteRequest",
    "is_safe_path_segment",
    "local_skill_folder",
    "normalized_skill_file_path",
    "skill_md_frontmatter_source",
    "prepare_skill_sources",
    "registry_skill_folder",
    "skill_catalog_fingerprint",
    "skill_definitions",
]
