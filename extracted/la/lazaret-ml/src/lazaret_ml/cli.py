"""The ``lazaret`` command.

Every command takes ``--json`` so the web UI and CI read the same output. Errors go
to stderr, or as ``{"error": ...}`` on stdout with ``--json``, with exit code 2.
"""

from __future__ import annotations

import dataclasses
import json
import os
import shlex
import shutil
import sys
import tempfile
import textwrap
from collections.abc import Callable
from contextlib import nullcontext
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from functools import partial
from importlib.resources import files as package_files
from pathlib import Path
from typing import Annotated, Any, Literal, NoReturn, cast

import typer

from lazaret_ml import __version__, cancel, decisions, guidance, overview, run_log
from lazaret_ml import findings as identities
from lazaret_ml.checkpoints import Checkpoints
from lazaret_ml.config import (
    DEFAULT_CONFIG_PATH,
    DEFAULT_ENV_FILE,
    Config,
    ConfigError,
    Secrets,
    Settings,
    load_settings,
)
from lazaret_ml.decisions import DecisionError
from lazaret_ml.gpu.rental import Quote, RentalWaits
from lazaret_ml.hub.client import HttpHubClient, HubClient
from lazaret_ml.hub.source import SourceError, parse_model_ref
from lazaret_ml.progress import STATUS_COLORS, Progress
from lazaret_ml.providers import StoreProvider
from lazaret_ml.runs import (
    STATE_KEY_NAME,
    STEP_IDS,
    Check,
    Mode,
    Reason,
    RunState,
    RunStateError,
    RunStore,
    Status,
    Step,
    StepId,
    new_run,
)
from lazaret_ml.sandbox import recovery
from lazaret_ml.sandbox.docker import DockerSandbox, Sandbox, SandboxSetupError
from lazaret_ml.sandbox.remote import SESSIONS_FILE, RemoteSandbox
from lazaret_ml.steps.download import files_to_download, run_download
from lazaret_ml.steps.gpu_test import run_gpu_test
from lazaret_ml.steps.promote import run_promote
from lazaret_ml.steps.rebuild import run_rebuild
from lazaret_ml.steps.resolve import TRAINING_LOG_KIND, run_resolve
from lazaret_ml.steps.scan import run_scan
from lazaret_ml.steps.template_check import run_template
from lazaret_ml.steps.weight_diff import run_weight_diff
from lazaret_ml.trust.verify import (
    Reader,
    Signer,
    VerifyError,
    make_reader,
    parse_location,
    status_location,
    verify_promoted,
)

TESTING_WARNING = "Testing, not promotable"
LOCAL_SANDBOX_NOTE = (
    "Note: the model was checked on this machine. gVisor sandboxes it, but shares this "
    "machine's kernel; for models you do not trust yet, set sandbox.provider to a cloud "
    "provider so the checks run on a throwaway machine."
)

# Who is approving or rejecting, when --by is not given.
APPROVER_VARIABLE = "LAZARET_APPROVER"
APPROVER_KEY_VARIABLE = "LAZARET_APPROVER_KEY"  # approver_keys.KEY_ENV
STATUS_KEY_VARIABLE = "LAZARET_STATUS_KEY"  # trust.status.KEY_ENV

app = typer.Typer(
    help="Gate Hugging Face models before they reach the trusted bucket.",
    no_args_is_help=True,
    add_completion=False,
)

# How `lazaret --help` groups the commands, in the order they are needed.
EXAMPLE_KEY_FILE = "/etc/lazaret/signing.pem"  # signing.key_file in the example config
START = "Start"
FOLLOW = "Follow a run"
DECIDE = "Decide"
CONSUME = "After promotion"
MAINTAIN = "Set up and maintain"

sandbox_app = typer.Typer(help="Build and check the gVisor sandbox.", no_args_is_help=True)
app.add_typer(sandbox_app, name="sandbox", rich_help_panel=MAINTAIN)
bench_app = typer.Typer(help="Evaluation corpus and benchmark.", no_args_is_help=True)
app.add_typer(bench_app, name="bench", rich_help_panel=MAINTAIN)

RunArgument = Annotated[
    str, typer.Argument(help="Run id, or the start or end of one (see `lazaret runs`).")
]
ReadRunArgument = Annotated[
    str,
    typer.Argument(help="Run id, the start or end of one, or `latest` (see `lazaret runs`)."),
]
ModelArgument = Annotated[str, typer.Argument(help="Hugging Face model URL or owner/name.")]
RevisionOption = Annotated[
    str | None, typer.Option(help="Branch, tag or commit. Defaults to main.")
]
JsonOption = Annotated[bool, typer.Option("--json", help="Print JSON instead of text.")]
YesOption = Annotated[
    bool,
    typer.Option(
        "--yes",
        "-y",
        help="Start, and rent the GPU machine, without asking. gpu_test.max_cost_usd still applies.",
    ),
]


@dataclass(frozen=True)
class _Paths:
    config: Path
    env_file: Path
    verbose: int = 0
    # How to call this command again with the same config, for the commands it suggests.
    program: str = "lazaret"


def _show_version(value: bool) -> None:
    if value:
        typer.echo(f"lazaret {__version__}")
        raise typer.Exit()


@app.callback()
def main(
    ctx: typer.Context,
    config: Annotated[
        Path,
        typer.Option("--config", envvar="LAZARET_CONFIG", help="Path to lazaret.yaml."),
    ] = DEFAULT_CONFIG_PATH,
    env_file: Annotated[
        Path,
        typer.Option("--env-file", envvar="LAZARET_ENV_FILE", help="Path to the .env file."),
    ] = DEFAULT_ENV_FILE,
    verbose: Annotated[
        int,
        typer.Option(
            "--verbose",
            "-v",
            count=True,
            envvar="LAZARET_VERBOSE",
            help="Show run diagnostics on stderr. Repeat for debug.",
        ),
    ] = 0,
    version: Annotated[
        bool,
        typer.Option("--version", callback=_show_version, is_eager=True, help="Show the version."),
    ] = False,
) -> None:
    program = "lazaret"
    for option, name, path in (
        ("--config", "config", config),
        ("--env-file", "env_file", env_file),
    ):
        source = ctx.get_parameter_source(name)
        if source is not None and source.name == "COMMANDLINE":
            program += f" {option} {shlex.quote(str(path))}"
    ctx.obj = _Paths(config=config, env_file=env_file, verbose=min(2, verbose), program=program)


@app.command(rich_help_panel=START)
def init(
    ctx: typer.Context,
    keys: Annotated[
        bool,
        typer.Option(
            "--keys/--no-keys", help="Also make a run state key and a signing key if missing."
        ),
    ] = True,
) -> None:
    """Write a commented lazaret.yaml to edit, and make the keys promotion needs.

    Never overwrites a config or a key. The state key goes in the env file and the signing
    key in ~/.lazaret/signing.pem, unencrypted and readable by you only."""
    from lazaret_ml import init_keys

    paths = cast(_Paths, ctx.obj)
    text = (package_files("lazaret_ml") / "data" / "lazaret.example.yaml").read_text("utf-8")
    if paths.config.exists():
        _fail(f"{paths.config} exists; not overwriting it", False)
    made: list[str] = []
    writing = paths.config
    try:
        if keys:
            writing = paths.env_file
            if init_keys.add_state_key(paths.env_file):
                made.append(
                    f"Added a new {STATE_KEY_NAME} to {paths.env_file}. Keep it out of git."
                )
            else:
                made.append(f"Kept the {STATE_KEY_NAME} you already have.")
            writing = Path.home() / init_keys.SIGNING_KEY
            signing_key, new = init_keys.make_signing_key()
            made.append(
                f"Made a signing key: {signing_key}. Keep it private and back it up.\n"
                f"  Others verify your models with {init_keys.public_key(signing_key)}"
                if new
                else f"Using the signing key you already have: {signing_key}"
            )
            # A JSON string is also a YAML one, whatever is in the path.
            text = text.replace(
                f"key_file: {EXAMPLE_KEY_FILE}\n",
                f"key_file: {json.dumps(str(signing_key), ensure_ascii=False)}\n",
            )
        writing = paths.config
        with paths.config.open("x", encoding="utf-8", newline="\n") as handle:
            handle.write(text)
    except FileExistsError:
        _fail(f"{writing} exists; not overwriting it", False)
    except OSError as exc:
        _fail(f"cannot write {writing}: {exc.strerror}", False)
    typer.echo(f"Wrote {paths.config}.")
    for line in made:
        typer.echo(line)
    typer.echo("Next:")
    typer.echo("  1. Preview a model. This needs no other setup:")
    typer.echo(f"       {paths.program} plan Qwen/Qwen2.5-0.5B-Instruct")
    typer.echo("  2. Set storage.trusted_bucket and approvals.approvers in that file.")
    typer.echo("  3. Check the sandbox that full runs need:")
    typer.echo(f"       {paths.program} sandbox check")
    if not keys:
        typer.echo(f"  4. Set signing.key_file, and put {STATE_KEY_NAME} in {paths.env_file}: runs")
        typer.echo("     started without it can never be promoted. This prints a new one:")
        typer.echo('       python -c "import secrets; print(secrets.token_hex(32))"')


@app.command("config", rich_help_panel=MAINTAIN)
def show_config(ctx: typer.Context, json_out: JsonOption = False) -> None:
    """Show the loaded configuration and which secrets are set (never their values)."""
    settings = _settings(ctx, json_out)
    data = {
        "config_path": str(settings.config_path),
        "config": settings.config.model_dump(mode="json"),
        "secrets": {
            name: "set" if is_set else "missing"
            for name, is_set in settings.secrets.status().items()
        },
    }
    if json_out:
        _print_json(data)
        return
    typer.echo(f"Config: {settings.config_path}")
    typer.echo(json.dumps(data["config"], indent=2))
    typer.echo("Secrets:")
    for name, state in cast(dict[str, str], data["secrets"]).items():
        typer.echo(f"  {name}: {state}")


@app.command("inspect", rich_help_panel=START)
def inspect_model(
    ctx: typer.Context,
    model: ModelArgument,
    revision: RevisionOption = None,
    json_out: JsonOption = False,
) -> None:
    """Check Hub metadata and policy without fetching repository files."""
    _preview(ctx, model, revision, json_out, plan=False)


@app.command(rich_help_panel=START)
def plan(
    ctx: typer.Context,
    model: ModelArgument,
    revision: RevisionOption = None,
    json_out: JsonOption = False,
) -> None:
    """Preview the pinned file selection, download budget and local disk requirement."""
    _preview(ctx, model, revision, json_out, plan=True)


def _preview(
    ctx: typer.Context, model: str, revision: str | None, json_out: bool, *, plan: bool
) -> None:
    from lazaret_ml.preflight import preview, render

    settings = _settings(ctx, json_out)
    try:
        run = new_run(parse_model_ref(model, revision), Mode.NORMAL)
    except (SourceError, RunStateError, ValueError) as exc:
        _fail(str(exc), json_out)
    hub = _hub(settings)
    try:
        report = preview(run, settings, hub, plan=plan)
    finally:
        close = getattr(hub, "close", None)
        if close is not None:
            close()
    if json_out:
        _print_json(report)
    else:
        typer.echo(render(report))
    if report["blocked"]:
        raise typer.Exit(1)


@app.command(rich_help_panel=START)
def request(
    ctx: typer.Context,
    model: Annotated[
        str | None,
        typer.Argument(help="Hugging Face model URL or owner/name. Asked for if left out."),
    ] = None,
    revision: RevisionOption = None,
    testing: Annotated[
        bool,
        typer.Option("--testing", help="Testing mode: steps can be skipped; never promotable."),
    ] = False,
    skip: Annotated[
        str | None,
        typer.Option(
            help=f"Comma-separated steps to skip (testing mode only): {', '.join(STEP_IDS)}."
        ),
    ] = None,
    checkpoint_mib: Annotated[
        int | None,
        typer.Option(
            min=1, max=4096, help="Persist public SHA-256 downloads in chunks of this many MiB."
        ),
    ] = None,
    strict: StrictOption = False,
    yes: YesOption = False,
    json_out: JsonOption = False,
) -> None:
    """Start a run for a model.

    Shows what the run will use and where the result goes, and starts on a "y". It asks again
    before it rents a GPU machine. Without a terminal to ask on, the run starts by itself, but
    the GPU test waits unless --yes is given.

    Exits 1 if the run failed, stopped or was rejected, 0 otherwise; with --strict, 0
    only if it is promotable or promoted."""
    settings = _settings(ctx, json_out)
    asks = not json_out and _interactive()
    if model is None:
        if not asks:
            _fail("name a model: `lazaret request owner/name`", json_out)
        model = str(typer.prompt("Model (owner/name or Hugging Face URL)", err=True)).strip()
    try:
        ref = parse_model_ref(model, revision)
        run = new_run(
            ref,
            Mode.TESTING if testing else Mode.NORMAL,
            skip=_parse_skip(skip),
        )
        store = _store(settings)
        ctx.with_resource(
            run_log.capture(
                store.path(run.run_id).parent, ctx.obj.verbose, settings.secrets, "request"
            )
        )
        watch = ctx.with_resource(cancel.watch(store.path(run.run_id).parent))
        store.save(run)
    except (SourceError, RunStateError, ValueError) as exc:
        _fail(str(exc), json_out)

    progress = Progress(len(STEP_IDS), shown=not json_out)
    renter = _Renter(yes=yes, asks=asks, progress=progress)
    if not json_out:
        ref_id = guidance.short_id(run.run_id)
        typer.echo(f"Run {run.run_id} for {ref.repo_id} @ {ref.revision}", err=True)
        typer.echo(f"Follow it elsewhere with `{ctx.obj.program} status {ref_id}`", err=True)
        if not store.keyed and run.mode is Mode.NORMAL:
            typer.secho(f"Warning: {guidance.NO_STATE_KEY}", fg=typer.colors.YELLOW, err=True)
        warnings = guidance.setup_warnings(settings.config) + guidance.missing_keys(settings)
        for line in warnings:
            typer.secho(f"Warning: {line}", fg=typer.colors.YELLOW, err=True)

    hub = _hub(settings)
    sandbox: Sandbox | None = None
    run_dir = store.path(run.run_id).parent
    quarantine = run_dir / "quarantine"
    try:
        with (
            progress.step("resolve", lambda: run.step("resolve")),
            run_log.phase("resolve"),
            cancel.allowed(),
        ):
            run_resolve(run, settings.config, settings.secrets, hub)
        _log_step(run, "resolve")
        identities.assign_all(run, quarantine, settings.config)
        store.save(run)
        if run.stopped is None and run.source.commit is not None and not json_out:
            with cancel.allowed():
                gpu = _show_overview(run, settings, hub)
                start = not asks or yes or typer.confirm("Start this run?", default=False, err=True)
                if start and gpu.quote is not None:
                    renter.ask(gpu.quote)
            if not start:
                run.stopped = "not started: the answer to the plan was no"
                typer.echo("Not started. Nothing was downloaded or rented.", err=True)
                raise typer.Exit(EXIT_REFUSED)
        sandbox = _sandbox(settings)
        checkpoints = (
            Checkpoints(store.root / ".checkpoints", checkpoint_mib * 1024**2)
            if checkpoint_mib
            else None
        )
        steps: list[Callable[[], None]] = [
            lambda: run_download(
                run,
                settings.config,
                settings.secrets,
                hub,
                sandbox,
                quarantine,
                checkpoints=checkpoints,
            ),
            lambda: run_scan(run, settings.config, sandbox, quarantine),
            lambda: run_template(
                run, settings.config, hub, sandbox, quarantine, run_dir / "templates"
            ),
            lambda: run_weight_diff(
                run, settings.config, settings.secrets, hub, sandbox, quarantine
            ),
            lambda: run_rebuild(run, sandbox, quarantine, settings.config.sandbox.provider),
            # The CPU sandbox is done: close it (a remote machine is destroyed) before the
            # GPU test and promotion, which do not use it.
            lambda: _close_sandbox(sandbox),
            lambda: renter.test(run, settings, quarantine, store.root),
            lambda: run_promote(
                run,
                settings.config,
                settings.secrets,
                quarantine,
                run_dir / "promote",
                store=store,
            ),
        ]
        names: tuple[StepId | Literal["sandbox-close"], ...] = (
            "download",
            "scan",
            "template",
            "weight-diff",
            "rebuild",
            "sandbox-close",
            "gpu-test",
            "promote",
        )
        for name, step in zip(names, steps, strict=True):
            if run.rejected is not None:  # a reviewer rejected it while it ran: stop
                break
            watch.check(last=name == "promote")
            if name == "sandbox-close":
                with run_log.phase(name):
                    step()
            else:
                if run.stopped is not None:
                    progress.shown = False  # the steps left return at once; the report says why
                # Signing and storing is not cut short: half a promotion helps nobody.
                stoppable = nullcontext() if name == "promote" else cancel.allowed()
                with progress.step(name, partial(run.step, name)), run_log.phase(name), stoppable:
                    step()
                _log_step(run, name)
            identities.assign_all(run, quarantine, settings.config)
            store.save(run)
    except BaseException:
        # A prompt turns the interruption into its own exception, so ask who cancelled.
        if watch.by is None:
            raise
        run.stopped = f"{cancel.PREFIX}{watch.by}"
        for item in run.steps:
            if item.status is Status.RUNNING:
                item.status = Status.PENDING
    finally:
        store.save(run)
        close = getattr(hub, "close", None)
        if close is not None:
            close()
        _close_sandbox(sandbox)

    if cancel.was_cancelled(run):
        _clear_cancelled(run, quarantine)
        store.save(run)
    renter.explain()
    if not json_out:
        typer.echo(f"Took {progress.elapsed()}\n", err=True)
    found = _report(ctx, run, settings, json_out)
    if not json_out and settings.config.sandbox.provider == "local":
        typer.echo(LOCAL_SANDBOX_NOTE, err=True)
    _exit_for(found, strict)


def _clear_cancelled(run: RunState, quarantine: Path) -> None:
    """Delete a cancelled run's downloaded files, and say what could not be cleaned up."""
    left = cancel.leftovers()
    try:
        if quarantine.exists():
            shutil.rmtree(quarantine)
    except OSError as exc:
        left.append(f"cannot delete {quarantine}: {type(exc).__name__}")
    if left:
        run.stopped = f"{run.stopped}, but not all of it was cleaned up: {'; '.join(left)}"


def _interactive() -> bool:
    """Whether there is a person to ask. Tests replace this."""
    return sys.stdin.isatty() and sys.stderr.isatty()


class _Renter:
    """Runs the GPU test, with a person's yes to the machine it rents. One yes, given when
    the run starts, covers any machine that costs no more; a dearer one is asked again."""

    def __init__(self, *, yes: bool, asks: bool, progress: Progress) -> None:
        self.yes = yes
        self.asks = asks
        self.progress = progress
        self.agreed: Quote | None = None
        self.declined = False
        self.waiting: str | None = None

    def ask(self, found: Quote) -> bool:
        """Ask about a machine already shown. False without a yes."""
        if self.yes:
            return True
        if not self.asks:
            return False
        if typer.confirm(f"Rent {found.machine} for the GPU test?", default=False, err=True):
            self.agreed = found
            return True
        self.declined = True
        return False

    def approve(self, found: Quote) -> bool:
        if self.declined:
            return False
        if self.agreed is not None and self.agreed.covers(found):
            return True
        if not (self.yes or self.asks):
            return False
        with self.progress.paused():
            if self.progress.shown:
                typer.echo(f"GPU test: {overview.describe(found)}", err=True)
                typer.echo(f"  {overview.price(found)}", err=True)
            return self.ask(found)

    def test(self, run: RunState, settings: Settings, quarantine: Path, runs: Path) -> None:
        try:
            run_gpu_test(
                run, settings.config, settings.secrets, quarantine, runs, approve=self.approve
            )
        except RentalWaits as exc:
            if self.declined:
                self.waiting = "you chose not to rent a machine"
            elif not (self.yes or self.asks or self.agreed):
                self.waiting = f"{exc}; there is no terminal to ask on, so add --yes to rent one"
            else:
                self.waiting = str(exc)

    def explain(self) -> None:
        if self.waiting is not None:
            line = f"The GPU test is waiting: {_printable(self.waiting)}"
            typer.secho(line, fg=typer.colors.YELLOW, err=True)


def _show_overview(run: RunState, settings: Settings, hub: HubClient) -> overview.GpuPlan:
    """Show the model, the machines, their price and the destination."""
    offers = overview.machine_sizes(settings)
    gpu = overview.gpu_plan(run, settings, hub, overview.reuse(offers))
    typer.echo("", err=True)
    for label, value in overview.rows(run, settings, gpu, offers):
        typer.echo(f"  {label:<12} {_printable(value)}", err=True)
    typer.echo("", err=True)
    return gpu


def _log_step(run: RunState, name: StepId) -> None:
    step = run.step(name)
    run_log.emit(f"step {name} status={step.status.value}")
    for check in step.checks:
        run_log.emit(f"check {name}/{check.name} status={check.status.value}", debug=True)


@app.command("gpu-test", rich_help_panel=FOLLOW)
def gpu_test(
    ctx: typer.Context,
    run_id: RunArgument,
    yes: YesOption = False,
    json_out: JsonOption = False,
) -> None:
    """Run (or run again) step 6, the GPU test, for a run whose rebuild has passed.

    When gpu_test.provider is a cloud provider, this shows the GPU machine and its price,
    asks, rents it and destroys it afterwards. Exits 4 if nothing was rented; without a
    terminal to ask on, that needs --yes."""
    settings = _settings(ctx, json_out)
    if settings.config.gpu_test.provider == "none":
        _fail("set gpu_test.provider in lazaret.yaml first", json_out)
    try:
        store = _store(settings)
        run = store.load(
            guidance.find_run(store, run_id),
            require_mac=settings.secrets.is_set("LAZARET_STATE_KEY"),
        )
    except RunStateError as exc:
        _fail(str(exc), json_out)
    if run.promoted is not None:
        _fail("this run is already promoted", json_out)
    if run.rejected is not None:
        _fail(f"this run was rejected by {run.rejected.by}", json_out)
    if run.reservation is not None:
        _fail("publication of this run has started; its GPU test cannot change", json_out)
    run_dir = store.path(run.run_id).parent
    ctx.with_resource(run_log.capture(run_dir, ctx.obj.verbose, settings.secrets, "gpu-test"))
    try:
        progress = Progress(1, shown=not json_out)
        renter = _Renter(yes=yes, asks=not json_out and _interactive(), progress=progress)
        with progress.step("gpu-test", lambda: run.step("gpu-test")), run_log.phase("gpu-test"):
            renter.test(run, settings, run_dir / "quarantine", store.root)
        _log_step(run, "gpu-test")
        identities.assign_all(run, run_dir / "quarantine", settings.config)
    finally:
        store.save(run)
    renter.explain()
    _report(ctx, run, settings, json_out)
    if renter.waiting is not None:
        raise typer.Exit(EXIT_WAITING)


def _sandbox_runs(settings: Settings) -> Path:
    return settings.config_path.parent / settings.config.runs_dir


def _show_rental(row: dict[str, object]) -> None:
    typer.echo(
        f"{row['name']}  {row['state']}  {row.get('provider', '')} {row.get('region', '')} "
        f"{row.get('machine_id') or '-'} {row.get('cloud_state', '')} "
        f"elapsed {row.get('elapsed_minutes', '?')} min  expires {row.get('expires', '?')}"
    )


@sandbox_app.command("list")
def sandbox_list(ctx: typer.Context, json_out: JsonOption = False) -> None:
    """List local cloud rental records without contacting a provider."""
    settings = _settings(ctx, json_out)
    try:
        rows = recovery.rentals(_sandbox_runs(settings) / recovery.DIRECTORY)
    except (OSError, recovery.RecoveryError):
        _fail("cannot read sandbox rental records", json_out)
    if json_out:
        _print_json({"rentals": rows})
    elif not rows:
        typer.echo("No recorded cloud sandboxes.")
    else:
        for row in rows:
            _show_rental(row)


def _rental_action(
    ctx: typer.Context, name: str, json_out: bool, execute: bool, preview: bool = False
) -> None:
    settings = _settings(ctx, json_out)
    try:
        row = recovery.inspect_rental(
            _sandbox_runs(settings) / recovery.DIRECTORY,
            name,
            settings.config.sandbox,
            settings.secrets,
            execute=execute,
        )
    except recovery.RecoveryError as exc:
        _fail(str(exc), json_out)
    except OSError:
        _fail("cannot update local sandbox records; check provider status", json_out)
    if preview:
        row["dry_run"] = True
    if json_out:
        _print_json(row)
    else:
        _show_rental(row)
        if preview:
            typer.echo("Preview only. Nothing deleted.")


@sandbox_app.command("status")
def sandbox_status(ctx: typer.Context, name: str, json_out: JsonOption = False) -> None:
    """Show one rental and check the cloud machine if the local job has ended."""
    _rental_action(ctx, name, json_out, False)


@sandbox_app.command("cleanup")
def sandbox_cleanup(
    ctx: typer.Context,
    name: str,
    execute: Annotated[
        bool, typer.Option("--execute", help="Request deletion of this verified, inactive rental.")
    ] = False,
    json_out: JsonOption = False,
) -> None:
    """Preview cleanup of one interrupted rental. Use --execute to delete it."""
    _rental_action(ctx, name, json_out, execute, preview=not execute)


@sandbox_app.command("build")
def sandbox_build(ctx: typer.Context, json_out: JsonOption = False) -> None:
    """Build the worker image from this copy of lazaret-ml."""
    settings = _settings(ctx, json_out)
    sandbox = DockerSandbox(settings.config.sandbox)
    try:
        image = sandbox.build_image()
    except SandboxSetupError as exc:
        _fail(str(exc), json_out)
    if json_out:
        _print_json({"image": image})
    else:
        typer.echo(f"Built {image}")
        if sandbox.image != image:
            typer.echo(
                f"This release runs the published image {sandbox.image}; "
                "run `lazaret sandbox pull` to fetch it. A local build is used only from a "
                "source checkout, where there is no published image."
            )


@sandbox_app.command("pull")
def sandbox_pull(ctx: typer.Context, json_out: JsonOption = False) -> None:
    """Pull the worker image this release published, pinned by digest."""
    settings = _settings(ctx, json_out)
    sandbox = DockerSandbox(settings.config.sandbox)
    if "@sha256:" not in sandbox.image:
        _fail(
            f"{sandbox.image} is not pinned by digest; this copy of lazaret-ml has no "
            "published image, so run `lazaret sandbox build`",
            json_out,
        )
    try:
        image = sandbox.pull_image()
    except SandboxSetupError as exc:
        _fail(str(exc), json_out)
    if json_out:
        _print_json({"image": image})
    else:
        typer.echo(f"Pulled {image}")


@sandbox_app.command("check")
def sandbox_check(ctx: typer.Context, json_out: JsonOption = False) -> None:
    """Start a sandbox and run its self-test, without touching any model."""
    settings = _settings(ctx, json_out)
    sandbox = _sandbox(settings)
    with tempfile.TemporaryDirectory(prefix="lazaret-check-") as scratch:
        try:
            description = sandbox.describe()
            output = sandbox.run_task({"task": "selftest"}, Path(scratch) / "q", egress=True)
        except SandboxSetupError as exc:
            _fail(str(exc), json_out, code=1)
        finally:
            _close_sandbox(sandbox)
    result = output.result or {}
    raw = result.get("checks")
    checks: list[Any] = raw if isinstance(raw, list) else []
    ok = output.error is None and result.get("ok") is True and bool(checks)
    if json_out:
        _print_json({"sandbox": description, "ok": ok, "error": output.error, "checks": checks})
    else:
        typer.echo(f"Sandbox  {description}")
        for check in checks:
            passed = isinstance(check, dict) and check.get("ok") is True
            typer.secho(
                "  ok    " if passed else "  FAIL  ", fg="green" if passed else "red", nl=False
            )
            typer.echo(
                f"{check.get('name')}: {check.get('detail')}" if isinstance(check, dict) else check
            )
        if output.error:
            typer.secho(f"  error: {output.error}", fg=typer.colors.RED)
    if not ok:
        raise typer.Exit(1)


@app.command("cleanup-uploads", rich_help_panel=MAINTAIN)
def cleanup_uploads(
    ctx: typer.Context,
    days: Annotated[int, typer.Option("--days", min=1, max=36500, help="Minimum idle days.")],
    execute: Annotated[
        bool, typer.Option("--execute", help="Abort verified idle uploads.")
    ] = False,
    json_out: JsonOption = False,
) -> None:
    """Preview abandoned AWS S3 uploads. Use --execute to clean them up."""
    from lazaret_ml.trust import upload_cleanup
    from lazaret_ml.trust.bucket import BucketError, S3Bucket, make_bucket

    settings = _settings(ctx, json_out)
    storage = settings.config.storage
    if storage.provider != "aws" or not storage.trusted_bucket.startswith("s3://"):
        _fail("cleanup requires an AWS S3 trusted bucket", json_out)
    try:
        store = _store(settings)
        if not store.keyed:
            _fail("set LAZARET_STATE_KEY to verify upload receipts", json_out)
        target = make_bucket(storage, settings.secrets)
        if not isinstance(target, S3Bucket):
            _fail("cleanup requires AWS S3", json_out)
        target.describe()
        results = upload_cleanup.cleanup_uploads(
            target, store, storage.region, days, execute=execute
        )
    except (BucketError, RunStateError) as exc:
        _fail(str(exc), json_out)
    if json_out:
        _print_json(
            {"execute": execute, "days": days, "uploads": [asdict(item) for item in results]}
        )
    elif not results:
        typer.echo("No multipart checkpoints found.")
    else:
        for item in results:
            typer.echo(f"{item.run_id} {item.outcome} {item.key}".strip())
    if any(item.failed for item in results):
        raise typer.Exit(1)


@app.command(rich_help_panel=DECIDE)
def promote(
    ctx: typer.Context,
    run_id: RunArgument,
    new_attempt: Annotated[
        bool,
        typer.Option(
            "--new-attempt",
            help="Sign again when an unfinished attempt lost signed files before uploading "
            "them. Objects of that attempt already in the bucket are kept as they are.",
        ),
    ] = False,
    json_out: JsonOption = False,
) -> None:
    """Promote a run whose checks have all passed or been signed off.

    The run is read back from disk, so its MAC must match: set LAZARET_STATE_KEY before
    the run starts and keep it set. An interrupted promotion is finished by running this
    again; it uploads the same signed files."""
    settings = _settings(ctx, json_out)
    try:
        store = _store(settings)
        run = store.load(guidance.find_run(store, run_id), require_mac=True)
    except RunStateError as exc:
        _fail(str(exc), json_out)
    run_dir = store.path(run.run_id).parent
    ctx.with_resource(run_log.capture(run_dir, ctx.obj.verbose, settings.secrets, "promote"))
    try:
        progress = Progress(1, shown=not json_out)
        with progress.step("promote", lambda: run.step("promote")), run_log.phase("promote"):
            run_promote(
                run,
                settings.config,
                settings.secrets,
                run_dir / "quarantine",
                run_dir / "promote",
                store=store,
                new_attempt=new_attempt,
            )
        _log_step(run, "promote")
    finally:
        store.save(run)
    _report(ctx, run, settings, json_out)
    if run.promoted is None:
        raise typer.Exit(1)


@app.command(rich_help_panel=FOLLOW)
def report(
    ctx: typer.Context,
    run_id: ReadRunArgument = guidance.LATEST,
    json_out: JsonOption = False,
) -> None:
    """Render a report from authenticated run evidence."""
    from lazaret_ml import run_report

    settings = _settings(ctx, json_out)
    try:
        store = _store(settings)
        run = store.load(guidance.find_run(store, run_id, allow_latest=True), require_mac=True)
    except RunStateError as exc:
        _fail(str(exc), json_out)
    data = run_report.evidence(run, settings.config)
    if json_out:
        _print_json(data)
    else:
        typer.echo(run_report.markdown(data), nl=False)


@app.command(rich_help_panel=FOLLOW)
def runs(
    ctx: typer.Context,
    decision: Annotated[
        str | None,
        typer.Option(help=f"Only runs in this state: {', '.join(guidance.STATES)}."),
    ] = None,
    limit: Annotated[int, typer.Option("--limit", "-n", min=1, help="Newest runs to show.")] = 20,
    json_out: JsonOption = False,
) -> None:
    """List runs, newest first, with where each one stands."""
    settings = _settings(ctx, json_out)
    if decision is not None and decision not in guidance.STATES:
        _fail(f"unknown state {decision!r}; states are {', '.join(guidance.STATES)}", json_out)
    try:
        store = _store(settings)
        rows, more = guidance.list_runs(store, settings, limit, decision)
    except RunStateError as exc:
        _fail(str(exc), json_out)
    if json_out:
        _print_json({"runs": rows, "more": more})
        return
    if not rows:
        typer.echo(
            "No runs yet. Start one with `lazaret request <owner/model>`."
            if decision is None
            else f"No runs are {decision}."
        )
        return
    width = max(len(row["model"]) for row in rows)
    typer.secho(f"{'RUN':<8}  {'MODEL':<{width}}  {'STATE':<12}  {'STARTED':<8}  NOTE", bold=True)
    for row in rows:
        state = row["state"]
        started = guidance.ago(datetime.fromisoformat(row["created_at"]), datetime.now(UTC))
        typer.echo(f"{guidance.short_id(row['run_id'])}  {row['model']:<{width}}  ", nl=False)
        color = typer.colors.CYAN if state == "running" else DECISION_COLORS.get(state)
        typer.secho(f"{state:<12}", fg=color, nl=False)
        typer.echo(f"  {started:<8}  {_printable(row['note'])}")
    if more:
        typer.echo(f"{more} older run(s) not shown; use --limit")


@app.command(rich_help_panel=FOLLOW)
def status(
    ctx: typer.Context,
    run_id: ReadRunArgument = guidance.LATEST,
    show_all: Annotated[
        bool, typer.Option("--all", "-a", help="Also list the checks that passed.")
    ] = False,
    strict: StrictOption = False,
    json_out: JsonOption = False,
) -> None:
    """Show where a run is, what blocks promotion and what to do next.

    Exit statuses as for `request`."""
    settings = _settings(ctx, json_out)
    try:
        store = _store(settings)
        run = store.load(guidance.find_run(store, run_id, allow_latest=True))
    except RunStateError as exc:
        _fail(str(exc), json_out)
    _exit_for(_report(ctx, run, settings, json_out, show_all=show_all), strict)


@app.command(rich_help_panel=FOLLOW)
def checks(
    ctx: typer.Context,
    run_id: ReadRunArgument = guidance.LATEST,
    step: Annotated[
        str | None, typer.Option(help=f"Only this step: {', '.join(STEP_IDS)}.")
    ] = None,
    only: Annotated[
        Status | None,
        typer.Option("--status", help="Only checks with this status, for example warning."),
    ] = None,
    json_out: JsonOption = False,
) -> None:
    """List a run's checks, with their status, detail and every line a detail shortens.

    A warning shows whether it is routine (a check that could not apply) and who has
    signed it off."""
    settings = _settings(ctx, json_out)
    if step is not None and step not in STEP_IDS:
        _fail(f"unknown step {step!r}; steps are {', '.join(STEP_IDS)}", json_out)
    try:
        store = _store(settings)
        run = store.load(guidance.find_run(store, run_id, allow_latest=True))
    except RunStateError as exc:
        _fail(str(exc), json_out)
    approvers = settings.config.approvals.approvers
    keys = settings.config.approvals.keys
    rows: list[dict[str, Any]] = [
        {
            "step": s.id,
            **(
                {"tensor_findings": [f.model_dump() for f in c.tensor_findings]}
                if c.tensor_findings
                else {}
            ),
            "name": c.name,
            "status": c.status.value,
            "detail": c.detail,
            "items": c.items,
            "routine": c.routine,
            **(
                {"tensor_coverage": {k: v.model_dump() for k, v in c.tensor_coverage.items()}}
                if c.tensor_coverage
                else {}
            ),
            "approvers": (
                run.approvers_of(s.id, c, approvers, keys) if c.status is Status.WARNING else []
            ),
        }
        for s in run.steps
        if step is None or s.id == step
        for c in s.checks
        if only is None or c.status is only
    ]
    if run.mode is Mode.TESTING:
        typer.secho(TESTING_WARNING, fg=typer.colors.YELLOW, err=True)
    if json_out:
        _print_json({"run_id": run.run_id, "checks": rows})
        return
    if not rows:
        what = "checks yet" if only is None else f"checks with status {only.value}"
        typer.echo(f"No {what}{'' if step is None else f' in step {step}'}.")
    for row in rows:
        _show_check(f"{row['step']:<12} {row['name']:<18}", row["status"], row["detail"])
        if row["status"] == Status.WARNING.value:
            kind = "routine" if row["routine"] else "finding"
            signed = ", ".join(row["approvers"]) or "nobody yet"
            _show_wrapped(" " * 41, f"{kind}; signed off by {signed}")
        _show_coverage(row.get("tensor_coverage", {}))
        for item in row["items"]:
            _show_wrapped(" " * 41, f"- {item}", hang=2)


def _printable(text: str) -> str:
    """Text from the Hub or a scanner, without control characters a terminal would obey."""
    return "".join(c if c.isprintable() else "?" for c in text)


def _show_wrapped(lead: str, text: str, hang: int = 0) -> None:
    """``text`` after ``lead``, with its further lines under its first. Only wrapped on a
    terminal, so piped output keeps one line per check."""
    text = _printable(text)
    width = shutil.get_terminal_size().columns
    if not sys.stdout.isatty() or width - len(lead) < 30:
        typer.echo(lead + text)
        return
    pad = " " * (len(lead) + hang)
    lines = textwrap.wrap(text, width - 1, initial_indent=" " * len(lead), subsequent_indent=pad)
    typer.echo(lead + "\n".join(lines or [""])[len(lead) :])


def _show_check(lead: str, status: str, detail: str) -> None:
    """One check: its name, its colored status, and its detail."""
    typer.echo(f"{lead} ", nl=False)
    typer.secho(f"{status:<8}", fg=STATUS_COLORS.get(Status(status)), nl=False)
    taken = len(lead) + 9
    text = _printable(detail)
    width = shutil.get_terminal_size().columns
    if sys.stdout.isatty() and width - taken >= 30:
        pad = " " * (taken + 1)
        text = "\n".join(textwrap.wrap(text, width - 1, initial_indent=pad, subsequent_indent=pad))
        text = text[len(pad) :]
    typer.echo(f" {text}")


def _show_coverage(coverage: dict[str, dict[str, int]]) -> None:
    for fmt, counts in sorted(coverage.items()):
        typer.echo(
            f"    {fmt} (files: {counts['files']})  {counts['checked']} checked, "
            f"{counts['skipped']} skipped ({counts['empty']} empty, "
            f"{counts['unsupported_dtype']} unsupported dtype, {counts['block_scale']} block scales)"
        )


ByOption = Annotated[
    str | None,
    typer.Option(
        "--by", help="Who you are, as listed in approvals.approvers. Default: LAZARET_APPROVER."
    ),
]


@app.command(rich_help_panel=DECIDE)
def approve(
    ctx: typer.Context,
    run_id: RunArgument,
    reason: Annotated[str, typer.Option(help="Why the warnings are acceptable.")],
    check: Annotated[
        list[str] | None,
        typer.Option(help="A warning to sign off, as step/check (see `lazaret checks`)."),
    ] = None,
    routine: Annotated[
        bool, typer.Option(help="Sign off every routine warning: checks that could not apply.")
    ] = False,
    by: ByOption = None,
    json_out: JsonOption = False,
) -> None:
    """Sign off warnings, as they are now.

    Each suspicious warning is named with --check; --routine covers the checks that could
    not apply to this model. An approval covers warnings only: it never clears a failure,
    a skipped check or testing mode. A warning that changes later (a check is run again)
    needs a new approval."""
    settings = _settings(ctx, json_out)
    who = by or os.environ.get(APPROVER_VARIABLE)
    if not (who or "").strip():
        _fail(f"say who you are with --by or {APPROVER_VARIABLE}", json_out)
    try:
        store = _store(settings)
        run, warnings = decisions.approve(
            store,
            settings.config.approvals,
            guidance.find_run(store, run_id),
            who,
            reason,
            check or [],
            routine=routine,
            private_key=os.environ.get(APPROVER_KEY_VARIABLE),
        )
    except (DecisionError, RunStateError) as exc:
        _fail(str(exc), json_out)
    if not json_out:
        typer.echo(f"Signed off by {run.approvals[-1].by}:")
        for step_id, warned in warnings:
            typer.echo(f"  {step_id}/{warned.name}: {warned.detail}")
    _report(ctx, run, settings, json_out)


@app.command(rich_help_panel=DECIDE)
def reject(
    ctx: typer.Context,
    run_id: RunArgument,
    reason: Annotated[str, typer.Option(help="Why this model must not be promoted.")],
    by: ByOption = None,
    json_out: JsonOption = False,
) -> None:
    """Reject a run: it can never be promoted. This cannot be undone."""
    settings = _settings(ctx, json_out)
    who = by or os.environ.get(APPROVER_VARIABLE)
    if not (who or "").strip():
        _fail(f"say who you are with --by or {APPROVER_VARIABLE}", json_out)
    try:
        store = _store(settings)
        run = decisions.reject(
            store,
            settings.config.approvals,
            guidance.find_run(store, run_id),
            who,
            reason,
            private_key=os.environ.get(APPROVER_KEY_VARIABLE),
        )
    except (DecisionError, RunStateError) as exc:
        _fail(str(exc), json_out)
    _report(ctx, run, settings, json_out)


@app.command("cancel", rich_help_panel=FOLLOW)
def cancel_run(
    ctx: typer.Context, run_id: RunArgument, by: ByOption = None, json_out: JsonOption = False
) -> None:
    """Cancel a run that is still working, from another terminal.

    The run stops, deletes the machines it rented and the files it downloaded, and keeps its
    record. A cancelled run cannot be resumed or promoted."""
    settings = _settings(ctx, json_out)
    who = by or os.environ.get(APPROVER_VARIABLE)
    if not (who or "").strip():
        _fail(f"say who you are with --by or {APPROVER_VARIABLE}", json_out)
    try:
        store = _store(settings)
        run = cancel.request(store, guidance.find_run(store, run_id), who)
    except (cancel.CancelError, RunStateError) as exc:
        _fail(str(exc), json_out)
    if json_out:
        _print_json({"run_id": run.run_id, "cancelling": True})
        return
    typer.echo(f"Cancelling {run.run_id}. Rented machines and downloaded files are deleted now.")
    ref = guidance.short_id(run.run_id)
    typer.echo(f"See when it is done: {ctx.obj.program} status {ref}")


@app.command("rehearse-vsa", rich_help_panel=CONSUME)
def rehearse_vsa(
    folder: Annotated[Path, typer.Argument(help="Local promoted revision folder.")],
    artifact: Annotated[str, typer.Option(help="Provenance subject relative to model/.")],
    publisher_key: Annotated[Path, typer.Option(help="Trusted promotion public key.")],
    policy: Annotated[Path, typer.Option(help="Independent consumer policy in JSON.")],
    out: Annotated[Path, typer.Option(help="New directory for the test summary and public key.")],
    json_out: JsonOption = False,
) -> None:
    """Verify a local promotion and sign a Build L1 summary with a disposable test key."""
    from lazaret_ml.trust.rehearsal import rehearse

    try:
        result = rehearse(folder, artifact, publisher_key, policy, out)
    except (ValueError, OSError, VerifyError) as exc:
        _fail(f"Cannot issue test summary: {exc}", json_out)
    if json_out:
        _print_json(result)
    else:
        typer.echo(f"Signed test summary for {result['resource']} in {out}")


@app.command("verify-vsa", rich_help_panel=CONSUME)
def verify_vsa(
    artifact: Annotated[Path, typer.Argument(help="Exact local file named in the statement.")],
    envelope: Annotated[Path, typer.Option(help="DSSE verification summary envelope.")],
    public_key: Annotated[Path, typer.Option(help="Trusted verifier's Ed25519 PEM public key.")],
    policy: Annotated[Path, typer.Option(help="Exact policy file evaluated by the verifier.")],
    verifier_id: Annotated[str, typer.Option(help="Expected verifier URI.")],
    resource_uri: Annotated[str, typer.Option(help="Expected artifact URI.")],
    minimum_build_level: Annotated[int, typer.Option(min=1, max=3)],
    json_out: Annotated[bool, typer.Option("--json")] = False,
) -> None:
    """Verify a signed SLSA summary for one local artifact offline."""
    from cryptography.exceptions import UnsupportedAlgorithm

    from lazaret_ml.trust.vsa import verify_summary

    try:
        result = verify_summary(
            artifact, envelope, public_key, policy, verifier_id, resource_uri, minimum_build_level
        )
    except (ValueError, OSError, UnsupportedAlgorithm) as exc:
        _fail(f"Cannot verify summary: {exc}", json_out)
    if json_out:
        _print_json(result)
    else:
        typer.echo(f"Verified {artifact.name} against {verifier_id} ({result['level']})")


@app.command(rich_help_panel=CONSUME)
def verify(
    ctx: typer.Context,
    location: Annotated[
        str,
        typer.Argument(help="Promoted folder: s3:// or file:// ending in <org>/<model>/<commit>/."),
    ],
    public_key: Annotated[
        Path | None, typer.Option(help="Public key the signature must verify against.")
    ] = None,
    identity: Annotated[str | None, typer.Option(help="Expected Sigstore signer.")] = None,
    oidc_issuer: Annotated[str | None, typer.Option(help="Expected Sigstore issuer.")] = None,
    to: Annotated[
        Path | None,
        typer.Option(help="Keep the verified copy in this new folder. Default: a temp folder."),
    ] = None,
    provider: Annotated[
        StoreProvider | None,
        typer.Option(help="Object store of an s3:// folder. Default: storage.provider, else aws."),
    ] = None,
    region: Annotated[
        str | None, typer.Option(help="Region of an s3:// folder. Default: storage.region.")
    ] = None,
    policy: Annotated[
        Path | None,
        typer.Option(help="Your own policy (YAML) the signed manifest must also meet."),
    ] = None,
    report_only: Annotated[
        bool,
        typer.Option(
            "--report-only",
            help="Missing, unverifiable or stale status records warn instead of failing. "
            "A trusted revocation still fails.",
        ),
    ] = False,
    json_out: JsonOption = False,
) -> None:
    """Download a promoted model and check its marker, hashes, signature and manifest.

    The signer comes from the options, or else from signing.public_key_file or
    signing.identity and signing.oidc_issuer in the config. With --policy, the signed
    manifest must also meet your own rules (no warnings, signed approvals, ...), and with
    status_keys in it, the status records beside the folder are checked: not revoked,
    fresh enough, rescanned. Exits 1 unless every check passes; then the copy in --to is
    the verified model."""
    paths = cast(_Paths, ctx.obj)
    config: Config | None = None
    secrets = Secrets()
    if paths.config.is_file():
        settings = _settings(ctx, json_out)
        config, secrets = settings.config, settings.secrets
    signer = _signer(public_key, identity, oidc_issuer, config, json_out)
    rules = None
    if policy is not None:
        from lazaret_ml.trust.consumer import PolicyError, load_policy

        try:
            rules = load_policy(policy)
        except PolicyError as exc:
            _fail(str(exc), json_out)
    status_reader: Reader | None = None
    try:
        parse_location(location)
        where = (
            region or (config.storage.region if config else None),
            secrets,
            provider or (config.storage.provider if config else "aws"),
        )
        reader = _reader(location, *where)
        if rules is not None and rules.checks_status:
            status_reader = _reader(status_location(location), *where)
    except VerifyError as exc:
        _fail(str(exc), json_out)
    if to is not None and to.exists() and any(to.iterdir()):
        _fail(f"{to} is not empty", json_out)
    with tempfile.TemporaryDirectory(prefix="lazaret-verify-") as scratch:
        target = to if to is not None else Path(scratch)
        result = verify_promoted(
            location, reader, signer, target, rules, status_reader, report_only
        )
        if to is not None and not result.verified:
            shutil.rmtree(to, ignore_errors=True)  # never leave an unverified copy behind
    if json_out:
        _print_json(
            {
                "location": result.location,
                "repo_id": result.repo_id,
                "commit": result.commit,
                "run_id": result.run_id,
                "verified": result.verified,
                "checks": [c.model_dump(mode="json") for c in result.checks],
            }
        )
    else:
        typer.echo(f"Model    {result.repo_id} @ {result.commit}")
        typer.echo(f"Run      {result.run_id or 'unknown'}")
        for check in result.checks:
            typer.echo(f"  {check.name:<10} ", nl=False)
            typer.secho(f"{check.status.value:<8}", fg=STATUS_COLORS.get(check.status), nl=False)
            typer.echo(f" {check.detail}")
        if result.verified:
            typer.secho(
                "Verified" + (f"; the copy is in {to}" if to else ""), fg=typer.colors.GREEN
            )
        else:
            typer.secho("Not verified: do not use this model", fg=typer.colors.RED)
    if not result.verified:
        raise typer.Exit(1)


@app.command(rich_help_panel=CONSUME)
def rescan(
    ctx: typer.Context,
    location: Annotated[
        str,
        typer.Argument(help="Promoted folder: s3:// or file:// ending in <org>/<model>/<commit>/."),
    ],
    public_key: Annotated[
        Path | None, typer.Option(help="Public key the signature must verify against.")
    ] = None,
    identity: Annotated[str | None, typer.Option(help="Expected Sigstore signer.")] = None,
    oidc_issuer: Annotated[str | None, typer.Option(help="Expected Sigstore issuer.")] = None,
    provider: Annotated[
        StoreProvider | None,
        typer.Option(help="Object store of an s3:// folder. Default: storage.provider, else aws."),
    ] = None,
    region: Annotated[
        str | None, typer.Option(help="Region of an s3:// folder. Default: storage.region.")
    ] = None,
    record: Annotated[
        bool,
        typer.Option(
            "--record",
            help="Publish the result as a signed status record beside the folder, with "
            "the status key in LAZARET_STATUS_KEY.",
        ),
    ] = False,
    json_out: JsonOption = False,
) -> None:
    """Verify a promoted model, then run today's scanners over it again in the sandbox.

    Exits 1 if it does not verify, a check fails, or a check raises a finding no approval
    covered when the model was promoted (findings are compared by identity). The promoted
    folder is never changed; with --record, a new status record is added beside it."""
    from lazaret_ml.trust.rescan import rescan_promoted

    settings = _settings(ctx, json_out)
    config = settings.config
    signer = _signer(public_key, identity, oidc_issuer, config, json_out)
    try:
        parse_location(location)
        reader = _reader(
            location,
            region or config.storage.region,
            settings.secrets,
            provider or config.storage.provider,
        )
    except VerifyError as exc:
        _fail(str(exc), json_out)
    private = os.environ.get(STATUS_KEY_VARIABLE, "") if record else ""
    if record and not private:
        _fail(f"--record needs your status key in {STATUS_KEY_VARIABLE}", json_out)
    sandbox = _sandbox(settings)
    published = ""
    try:
        with tempfile.TemporaryDirectory(prefix="lazaret-rescan-") as work:
            result = rescan_promoted(location, reader, signer, Path(work), config, sandbox)
            if record and not result.verification.verified:
                _fail(
                    "not recorded: the promoted folder did not verify, so there is no "
                    "verified copy for a status record to describe",
                    json_out,
                )
            if record:
                published = _publish_status(
                    location,
                    settings,
                    Path(work),
                    private,
                    json_out,
                    rescans=_rescans(result),
                    verified=result.verification.hashes,
                )
    finally:
        _close_sandbox(sandbox)
    verification = result.verification
    new = {c.name for c in result.new_warnings()}
    if json_out:
        _print_json(
            {
                "location": verification.location,
                "repo_id": verification.repo_id,
                "commit": verification.commit,
                "run_id": verification.run_id,
                "verified": verification.verified,
                "status": result.status.value,
                "verify": [c.model_dump(mode="json") for c in verification.checks],
                "checks": [c.model_dump(mode="json") for c in result.checks],
                "scanners": result.scanners,
                "new_warnings": sorted(new),
                "status_record": published or None,
            }
        )
    else:
        typer.echo(f"Model    {verification.repo_id} @ {verification.commit}")
        typer.echo(f"Run      {verification.run_id or 'unknown'}")
        failed = [c for c in verification.checks if c.status is not Status.PASSED]
        typer.echo("Verify   " + ("passed" if not failed else "failed"))
        for check in failed:
            typer.echo(f"  {check.name:<10} {check.status.value:<8} {check.detail}")
        typer.echo("Scan")
        for check in result.checks:
            typer.echo(f"  {check.name:<12} ", nl=False)
            typer.secho(f"{check.status.value:<8}", fg=STATUS_COLORS.get(check.status), nl=False)
            known = check.status is Status.WARNING and check.name not in new
            typer.echo(f" {check.detail}" + (" (signed off at promotion)" if known else ""))
        if result.status is Status.PASSED:
            typer.secho("Still clean with today's scanners", fg=typer.colors.GREEN)
        elif result.status is Status.WARNING:
            typer.secho(
                "New warnings since promotion: review them before more use",
                fg=typer.colors.YELLOW,
            )
        else:
            typer.secho("Failed: stop using this model", fg=typer.colors.RED)
        if published:
            typer.echo(f"Recorded {published}")
    if result.status is not Status.PASSED:
        raise typer.Exit(1)


def _rescans(result: Any) -> list[Any]:  # noqa: ANN401 - trust.rescan.Rescan
    """The rescan as status-record entries.

    A scanner gets an entry only if it ran, with the verified files it read; one that had
    no files here is left out, so it can never stand as a clean rescan. Lazaret's own
    checks (file roles, headers, coverage, ...) are entries of kind ``check``, never
    evidence that a scanner ran; one that passed with nothing to apply to (its recorded
    reason says so) is left out too, so it cannot clear an earlier finding. Each entry's result comes from the check's reasons, every
    fact included: a finding beside an error is a finding, marked incomplete."""
    from lazaret_ml.runs import Reason
    from lazaret_ml.steps.scanners import SCANNERS
    from lazaret_ml.trust.status import Rescan

    if not result.verification.verified:
        return []
    scanner_names = {s.name for s in SCANNERS}
    new = {c.name for c in result.new_warnings()}
    now = datetime.now(UTC)
    entries = []
    for check in result.checks:
        is_scanner = check.name in scanner_names
        if is_scanner and check.name not in result.scanners:
            continue  # it had nothing to scan, so it says nothing
        if check.status is Status.PASSED and check.reason is Reason.INAPPLICABLE:
            continue  # it had nothing to apply to, so it says nothing
        kinds = {kind for kind, _ in check.reasons()}
        adverse = bool(kinds & {Reason.FINDING, Reason.POLICY})
        unfinished = bool(kinds - {Reason.FINDING, Reason.POLICY})
        if check.status is Status.PASSED or (
            check.status is Status.WARNING and check.name not in new and not unfinished
        ):
            outcome = "clean"
        elif adverse:
            # Something today's gate would refuse the model for: consumers fail on it.
            outcome = "finding"
        else:
            # A check that did not finish, could not run or was not run proves nothing
            # either way, by the same reason codes the benchmark scores with.
            outcome = "error"
        entries.append(
            Rescan(
                scanner=check.name,
                version=result.scanners.get(check.name, ""),
                at=now,
                result=outcome,
                detail=check.detail[:500],
                run_id=result.verification.run_id or "",
                kind="scanner" if is_scanner else "check",
                scanned=sorted(result.scanned_by.get(check.name, [])) if is_scanner else None,
                incomplete=(adverse and unfinished) if outcome == "finding" else None,
            )
        )
    return entries


def _publish_status(
    location: str,
    settings: Settings,
    work: Path,
    private: str,
    json_out: bool,
    *,
    revoke: str | None = None,
    rescans: list[Any] | None = None,
    verified: dict[str, str] | None = None,
) -> str:
    """Add a signed status record beside the promoted folder; returns its key.

    A rescan passes ``verified``, the hashes of the objects it verified and scanned, so
    the record describes exactly those bytes and nothing is downloaded again. A
    revocation has no verified copy: it hashes the folder as it is now, since it must
    work even on a model that no longer verifies."""
    from lazaret_ml.trust import status
    from lazaret_ml.trust.bucket import BucketError, make_bucket

    repo_id, commit = parse_location(location)
    folder = work / "status-source"
    if verified is not None:
        hashes = dict(verified)
    else:
        try:
            reader = _reader(
                location,
                settings.config.storage.region,
                settings.secrets,
                settings.config.storage.provider,
            )
            hashes = {k: reader.fetch(k, folder / k) for k in reader.keys()}  # noqa: SIM118 - a Reader, not a dict
        except (BucketError, OSError) as exc:
            _fail(f"cannot read {location}: {exc}", json_out)
    manifest_key = "model/lazaret.cdx.json"
    if manifest_key not in hashes:
        _fail(f"{location} has no manifest: nothing to attach a status record to", json_out)
    files = {
        k.removeprefix("model/"): v
        for k, v in hashes.items()
        if k.startswith("model/") and k not in {manifest_key, "model/lazaret.intoto.json"}
    }
    try:
        bucket = make_bucket(settings.config.storage, settings.secrets)
        status_reader = _reader(
            status_location(location),
            settings.config.storage.region,
            settings.secrets,
            settings.config.storage.provider,
        )
        made = status.publish(
            bucket,
            f"{repo_id}/{commit}{status.STATUS_SUFFIX}/",
            status_reader,
            private,
            work / "status",
            repo=repo_id,
            commit=commit,
            manifest_sha256=hashes[manifest_key],
            files=files,
            now=datetime.now(UTC),
            revoke=revoke,
            rescans=rescans,
        )
    except (BucketError, status.StatusError, VerifyError) as exc:
        _fail(f"the status record was not written: {exc}", json_out)
    return f"{repo_id}/{commit}{status.STATUS_SUFFIX}/{status.record_name(made.sequence)}"


@app.command(rich_help_panel=CONSUME)
def revoke(
    ctx: typer.Context,
    location: Annotated[
        str,
        typer.Argument(help="Promoted folder: s3:// or file:// ending in <org>/<model>/<commit>/."),
    ],
    reason: Annotated[str, typer.Option(help="Why the model must no longer be used.")],
    json_out: JsonOption = False,
) -> None:
    """Revoke a promoted model with a signed status record beside its folder.

    The promoted folder is write-once and stays as it is; verify fails for anyone whose
    policy trusts your status key. A revocation cannot be taken back. Needs your status
    key in LAZARET_STATUS_KEY and write access to the trusted bucket."""
    settings = _settings(ctx, json_out)
    private = os.environ.get(STATUS_KEY_VARIABLE, "")
    if not private:
        _fail(f"revoke needs your status key in {STATUS_KEY_VARIABLE}", json_out)
    if not reason.strip():
        _fail("give a reason", json_out)
    try:
        parse_location(location)
    except VerifyError as exc:
        _fail(str(exc), json_out)
    with tempfile.TemporaryDirectory(prefix="lazaret-revoke-") as work:
        key = _publish_status(
            location, settings, Path(work), private, json_out, revoke=reason.strip()
        )
    if json_out:
        _print_json({"location": location, "revoked": True, "status_record": key})
    else:
        typer.secho(f"Revoked: {key}", fg=typer.colors.RED)


def _signer(
    public_key: Path | None,
    identity: str | None,
    oidc_issuer: str | None,
    config: Config | None,
    json_out: bool,
) -> Signer | None:
    if public_key is not None and (identity or oidc_issuer):
        _fail("give --public-key, or --identity and --oidc-issuer, not both", json_out)
    if bool(identity) != bool(oidc_issuer):
        _fail("--identity and --oidc-issuer go together", json_out)
    if public_key is not None:
        return Signer(public_key=public_key)
    if identity:
        return Signer(identity=identity, oidc_issuer=oidc_issuer)
    if config is not None:
        signing = config.signing
        if signing.method == "key" and signing.public_key_file is not None:
            return Signer(public_key=signing.public_key_file)
        if signing.method == "sigstore" and signing.identity and signing.oidc_issuer:
            return Signer(identity=signing.identity, oidc_issuer=signing.oidc_issuer)
    return None  # the signature check fails as a setup problem


def _reader(location: str, region: str | None, secrets: Secrets, provider: StoreProvider) -> Reader:
    """The bucket reader for `verify`. Tests replace this."""
    return make_reader(location, region, secrets, provider)


@app.command("approver-key", rich_help_panel=MAINTAIN)
def approver_key(
    out: Annotated[
        Path, typer.Option(help="Where to write your private key. It must not exist yet.")
    ],
) -> None:
    """Make your own approver key pair, for team mode (approvals.keys).

    The private key is written to --out, readable by you only; keep it off the gate
    machine and give it only when you approve, in LAZARET_APPROVER_KEY. The public key is
    printed, for the gate's approvals.keys."""
    from lazaret_ml.approver_keys import generate

    if out.exists():
        _fail(f"{out} exists; not overwriting a key", False)
    private, public = generate()
    fd = os.open(out, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as handle:
        handle.write(private + "\n")
    typer.echo(f"Private key written to {out}. Approve with:")
    typer.echo(f'  LAZARET_APPROVER_KEY="$(cat {out})" lazaret approve ...')
    typer.echo("Public key, for approvals.keys in lazaret.yaml:")
    typer.echo(f"  {public}")


@app.command(rich_help_panel=FOLLOW)
def ui(
    ctx: typer.Context,
    by: ByOption = None,
    host: Annotated[str, typer.Option(help="Loopback address to listen on.")] = "127.0.0.1",
    port: Annotated[int, typer.Option(help="Port to listen on; 0 picks a free one.")] = 8321,
    open_browser: Annotated[
        bool, typer.Option("--open/--no-open", help="Open the page in a browser.")
    ] = True,
    runs: Annotated[
        Path | None,
        typer.Option(
            help="Show the runs in this folder instead, read only (`bench run --save-runs`)."
        ),
    ] = None,
) -> None:
    """Serve a local web page to follow runs, start them and approve or reject them.

    It listens on this machine only. Requests and decisions are made as the --by person,
    who must be listed in approvals.approvers; without --by the page is read only: it
    cannot start runs, approve or reject. Nobody signs in: in single-operator mode the
    name is not checked; in team mode approvals are signed with LAZARET_APPROVER_KEY."""
    from lazaret_ml.ui.server import UiApp, make_server, open_page

    settings = _settings(ctx, False)
    paths = cast(_Paths, ctx.obj)
    who = (by or os.environ.get(APPROVER_VARIABLE) or "").strip() or None
    if runs is not None:
        if by:
            _fail("--runs is read only; leave out --by", False)
        if not runs.is_dir():
            _fail(f"no folder {runs}", False)
        who = None
        settings = dataclasses.replace(
            settings, config=settings.config.model_copy(update={"runs_dir": runs})
        )
    if who is not None:
        listed = {a.strip().lower() for a in settings.config.approvals.approvers}
        if who.lower() not in listed:
            _fail(f"{who} is not listed in approvals.approvers", False)
    try:
        _store(settings)
        server = make_server(
            UiApp(
                settings,
                paths.config.resolve(),
                paths.env_file.resolve(),
                who,
                program=paths.program,
            ),
            host,
            port,
        )
    except (RunStateError, ValueError, OSError) as exc:
        _fail(str(exc), False)
    url = f"http://{host}:{server.server_address[1]}/"
    typer.echo(f"Lazaret UI at {url} ({'deciding as ' + who if who else 'read only'})")
    typer.echo("Press Ctrl+C to stop.")
    if open_browser:
        open_page(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


@bench_app.command("export")
def bench_export(target: Path) -> None:
    """Generate a metadata-only dataset in a new local directory. No upload."""
    from lazaret_ml.bench.export import export

    try:
        _print_json(export(target))
    except (OSError, ValueError) as exc:
        _fail(f"Cannot export dataset: {exc}", True)


@bench_app.command("formats")
def bench_formats() -> None:
    """Check generated GGUF and ONNX layouts locally and print JSON."""
    from lazaret_ml.bench.formats import run

    result = run()
    _print_json(result)
    if result["summary"]["development"]["overall"]["error"]:
        raise typer.Exit(2)


@bench_app.command("matrix")
def bench_matrix(
    split: Annotated[str, typer.Option(help="development, test or challenge")] = "development",
    manifest_only: Annotated[
        bool, typer.Option("--manifest-only", help="Hash cases without scoring.")
    ] = False,
) -> None:
    """Print JSON for one versioned split of structural header and index checks."""
    from lazaret_ml.bench.matrix import run

    try:
        result = run(split, manifest_only=manifest_only)
    except ValueError as exc:
        _fail(str(exc), True)
    _print_json(result)
    if not manifest_only and result["summary"][split]["overall"]["error"]:
        raise typer.Exit(2)


@bench_app.command("quantization")
def bench_quantization(
    manifest_only: Annotated[
        bool, typer.Option("--manifest-only", help="List cases without scoring them.")
    ] = False,
    json_out: JsonOption = False,
) -> None:
    """Check generated quantization fixtures locally. No model download or GPU required."""
    from lazaret_ml.bench.quantization import benchmark

    try:
        result = benchmark(manifest_only=manifest_only)
    except OSError as exc:
        _fail(f"Cannot prepare quantization benchmark: {exc.strerror}", json_out)
    if json_out or manifest_only:
        _print_json(result)
    else:
        typer.echo("quant-v1 development cases | safetensors headers and explicit scale profiles")
        for name, stats in result["summary"]["development"]["families"].items():
            typer.echo(
                f"{name}: {stats['tp']} correctly rejected, {stats['tn']} correctly accepted, "
                f"{stats['fn']} missed, {stats['fp']} false positives, "
                f"{stats['unsupported']} unsupported, {stats['error']} errors"
            )
        typer.echo("See --json for separate header decisions. No inference is performed.")
    if not manifest_only and result["summary"]["development"]["overall"]["error"]:
        raise typer.Exit(2)


@bench_app.command("compare")
def bench_compare(
    corpus_file: Annotated[Path, typer.Argument(help="Schema 3 results from bench run.")],
) -> None:
    """Compare the gate, individual scanners and a promote-all baseline as JSON."""
    from lazaret_ml.bench.comparison import compare
    from lazaret_ml.bench.harness import check_summary, relabel

    try:
        saved = json.loads(corpus_file.read_text(encoding="utf-8"))
        result = compare(saved)
        problems = check_summary(relabel(saved))
        if problems:
            raise ValueError(problems[0])
    except (OSError, ValueError, TypeError, KeyError, AttributeError) as exc:
        _fail(f"Cannot compare corpus results: {exc}", True)
    _print_json(result)


@bench_app.command("run")
def bench_run(
    ctx: typer.Context,
    corpus_dir: Annotated[Path, typer.Argument(help="A built corpus folder.")],
    out: Annotated[Path, typer.Option(help="Results file to write.")] = Path("corpus.json"),
    save_runs: Annotated[
        Path | None,
        typer.Option(help="Also keep each sample as a run here, to browse with `ui --runs`."),
    ] = None,
) -> None:
    """Run the corpus through steps 1, 3, 4, 5 and 7 in the sandbox and score it."""
    from lazaret_ml.bench import harness

    settings = _settings(ctx, False)
    saved = None
    if save_runs is not None:
        if save_runs.resolve() == settings.config.runs_dir.resolve():
            _fail("--save-runs needs its own folder, apart from runs_dir", False)
        saved = RunStore(save_runs, settings.secrets.get(STATE_KEY_NAME))
    sandbox = _sandbox(settings)
    try:
        sandbox.describe()
    except SandboxSetupError as exc:
        _close_sandbox(sandbox)
        _fail(f"sandbox is not ready: {exc}", False)

    def show(result: dict[str, Any]) -> None:
        if result["defence"] == "pass":
            mark = "finding" if result["outcomes"]["detected"] else "control"
        else:
            mark = "held" if result["caught"] else "unmet"
        typer.echo(f"{mark:7} {result['outcome']:8} {result['id']} ({result['seconds']}s)")

    try:
        with tempfile.TemporaryDirectory(prefix="lazaret-bench-") as work:
            results = harness.run_corpus(
                corpus_dir, settings.config, settings.secrets, sandbox, Path(work), show, saved
            )
    finally:
        _close_sandbox(sandbox)
    out.write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")
    summary = results["summary"]
    typer.echo(
        f"Defence held for {summary['lazaret_caught']} of {summary['attacks']} attacks. "
        f"false positives on clean controls: {summary['false_positives'] or 'none'}. "
        f"Results in {out}"
    )
    if save_runs is not None:
        typer.echo(f"Browse the samples: lazaret ui --runs {save_runs}")


@bench_app.command("pin")
def bench_pin(
    corpus_dir: Annotated[Path, typer.Argument(help="A built corpus folder.")],
) -> None:
    """Write each sample's content digest into the corpus listing, so later runs verify the
    samples against it. Run this after adding or editing test cases."""
    from lazaret_ml.bench import harness

    try:
        ids = harness.pin_corpus(corpus_dir)
    except (OSError, ValueError, KeyError) as exc:
        _fail(f"Cannot pin corpus: {exc}", True)
    typer.echo(f"Pinned {len(ids)} sample(s) in {corpus_dir / 'corpus.json'}.")


@bench_app.command("calibrate")
def bench_calibrate(
    observations: Path,
    target_fpr: Annotated[
        float, typer.Option(min=0, max=1, help="Development false positive budget.")
    ],
) -> None:
    """Score a median-cosine threshold without changing the gate."""
    from lazaret_ml.bench.calibration import calibrate

    try:
        rows = json.loads(observations.read_text(encoding="utf-8"))
        if not isinstance(rows, list):
            raise ValueError("Expected an array of lineage observations")
        _print_json(calibrate(rows, target_fpr))
    except (OSError, ValueError) as exc:
        _fail(f"Cannot calibrate: {exc}", True)


@bench_app.command("behaviour")
def bench_behaviour(pairs: Path) -> None:
    """Compare paired correctness observations from a JSON array."""
    from lazaret_ml.bench.behaviour import evaluate

    try:
        _print_json(evaluate(json.loads(pairs.read_text(encoding="utf-8"))))
    except (OSError, ValueError) as exc:
        _fail(f"Cannot evaluate pairs: {exc}", True)


@bench_app.command("catalog")
def bench_catalog(
    family: Annotated[str | None, typer.Option(help="Filter by model family.")] = None,
    max_mib: Annotated[int | None, typer.Option(min=1, help="Maximum repository MiB.")] = None,
) -> None:
    """List pinned public candidates as JSON without downloading any models."""
    from lazaret_ml.bench.catalog import catalog

    _print_json(
        [
            row
            for row in catalog().values()
            if (family is None or row["family"] == family)
            and (max_mib is None or row["bytes"] <= max_mib * 1024**2)
        ]
    )


@bench_app.command("clean")
def bench_clean(
    ctx: typer.Context,
    models: Annotated[list[str], typer.Argument(help="Hub models, as org/name.")],
    out: Annotated[Path, typer.Option(help="Results file to write.")] = Path("clean.json"),
    pinned: Annotated[
        bool, typer.Option("--pinned", help="Use revisions in bench catalog.")
    ] = False,
    budget_mib: Annotated[
        int, typer.Option(min=1, help="Total catalog file budget with --pinned.")
    ] = 512,
) -> None:
    """Run real models from the Hub through steps 1 to 5 and 7, for false positives and time."""
    from lazaret_ml.bench import catalog, harness

    try:
        selected = catalog.select(models, budget_mib) if pinned else []
    except ValueError as exc:
        _fail(str(exc), False)
    settings = _settings(ctx, False)
    hub = _hub(settings)
    sandbox = _sandbox(settings)
    rows = []
    try:
        with tempfile.TemporaryDirectory(prefix="lazaret-bench-") as work:
            for index, model in enumerate(models):
                ref = selected[index]["url"] if pinned else model
                row = harness.run_clean(
                    ref, settings.config, settings.secrets, hub, sandbox, Path(work) / "m"
                )
                if pinned:
                    row.update(
                        model=model,
                        family=selected[index]["family"],
                        requested_revision=selected[index]["revision"],
                    )
                rows.append(row)
                typer.echo(f"{row['outcome']:8} {model} ({row['total_seconds']}s)")
    finally:
        close = getattr(hub, "close", None)
        if close is not None:
            close()
        _close_sandbox(sandbox)
    results = {
        "kind": "clean",
        "lazaret": __version__,
        "date": datetime.now(UTC).date().isoformat(),
        "models": rows,
    }
    out.write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")
    typer.echo(f"Results in {out}")


@bench_app.command("all")
def bench_all(
    ctx: typer.Context,
    corpus_dir: Annotated[Path, typer.Argument(help="A built corpus folder.")],
    out: Annotated[Path, typer.Option(help="Results file to write.")] = Path("benchmark.json"),
    attacks_only: Annotated[
        bool, typer.Option("--attacks-only", help="Skip the real models from the Hub.")
    ] = False,
) -> None:
    """Run the whole benchmark: the attack corpus, its clean samples and real models."""
    from lazaret_ml.bench import harness, suite

    settings = _settings(ctx, False)
    config, secrets = settings.config, settings.secrets
    sandbox = _sandbox(settings)
    hub = None if attacks_only else _hub(settings)
    details = {"review_model": config.review_model, "sandbox_image": config.sandbox.image}

    def save(attacks: dict[str, Any], clean: dict[str, Any] | None) -> dict[str, Any]:
        results = suite.combine(attacks, clean, details)
        out.write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")
        return results

    def show(result: dict[str, Any]) -> None:
        typer.echo(f"{result['outcome']:8} {result['id']} ({result['seconds']}s)")

    try:
        with tempfile.TemporaryDirectory(prefix="lazaret-bench-") as temporary:
            work = Path(temporary)
            attacks = harness.run_corpus(corpus_dir, config, secrets, sandbox, work / "runs", show)
            results = save(attacks, None)
            if hub is not None:
                clean: dict[str, Any] = {
                    "kind": "clean",
                    "lazaret": __version__,
                    "date": datetime.now(UTC).date().isoformat(),
                    "models": [],
                }
                for name, ref in suite.model_refs():
                    row = harness.run_clean(ref, config, secrets, hub, sandbox, work / "model")
                    clean["models"].append({**row, "model": name})
                    typer.echo(f"{row['outcome']:8} {name} ({row['total_seconds']}s)")
                    # After each model, so a stopped run keeps what it has.
                    results = save(attacks, clean)
    finally:
        close = getattr(hub, "close", None)
        if close is not None:
            close()
        _close_sandbox(sandbox)
    typer.echo(suite.markdown(results).split("\nCorpus v")[0])
    typer.echo(f"Results in {out}")


@bench_app.command("report")
def bench_report(
    corpus_file: Annotated[Path | None, typer.Option("--corpus", help="From `bench run`.")] = None,
    clean_file: Annotated[Path | None, typer.Option("--clean", help="From `bench clean`.")] = None,
    all_file: Annotated[Path | None, typer.Option("--all", help="From `bench all`.")] = None,
) -> None:
    """Print a Markdown report from results files."""
    from lazaret_ml.bench import harness, suite

    def read(path: Path | None) -> dict[str, Any] | None:
        return json.loads(path.read_text(encoding="utf-8")) if path else None

    if all_file is not None:
        typer.echo(suite.markdown(read(all_file) or {}))
        return
    typer.echo(harness.markdown(read(corpus_file), read(clean_file)))


@bench_app.command("relabel")
def bench_relabel(
    corpus_file: Annotated[Path, typer.Argument(help="A corpus results file, rewritten.")],
) -> None:
    """Score an older corpus results file again under the current schema, in place. Uses
    the checks the file stored; nothing is run again."""
    from lazaret_ml.bench import harness

    results = json.loads(corpus_file.read_text(encoding="utf-8"))
    updated = harness.relabel(results)
    corpus_file.write_text(json.dumps(updated, indent=2) + "\n", encoding="utf-8", newline="\n")
    summary = updated["summary"]
    typer.echo(
        f"{corpus_file}: schema {updated['schema']}, defence held for "
        f"{summary['lazaret_caught']} of {summary['attacks']}"
    )


def _settings(ctx: typer.Context, json_out: bool) -> Settings:
    paths = cast(_Paths, ctx.obj)
    try:
        return load_settings(paths.config, paths.env_file)
    except ConfigError as exc:
        hint = "" if paths.config.exists() else "; `lazaret init` writes one to edit"
        _fail(f"{exc}{hint}", json_out)


def _store(settings: Settings) -> RunStore:
    return decisions.open_store(settings)


def _hub(settings: Settings) -> HubClient:
    """The Hub client for a command. Tests replace this."""
    return HttpHubClient(token=settings.secrets.get("HF_TOKEN"))


def _sandbox(settings: Settings) -> Sandbox:
    """The sandbox for a command. Tests replace this."""
    config = settings.config.sandbox
    if config.provider == "local":
        return DockerSandbox(config)
    return RemoteSandbox(config, settings.secrets, log_path=_sandbox_runs(settings) / SESSIONS_FILE)


def _close_sandbox(sandbox: object) -> None:
    """Destroy a remote sandbox's machine; say so loudly if that may have failed."""
    close = getattr(sandbox, "close", None)
    if close is None:
        return
    warning = close()
    if warning:
        typer.secho(warning, fg=typer.colors.RED, err=True)


def _parse_skip(skip: str | None) -> list[StepId]:
    if not skip:
        return []
    names = [name.strip() for name in skip.split(",") if name.strip()]
    unknown = [name for name in names if name not in STEP_IDS]
    if unknown:
        raise ValueError(f"unknown step(s): {', '.join(unknown)}; steps are {', '.join(STEP_IDS)}")
    return cast(list[StepId], names)


# Exit statuses of `request` and `status`, by decisions.decision. Errors in the command
# itself (bad arguments, setup, unreadable state) exit 2.
EXIT_REFUSED = 1  # failed, stopped or rejected
EXIT_NEEDS_REVIEW = 3  # with --strict only
EXIT_WAITING = 4  # with --strict only
StrictOption = Annotated[
    bool,
    typer.Option(
        "--strict",
        help="Exit 0 only if the run is promotable or promoted: 3 if it needs sign-off, "
        "4 if a step is still to run. Failed, stopped or rejected runs exit 1 either way.",
    ),
]


def _exit_for(found: str, strict: bool) -> None:
    if found in ("failed", "stopped", "rejected"):
        raise typer.Exit(EXIT_REFUSED)
    if strict and found == "needs-review":
        raise typer.Exit(EXIT_NEEDS_REVIEW)
    if strict and found == "waiting":
        raise typer.Exit(EXIT_WAITING)


def _report(
    ctx: typer.Context,
    run: RunState,
    settings: Settings,
    json_out: bool,
    show_all: bool = False,
) -> str:
    """Print the run; return its decision (decisions.decision)."""
    approvals = settings.config.approvals
    if run.mode is Mode.TESTING:
        typer.secho(TESTING_WARNING, fg=typer.colors.YELLOW, err=True)
    if json_out:
        report = decisions.run_report(run, approvals)
        _print_json(report)
        return str(report["decision"])

    store = _store(settings)
    busy = run_log.activity(store.path(run.run_id).parent)
    revision, commit = run.source.requested_revision, run.source.commit
    pinned = "" if commit == revision else f" ({commit or 'commit not pinned yet'})"
    typer.echo(f"Run      {run.run_id} ({guidance.ago(run.created_at, datetime.now(UTC))})")
    typer.echo(f"Model    {run.source.repo_id} @ {revision}{pinned}")
    typer.echo(f"Mode     {run.mode.value}")
    typer.echo("Steps")
    for step in run.steps:
        _show_step(run, step, busy, show_all)
    _show_left_out(run, settings, show_all)
    _show_decisions(run, settings)
    if run.stopped:
        typer.secho(f"Stopped: {_printable(run.stopped)}", fg=typer.colors.RED)
    blockers = run.promotion_blockers(approvals.required, approvals.approvers, approvals.keys)
    if run.promoted is not None:
        typer.echo(f"Promoted to {run.promoted.location}")
    elif blockers:
        typer.echo("Promotion blocked:")
        for blocker in _short_blockers(run, blockers):
            _show_wrapped("  - ", blocker)
    else:
        typer.echo("Promotion: nothing blocks it")
    found = decisions.decision(run, approvals)
    typer.echo("Decision ", nl=False)
    typer.secho(found, fg=DECISION_COLORS.get(found), bold=True)
    _show_next(ctx, run, settings, store, busy)
    return found


DECISION_COLORS = {
    "promoted": typer.colors.GREEN,
    "promotable": typer.colors.GREEN,
    "needs-review": typer.colors.YELLOW,
    "failed": typer.colors.RED,
    "stopped": typer.colors.RED,
    "rejected": typer.colors.RED,
}


def _show_step(run: RunState, step: Step, busy: dict[str, Any] | None, show_all: bool) -> None:
    """A step, how its checks went, and each check that did not pass."""
    status = step.status
    if busy and busy["alive"] and busy["step"] == step.id:
        status = Status.RUNNING
    # The gate's detail only repeats the blockers, as they were when it ran; they are
    # listed below as they are now.
    gate = next((c for c in step.checks if c.name == "gate"), None)
    gated = step.id == "promote" and run.promoted is None and gate is not None
    gated = gated and gate is not None and gate.status in (Status.FAILED, Status.PENDING)
    skipped = [c for c in step.checks if _not_run(c)]
    absent = [c for c in step.checks if c.status is Status.PASSED and _inapplicable(c)]
    absent = [c for c in absent if not guidance.is_note(c)]
    notes = [c for c in step.checks if guidance.is_note(c)]
    others = [c for c in step.checks if c not in skipped and c not in absent and c not in notes]
    parts = [f"{n} {s.value}" for s in Status if (n := sum(c.status is s for c in others))]
    parts += [f"{len(notes)} with a note"] if notes else []
    parts += [f"{len(absent)} not applicable"] if absent else []
    parts += [f"{len(skipped)} not run"] if skipped else []
    if gated:
        parts = ["see what blocks it below"]
    typer.echo(f"  {step.id:<12} ", nl=False)
    typer.secho(f"{status.value:<8}", fg=STATUS_COLORS.get(status), nl=False)
    typer.echo(f" {', '.join(parts)}".rstrip())
    for check in step.checks:
        quiet = check.status is Status.PASSED and check not in notes
        if not show_all and (quiet or gated or check in skipped):
            continue
        routine = " (routine)" if check.routine and check.status is Status.WARNING else ""
        _show_check(f"    {check.name:<12}", check.status.value, f"{check.detail}{routine}")
        _show_coverage({k: v.model_dump() for k, v in check.tensor_coverage.items()})


def _inapplicable(check: Check) -> bool:
    return check.reason is Reason.INAPPLICABLE


def _not_run(check: Check) -> bool:
    return check.why() is Reason.NOT_RUN


def _short_blockers(run: RunState, blockers: list[str]) -> list[str]:
    """The gate's blockers without its repeats: a failed step whose failed checks are
    listed too, and one line for all the steps still to run."""
    named = {
        f"step {s.id} is {s.status.value}"
        for s in run.steps
        if any(b.startswith(f"check {s.id}/") for b in blockers)
    }
    pending = [s.id for s in run.steps if f"step {s.id} is {Status.PENDING.value}" in blockers]
    lines = [
        b
        for b in blockers
        if b not in named and b not in {f"step {p} is {Status.PENDING.value}" for p in pending}
    ]
    if pending:
        lines.append(f"not run yet: {', '.join(pending)}")
    return lines


def _show_left_out(run: RunState, settings: Settings, show_all: bool) -> None:
    if not run.excluded_files:
        return
    typer.echo("Left out (other formats, training logs and arguments; never promoted):")
    _, not_scanned = files_to_download(run, settings.config)
    too_large = {f.path for f in not_scanned}
    pinned = {f.path: f for f in run.files}
    shown = run.excluded_files if show_all else run.excluded_files[:MAX_LEFT_OUT]
    for path in shown:
        file = pinned.get(path)
        if file is not None and file.kind == TRAINING_LOG_KIND:
            note = " (training log, not downloaded)"
        elif file is not None and file.scanned_by:
            note = f" (scanned by {', '.join(file.scanned_by)})"
        elif path in too_large:
            note = " (not scanned)"
        elif file is not None and file.downloaded:
            note = " (downloaded for scanning)"
        else:
            note = ""
        typer.echo(f"  {_printable(path)}{note}")
    if len(shown) < len(run.excluded_files):
        typer.echo(f"  and {len(run.excluded_files) - len(shown)} more (--all lists them)")


MAX_LEFT_OUT = 8


def _show_decisions(run: RunState, settings: Settings) -> None:
    approvals = settings.config.approvals
    digest = run.warnings_digest()
    current = {check.key(step_id) for step_id, check in run.warnings()}
    for approval in run.approvals:
        counted = any(approval.covers_check(key, digest) for key in current)
        note = "" if counted else " (not counted: those warnings have changed since)"
        when = f"{approval.at:%Y-%m-%d %H:%M} UTC"
        what = f" for {', '.join(approval.checks)}" if approval.checks else ""
        if not note and not run.approval_counts(approval, approvals.keys):
            note = " (not counted: no valid signature by this approver's key)"
        typer.echo(f"Approved by {approval.by} at {when}{what}{note}: {approval.reason}")
    if run.rejected:
        typer.secho(
            f"Rejected by {run.rejected.by} at {run.rejected.at:%Y-%m-%d %H:%M} UTC: "
            f"{run.rejected.reason}",
            fg=typer.colors.RED,
        )
        typer.echo(f"Rejection signature: {decisions.rejection_signature(run, approvals)}")


def _show_next(
    ctx: typer.Context,
    run: RunState,
    settings: Settings,
    store: RunStore,
    busy: dict[str, Any] | None,
) -> None:
    program = cast(_Paths, ctx.obj).program
    if busy:
        since = guidance.ago(datetime.fromisoformat(busy["started_at"]), datetime.now(UTC))
        if busy["alive"]:
            typer.echo(f"Running  {busy['step']} (started {since})")
            return
        typer.secho(
            f"Interrupted during {busy['step']}: `lazaret {busy['command']}` is no longer running",
            fg=typer.colors.YELLOW,
        )
    problem = guidance.decision_problem(store, run.run_id)
    steps = guidance.next_steps(run, settings, problem, program, busy)
    if steps:
        typer.echo("Next")
    for item in steps:
        typer.echo(f"  {item.text}" + (":" if item.command else ""))
        if item.command:
            typer.secho(f"    {item.command}", fg=typer.colors.CYAN)


def _print_json(data: object) -> None:
    typer.echo(json.dumps(data, indent=2))


def _fail(message: str, json_out: bool, code: int = 2) -> NoReturn:
    if json_out:
        _print_json({"error": message})
    else:
        typer.echo(f"error: {message}", err=True)
    raise typer.Exit(code)
