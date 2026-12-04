"""Each deployment base's own code in the SDK (DSL-353, docs/plans/2026-10-30-family-registries.md
§6.6): what the CLI calls it, its presets and build steps, how its rows read, which robot
`dreamscale run` drives it on, how its RTC is set, how `deployments create` adds one, what
Detect shows, and the contract its sessions export. These are its sections (``Create``,
``Show``, ``Detect``, ``Rtc``, ``Session``, ``Upload``): a base gives a section of its own, or
has the shared default.

A base's module, ``dreamscale.deploy_bases.<family>`` (the family manifest's id), declares one
``DeployBase`` as ``BASE``; this registry loads one per family the manifest deploys, in its
order. The CLI (``checkpoints_cmd``, ``cli``) and the policy runtime ask the base and never
name it. A base's code reads the CLI's shared helpers through ``cmd`` and ``cli``, looked up
when called (so the CLI modules may import this registry, and a test's patch of them holds).
"""

from __future__ import annotations

import importlib
from collections.abc import Callable, Mapping
from dataclasses import InitVar, dataclass, field, fields, replace
from typing import Any, Literal

from dreamscale_core import families as public

from dreamscale import _deployment_families as manifest


class _Module:
    """A module looked up when first used."""

    def __init__(self, name: str) -> None:
        self._name = name

    def __getattr__(self, attr: str) -> Any:
        return getattr(importlib.import_module(self._name), attr)


cmd: Any = _Module("dreamscale.checkpoints_cmd")
cli: Any = _Module("dreamscale.cli")


@dataclass(frozen=True)
class Base:
    """What differs between the bases a deployment fine-tunes, for the CLI."""

    presets: dict[str, str]  # preset id -> label
    build_steps: tuple[tuple[str, tuple[str, ...]], ...]
    typical_build: str | None


@dataclass(frozen=True)
class ExportedBase:
    """``deployment``: ``module:Class`` whose ``from_json`` parses the session's deployment
    block. ``contract``: ``module:function(resolved_config, deployment)`` returning its
    RuntimeContract. ``label`` names the base in errors. ``pad_episode_start_commands``:
    before its first executed command, the command window starts at the measured state
    (FLUX's upstream initializes it so). ``state``: what is done with a state that isn't one
    plain vector: "send" it as it is (ABC-VLA's server reads helpers' states), "convert" a
    two-arm state to one vector (InternW0's server reads one vector), or "refuse" it before
    sending (FLUX's: a helper's joint layout isn't assumed to be the export's)."""

    label: str
    deployment: str
    contract: str = ""
    pad_episode_start_commands: bool = False
    state: Literal["send", "convert", "refuse"] = "send"

    def __post_init__(self) -> None:
        if not self.contract:
            object.__setattr__(
                self, "contract", self.deployment.partition(":")[0] + ":runtime_contract",
            )

    def parse(self, data: Any) -> Any:
        return _load(self.deployment).from_json(data)

    def runtime_contract(self, resolved: Any, deployment: Any) -> Any:
        return _load(self.contract)(resolved, deployment)


@dataclass(frozen=True)
class SessionBase:
    """A base whose sessions carry their deployment's robot while the session's resolved
    configuration carries the contract (π0.5's). ``deployment``: ``module:Class`` whose
    ``from_json`` parses the session's deployment block. ``contract``:
    ``module:function(resolved_config, deployment, chunk_size_override)`` returning its
    RuntimeContract. ``control_hz``: ``module:function(requested)``, the command rate a caller
    may ask for (None: the session's)."""

    deployment: str
    contract: str
    control_hz: str

    def parse(self, data: Any) -> Any:
        return _load(self.deployment).from_json(data)

    def runtime_contract(self, resolved: Any, deployment: Any,
                         chunk_size_override: int | None = None) -> Any:
        return _load(self.contract)(resolved, deployment, chunk_size_override)

    def resolve_control_hz(self, requested: Any) -> float | None:
        return _load(self.control_hz)(requested)


def _load(path: str) -> Callable[..., Any] | Any:
    module, name = path.split(":")
    return getattr(importlib.import_module(module), name)


@dataclass(frozen=True)
class Create:
    """``deploy_base.create``: how `deployments create` adds one."""

    # `deployments create --base <name>`: every option the command takes, as keywords.
    command: Callable[..., None] | None = None
    # `deployments create --base <name> --official <checkpoint>`: one of its family's own
    # published checkpoints by name (None: the base offers none).
    official: Callable[..., None] | None = None
    # Robot flags its command reads itself, beyond the ones its family's create fields declare
    # (create_flags): a client-side robot of its own.
    own_flags: tuple[str, ...] = ()


def execute_create(add: Callable[..., dict], **kwargs: Any) -> None:
    """Run the create command and exit unsuccessfully if its build failed."""
    result = {}
    cli.run_or_exit(lambda **options: result.update(add(**options)), **kwargs)
    if result.get("status") == "failed":
        raise cli.typer.Exit(code=1)


@dataclass(frozen=True)
class CheckpointImport:
    """Import a checkpoint with the base's robot and sampler options."""

    add: Callable[..., dict] | str
    options: Callable[..., dict]
    accepts_path: bool = True

    def create(self, *, repo, revision, name, hf_token, path, region, wait, keep_warm, slug,
               region_fallback=None, **flags: Any) -> None:
        options = self.options(region=region, keep_warm=keep_warm, **flags)
        region = options.pop("region", region or cmd.AUTO_REGION)
        if self.accepts_path:
            options["path"] = path
        add = _load(self.add) if isinstance(self.add, str) else self.add
        execute_create(
            add, repo=repo, revision=revision, name=name, hf_token=hf_token, region=region,
            wait=wait, keep_warm=keep_warm, slug=slug, region_fallback=region_fallback, **options,
        )


def option_flag(name: str) -> str:
    """Spell a Python option name the way it appears on the command line."""
    return cli._flag(name)


def deployment_command(
    pick: Callable[[dict], public.CliRunner | str | None], *, python_model: str | None = None,
) -> Callable[[dict], str | None]:
    """Use the selected robot's command, or show how to connect from Python."""
    def command(deployment: dict) -> str | None:
        robot = pick(deployment.get("embodiment") or {})
        if isinstance(robot, str):
            robot = public.CliRunner(robot, robot)
        if robot is not None:
            return robot.command(deployment["id"])
        if python_model is None:
            return None
        return f'dreamscale.connect("{python_model}", deployment="{deployment["id"]}")'

    return command


@dataclass(frozen=True)
class Fact:
    """One fact `deployments show` prints of a row: a stable key, its label and its text."""

    key: str
    label: str
    text: str


@dataclass(frozen=True)
class Show:
    """``deploy_base.show``: how `deployments list` and `deployments show` read its rows."""

    robot_line: Callable[[dict], str] | None = None
    # `deployments show`: the facts of a row its shared lines don't say, in order, after the
    # robot line (None: use the control plane's details rows).
    facts: Callable[[dict], list[Fact]] | None = None
    # `deployments show`: the rtc line of a row with an RTC method (None: the shared one), or
    # None for a method it can't describe (no line).
    describe_rtc: Callable[[dict], str | None] | None = None
    lists_rtc: bool = False  # `deployments list` shows its RTC method
    # ``(row, build steps)`` -> the build steps of a row it claims (``Detect.claims_rows``), as
    # its build's progress shows them.
    row_steps: Callable[[dict, tuple], tuple] | None = None


@dataclass(frozen=True)
class Presentation:
    """The labels and formatters not covered by the declaration or the CLI tables."""

    robot_line: Callable[[dict], str]
    found_lines: Callable[[dict], list[str]] | None = None
    facts: Callable[[dict], list[Fact]] | None = None
    describe_rtc: Callable[[dict], str | None] | None = None
    row_steps: Callable[[dict, tuple], tuple] | None = None
    lists_rtc: bool | None = None


@dataclass(frozen=True)
class Detect:
    """``deploy_base.detect``: which base a repo or a deployment row is, and what Detect shows
    of a repo."""

    # Detect reads it as this base (``model=<name>``); what `deployments inspect` prints of it
    # (None: its robot line).
    as_itself: bool = False
    found_lines: Callable[[dict], list[str]] | None = None
    # Detect when `--base` names it or is auto (and it doesn't detect as itself):
    # ``(client, repo, revision, token, base, path)`` -> (the base it read the repo as, found).
    inspect: Callable[..., Any] | None = None
    # A row serving its model is its, ahead of any reading as π0.5 (rows from before bases
    # were named carry only the model).
    claims_model: bool = False
    # A row naming its id (``base_model``, else ``model``) or one of its source formats (the
    # family manifest's) is its, after the bases that claim their model.
    claims_rows: bool = False


@dataclass(frozen=True)
class Rtc:
    """``deploy_base.rtc``: how `deployments rtc` sets its RTC."""

    # ``(row, checkpoint id, method, max delay, client factory, print)`` (None: no RTC setting;
    # ``refusal_fix`` says what to do instead).
    set: Callable[..., dict] | None = None
    refusal_fix: str = "nothing to change: its base fixes RTC"


@dataclass(frozen=True)
class Session:
    """``deploy_base.session``: the contract its sessions run on, and the robots that run
    them."""

    exported: ExportedBase | None = None
    # Catalog models its deployments serve, with the contract their sessions export.
    catalog_exports: Mapping[str, ExportedBase] = field(default_factory=dict)
    # Its sessions' robot and contract (SessionBase), where neither is exported.
    hooks: SessionBase | None = None
    # What a caller sees of its sessions' contract before one opens (RuntimeContract's
    # arguments), keyed by its id; None: none of its own.
    preview_contract: Mapping[str, Any] | None = None
    # The errors-catalog code a control plane that predates its deployments refuses its
    # sessions with (an unknown model, or a request naming it).
    unavailable: str | None = None
    # Its robot presets: preset id -> its robot's layout (policy.deployment.PresetLayout).
    robot_presets: Mapping[str, Any] = field(default_factory=dict)
    # Recorded rigs (`dreamscale run <robot>`, embodiments) that run its deployments, beyond
    # its presets' robots.
    robots: tuple[str, ...] = ()
    # robot -> the module of the end-effector adapter its deployments run through there: its
    # ``ADAPTER`` class and ``describe_failures(policy)``.
    robot_adapters: Mapping[str, str] = field(default_factory=dict)
    # robot -> ``module:function(rig, runner)`` returning the rig's observe for its deployments
    # (their cameras under the deployment's own names; ``runner``: () -> the task runner).
    robot_observe: Mapping[str, str] = field(default_factory=dict)
    # Its robot waits for each chunk and runs it from its first action: `dreamscale run`
    # drives it in sync mode.
    waits_for_each_chunk: bool = False
    # The model `dreamscale run <robot> --deployment` runs: ``(robot, checkpoint id, row,
    # --model)``, or an error naming how to run it (None: `dreamscale run` doesn't drive it).
    runner: Callable[[Any, str, dict, str | None], str | None] | None = None
    # The command that runs a trained deployment on its robot, where its base knows it (None,
    # or None from it: Python).
    run_command: Callable[[dict], str | None] | None = None


@dataclass(frozen=True)
class Upload:
    """``deploy_base.upload``: what a local source is, and what its upload sends."""

    # A single local checkpoint file is a source, beside a folder, and Detect and the upload
    # read its torch archives member by member (local_checkpoint.upload_plan).
    local_archive: bool = False


@dataclass(frozen=True)
class Adapter:
    """Client hooks that fit inside the shared deployment sections."""

    presentation: Presentation
    runtime: Session
    checkpoint: CheckpointImport | None = None
    official: Callable[..., None] | None = None
    refuse_import: Callable[..., None] | None = None
    inspect: Callable[..., Any] | None = None
    legacy_model_rows: bool = False
    rtc_setter: Callable[..., dict] | None = None
    rtc_label: str | None = None
    legacy_trained_rtc: bool = False
    bound_prefix: bool = False
    recorded_runners: bool = False
    local_archive: bool = False


_SECTIONS = ("create", "show", "detect", "rtc", "session", "upload")


@dataclass(frozen=True)
class DeployBase:
    """One deployment base, as the SDK runs it: what names it, then its sections, each the
    shared default where the base gives none of its own (opt_outs' ``deploy_base.<section>``
    pieces)."""

    family: str  # its manifest id
    name: str  # what `--base` parses it to; for a units base, the model its deployments serve
    label: str
    cli: Base
    aliases: tuple[str, ...] = ()  # other names `--base` takes
    # The `--base` name a refusal tells the user to create one with (default: the listed one,
    # else its name).
    creates_as: str | None = None
    # `--base`'s default, and the base Detect reads a repo as first (``Detect.inspect``): one
    # base.
    default: bool = False
    # Kept for compatibility, always empty: no base has an engine setting (Praxis-1 always runs
    # its fast engine).
    engines: tuple[str, ...] = ()
    create: Create = field(default_factory=Create)
    show: Show = field(default_factory=Show)
    detect: Detect = field(default_factory=Detect)
    rtc: Rtc = field(default_factory=Rtc)
    session: Session = field(default_factory=Session)
    upload: Upload = field(default_factory=Upload)
    adapter: InitVar[Adapter | None] = None
    bespoke_sections: frozenset[str] = field(init=False, repr=False, compare=False)

    def __post_init__(self, adapter: Adapter | None) -> None:
        bespoke = frozenset(
            section.name for section in fields(self)
            if section.name in _SECTIONS
            and getattr(self, section.name) != section.default_factory()
        )
        object.__setattr__(self, "bespoke_sections", bespoke)
        if adapter is None:
            return

        descriptor = self.descriptor
        sources = descriptor.source_kinds
        if "hub" in sources or "upload" in sources:
            command = adapter.checkpoint.create if adapter.checkpoint else None
        elif adapter.refuse_import is not None:
            def command(*, repo: str, **_: Any) -> None:
                cli.run_or_exit(adapter.refuse_import, repo=repo)
        else:
            command = None
        presentation = adapter.presentation
        bounds = descriptor.rtc
        trained = "trained" in bounds.methods if bounds is not None else adapter.legacy_trained_rtc
        set_rtc = adapter.rtc_setter
        if set_rtc is None and trained:
            def set_rtc(row, checkpoint_id, method, max_delay, client_factory, print_fn):
                return cmd.set_prefix_rtc(
                    row, checkpoint_id, method, max_delay, client_factory, print_fn,
                    label=adapter.rtc_label or self.label,
                    bound=bounds.delay_max if adapter.bound_prefix and bounds is not None else None,
                )
        runtime = adapter.runtime
        if adapter.recorded_runners and descriptor.cli_runners is not None:
            runtime = replace(
                runtime, robots=tuple(runner.robot for runner in descriptor.cli_runners),
            )
        defaults = {
            "create": Create(command, adapter.official if "official" in sources else None),
            "show": Show(
                robot_line=presentation.robot_line, facts=presentation.facts,
                describe_rtc=presentation.describe_rtc, row_steps=presentation.row_steps,
                lists_rtc=trained if presentation.lists_rtc is None else presentation.lists_rtc,
            ),
            "detect": Detect(
                as_itself=bool(descriptor.source_formats) and adapter.inspect is None,
                found_lines=presentation.found_lines, inspect=adapter.inspect,
                claims_model=adapter.legacy_model_rows, claims_rows=self.default,
            ),
            "rtc": Rtc(set=set_rtc),
            "session": runtime,
            "upload": Upload(local_archive="upload" in sources and adapter.local_archive),
        }
        for section, value in defaults.items():
            if section not in bespoke:
                object.__setattr__(self, section, value)

    @property
    def descriptor(self) -> public.DeploymentDescriptor:
        """The deployment declaration installed with this base."""
        return manifest.family(self.family).deploy

    @property
    def listed_as(self) -> str | None:
        """The name `--base`'s choices offer: its family's public name once Core releases the
        family (``dreamscale_core.families.released``), else None (unlisted)."""
        if not public.released(self.family):
            return None
        return public.family(self.family).deploy.public_id


def _load_bases() -> tuple[DeployBase, ...]:
    out = []
    for family in manifest.FAMILIES:
        if family.deploy is None:
            continue
        path = getattr(family, "sdk_module", None) or f"{__name__}.{family.id}"
        module = importlib.import_module(path)
        base = module.BASE
        if not isinstance(base, DeployBase) or base.family != family.id:
            raise RuntimeError(f"{path}.BASE is not its DeployBase")
        out.append(base)
    aliases = [alias for base in out for alias in (base.name, *base.aliases)]
    if len(set(aliases)) != len(aliases):
        raise RuntimeError("two deployment bases share a name")
    if sum(base.default for base in out) != 1:
        raise RuntimeError("exactly one deployment base is the default (DeployBase.default)")
    return tuple(out)


_BASES: tuple[DeployBase, ...] | None = None


def bases() -> tuple[DeployBase, ...]:
    """Every deployment base, in the manifest's order (loaded when first asked: the policy
    runtime imports this package, and a base's module imports the runtime's)."""
    global _BASES
    if _BASES is None:
        _BASES = _load_bases()
    return _BASES


def __getattr__(name: str) -> Any:
    if name == "BASES":
        return bases()
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


def named(name: str | None) -> DeployBase | None:
    """The base a name (or an alias) is, else None."""
    return next((b for b in bases() if name in (b.name, *b.aliases)), None)


def default() -> DeployBase:
    """The base `--base` defaults to."""
    return next(base for base in bases() if base.default)


def of_model(model: str | None) -> DeployBase | None:
    """The base whose sessions a model name opens: its manifest id or public name (never a CLI
    alias), else None."""
    for base in bases():
        deploy = base.descriptor
        if model in (base.name, deploy.base, deploy.public_id):
            return base
    return None


def claiming(row: dict) -> DeployBase | None:
    """The base that claims a deployment row by its id or source format (``claims_rows``)."""
    from dreamscale.model_names import internal_model

    model = row.get("base_model") or row.get("model") or ""
    for base in bases():
        deploy = base.descriptor
        if base.detect.claims_rows and (internal_model(str(model)) == deploy.base
                                 or row.get("source_format") in deploy.source_formats):
            return base
    return None


def running_on(robot: str) -> tuple[DeployBase, ...]:
    """The bases whose deployments a recorded rig runs (``robots``), in the manifest's order."""
    return tuple(base for base in bases() if robot in base.session.robots)


def robot_presets() -> dict[str, Any]:
    """Every robot preset a base declares: preset id -> its robot's layout."""
    return {preset: layout for base in bases()
            for preset, layout in base.session.robot_presets.items()}


def names() -> dict[str, str]:
    """Every name `--base` takes -> the base's name."""
    return {alias: base.name for base in bases() for alias in (base.name, *base.aliases)}


def listed() -> tuple[str, ...]:
    """The names `--base` offers, in the manifest's order."""
    return tuple(base.listed_as for base in bases() if base.listed_as)


def exported_bases() -> dict[str, ExportedBase]:
    """Every model whose sessions export their contract: the units bases and the catalog
    models their deployments serve."""
    out: dict[str, ExportedBase] = {}
    for base in bases():
        if base.session.exported is not None:
            out[base.name] = base.session.exported
    for base in bases():
        out.update(base.session.catalog_exports)
    return out
