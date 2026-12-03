"""``flyte fork`` — create a new run from a prior run, incorporating local code changes.

``flyte fork <run> <file.py> <task>`` — new run from a prior run, reusing its
succeeded actions **and incorporating local code changes**: actions whose task or
trace changed re-execute, everything else is reused.

``flyte fork <run> --task-action-inputs '{"<action>": {"x": 1}}'`` — the same, with new inputs
for specific task actions; without ``<file.py> <task>`` the source run's code is replayed.

``flyte fork <run> --target-action <action> <file.py> <task>`` — apply the local code update to
that one task action, and the tasks it calls, instead of the whole run.

The run may still be running: ``--wait-for``, ``--wait-timeout`` and ``--abort-source`` control
how the fork and the source overlap, and ``--plan`` shows what would be reused without forking.
"""

from __future__ import annotations

import datetime
import json
import re
from dataclasses import dataclass, field, fields
from pathlib import Path
from typing import AbstractSet, Any, ClassVar, Dict, List, Optional, Set

import rich_click as click
from click.core import ParameterSource
from click.exceptions import NoArgsIsHelpError
from flyte.cli import _common as common
from flyte.cli._run import RunArguments, RunTaskCommand, TaskPerFileGroup

_DURATION_PART = re.compile(r"(\d+(?:\.\d+)?)\s*(d|h|m|s)", re.IGNORECASE)
_DURATION = re.compile(r"^(?:\s*\d+(?:\.\d+)?\s*[dhms]\s*)+$", re.IGNORECASE)


class DurationType(click.ParamType):
    """A duration such as ``90s``, ``30m``, ``2h`` or ``1h30m``; a bare number is seconds. ISO 8601
    (``PT30M``) and flyte's other duration forms are accepted too."""

    name = "duration"

    def get_metavar(self, param: Any, ctx: Any = None) -> str:
        return "DURATION"

    def convert(self, value: Any, param: Any, ctx: Any) -> datetime.timedelta:
        if isinstance(value, datetime.timedelta):
            return value
        text = str(value).strip()
        try:
            if re.fullmatch(r"\d+(?:\.\d+)?", text):
                return datetime.timedelta(seconds=float(text))
            if _DURATION.match(text):
                unit = {"d": "days", "h": "hours", "m": "minutes", "s": "seconds"}
                return sum(
                    (datetime.timedelta(**{unit[u.lower()]: float(n)}) for n, u in _DURATION_PART.findall(text)),
                    datetime.timedelta(),
                )
            from flyte.cli._params import parse_duration

            return parse_duration(text)
        except (ValueError, TypeError):
            self.fail(f"{value!r} is not a duration; use e.g. 90s, 30m, 2h or 1h30m.", param, ctx)


@dataclass
class ForkArguments(RunArguments):
    """`flyte run`'s arguments, plus the run being forked.

    Subclassing keeps `flyte fork` in lockstep with `flyte run`: every option `run` grows is
    inherited here. `SUPPRESSED` drops the ones fork replaces — the recovery flags, which the
    RUN argument and ``--force-rerun-action`` supersede, and ``--rerun-from``, whose "reuse
    the prior run's inputs" behavior belongs to `flyte rerun`, not fork.
    """

    SUPPRESSED: ClassVar[Set[str]] = {"recover_from", "force_rerun_action", "rerun_from"}

    # The RUN subcommand's name rather than an option.
    run: str | None = None
    task_action_inputs: str | None = field(
        default=None,
        metadata={
            "click.option": click.Option(
                ["--task-action-inputs", "task_action_inputs"],
                type=str,
                default=None,
                help="Input overrides for task actions of the forked run, as JSON keyed by action name: "
                '\'{"<action>": {"<input>": <value>}}\'. Prefix a path with @ to read the JSON from a file. '
                "File and Dir inputs take a remote URI or a local path, which is uploaded to the data plane; "
                "DataFrame inputs take a remote URI. Each overridden action and everything that "
                "consumes it re-runs; its ancestors re-run to call it again. `a0` is the root action.",
            )
        },
    )
    target_action: str | None = field(
        default=None,
        metadata={
            "click.option": click.Option(
                ["--target-action", "target_action"],
                type=str,
                default=None,
                help="Apply the local code update to this task action, by action name, instead of the "
                "whole run. Defaults to the root action `a0`, whose code is the whole run's. <task> must be "
                "the task that action runs, and its input options set that action's inputs. The target "
                "action and the tasks it calls run the updated code; every other action keeps the source "
                "run's code.",
            )
        },
    )
    force_rerun_actions: List[str] = field(
        default_factory=list,
        metadata={
            "click.option": click.Option(
                # Plural dest: `RunArguments.force_rerun_action` (singular) still exists on
                # SDKs that predate flyte-sdk#1452, where it is gated on `--recover-from`.
                # Suppressing that option but keeping its field empty keeps the inherited
                # "--force-rerun-action requires --recover-from" check quiet.
                ["--force-rerun-action", "force_rerun_actions"],
                type=str,
                multiple=True,
                help="Name of an action to re-execute even though it succeeded in the forked run. "
                "Repeatable. A listed parent re-enqueues its children (list them too to force the "
                "whole subtree); unknown names are ignored.",
            )
        },
    )

    abort_source: bool = field(
        default=False,
        metadata={
            "click.option": click.Option(
                ["--abort-source", "abort_source"],
                is_flag=True,
                default=False,
                help="Abort the source run once the fork is created, if it is still running, with the reason "
                '"superseded by fork <new run>". The fork is created first, so a failed fork never aborts the '
                "source. A source that already finished is left alone.",
            )
        },
    )
    wait_for: List[str] = field(
        default_factory=list,
        metadata={
            "click.option": click.Option(
                ["--wait-for", "wait_for"],
                type=str,
                multiple=True,
                metavar="ACTION",
                help="Before forking, wait for this action of the source run to succeed, so the fork reuses it "
                "instead of running it a second time. Repeatable. Only applies while the source is running: "
                "then, if the action fails, is aborted or times out in the source, nothing is forked. A source "
                "that already finished is forked right away. The fork's inputs, code and the overrides of actions "
                "the source has reached are checked before the wait; whether the organization allows forking a "
                "running run is checked when the fork is submitted, after it.",
            )
        },
    )
    wait_timeout: Optional[datetime.timedelta] = field(
        default=None,
        metadata={
            "click.option": click.Option(
                ["--wait-timeout", "wait_timeout"],
                type=DurationType(),
                default=None,
                help="Give up waiting for --wait-for after this long (e.g. 90s, 30m, 2h) without forking. "
                "Waits indefinitely by default.",
            )
        },
    )
    plan: bool = field(
        default=False,
        metadata={
            "click.option": click.Option(
                ["--plan", "plan"],
                is_flag=True,
                default=False,
                help="Print which source actions the fork would reuse, which are still in flight, and which "
                "re-run, then exit without forking. Honors the output format (`flyte -of json fork ...`).",
            )
        },
    )
    no_plan: bool = field(
        default=False,
        metadata={
            "click.option": click.Option(
                ["--no-plan", "no_plan"],
                is_flag=True,
                default=False,
                help="When forking a running source, skip the reuse plan printed before submitting, which lists "
                "every source action (up to 1000) first. Useful for scripts and for runs with a large fan-out.",
            )
        },
    )

    @classmethod
    def options(cls) -> List[click.Option]:
        return [
            common.get_option_from_metadata(f.metadata)
            for f in fields(cls)
            if f.metadata and f.name not in cls.SUPPRESSED
        ]

    @classmethod
    def from_dict(cls, d: Dict[str, Any]) -> ForkArguments:
        known = {f.name for f in fields(cls)}
        return cls(**{k: v for k, v in d.items() if k in known})


def parse_task_action_inputs(raw: str | None) -> Dict[str, Dict[str, Any]] | None:
    """Parse ``--task-action-inputs``: inline JSON, or ``@path`` to a JSON file."""
    if not raw:
        return None
    text = raw
    if raw.startswith("@"):
        path = Path(raw[1:])
        if not path.is_file():
            raise click.BadParameter(f"File {path} does not exist", param_hint="--task-action-inputs")
        text = path.read_text()
    try:
        parsed = json.loads(text)
    except json.JSONDecodeError as e:
        raise click.BadParameter(f"Invalid JSON: {e}", param_hint="--task-action-inputs") from e
    if not isinstance(parsed, dict) or not all(isinstance(v, dict) for v in parsed.values()):
        raise click.BadParameter(
            'Expected a JSON object of objects: {"<action>": {"<input>": <value>}}', param_hint="--task-action-inputs"
        )
    return parsed


def fork_context(args: "ForkArguments", config: Any) -> Any:
    """`with_forkcontext(...)` from the parsed `flyte run` options."""
    from flyteplugins.union._fork import with_forkcontext

    return with_forkcontext(
        copy_style=args.copy_style,
        mode="remote",
        name=args.name,
        raw_data_path=args.raw_data_path,
        service_account=args.service_account,
        log_format=config.log_format,
        reset_root_logger=config.reset_root_logger,
        debug=args.debug,
        env_vars=args.parsed_env_vars(),
        max_action_concurrency=args.max_action_concurrency,
        labels=args.parsed_labels(),
        queue=args.queue,
    )


# The leaf command's own option names. An input called `help` cannot become an option without
# shadowing it, so it keeps the source run's value instead.
_RESERVED_INPUT_NAMES = frozenset({"help"})


def _to_optional_option(name: str, var: Any, python_type: Any) -> click.Option:
    """`flyte run`'s option for this input, made optional and default-less."""
    from flyte.cli._params import FlyteLiteralConverter, to_click_option

    if FlyteLiteralConverter(literal_type=var.type, python_type=python_type).is_bool():
        # to_click_option only offers `--x/--no-x` when the task's default is True. Here either
        # value has to be expressible, because "not passed" already means "keep the prior value".
        return click.Option(param_decls=[f"--{name}/--no-{name}"], default=None, required=False, help=var.description)
    option = to_click_option(name, var, python_type, None)
    option.required = False
    option.default = None
    option.show_default = False
    return option


def _input_options(interface: Any, native_inputs: Any, taken: AbstractSet[str]) -> List[click.Parameter]:
    """One option per task input, skipping the ones a CLI cannot express."""
    options: List[click.Parameter] = []
    for entry in interface.inputs.variables:
        name, var = entry.key, entry.value
        if name in taken or name not in native_inputs:
            continue
        python_type, _ = native_inputs[name]
        try:
            options.append(_to_optional_option(name, var, python_type))
        except Exception:
            # e.g. an uppercase input name, which click cannot express as an option, or a type
            # with no click equivalent. Same outcome: that input keeps the source run's value.
            continue
    return options


def _typed_inputs(ctx: click.Context) -> Dict[str, Any]:
    """Only the inputs actually typed on the command line.

    Click fills every parameter, so the value alone cannot distinguish "left out" (keep the
    source run's) from "passed" — the parameter source can.
    """
    from click.core import ParameterSource

    return {
        name: value
        for name, value in ctx.params.items()
        if ctx.get_parameter_source(name) == ParameterSource.COMMANDLINE
    }


class ForkTaskCommand(RunTaskCommand):
    """`flyte run`'s task command, launched through `with_forkcontext(...).fork(...)`.

    Inherits the per-task input options and the result rendering; only the launch itself
    differs, so ``flyte fork <file> <task> --help`` is ``flyte run``'s form plus ``--run``.
    """

    fork_args: ForkArguments

    # obj is None for `flyte fork <run> --task-action-inputs ...` without a file, which replays the
    # source run's code through the same launch and rendering.
    def __init__(self, *, obj_name: str, obj: Any, run_args: ForkArguments, **kwargs: Any):
        super().__init__(obj_name=obj_name, obj=obj, run_args=run_args, **kwargs)
        self.fork_args = run_args

    def get_params(self, ctx: click.Context) -> List[click.Parameter]:
        """One option per task input, like `flyte run`, but optional.

        `flyte run` marks an input required when the task declares no default and shows that
        default in `--help`. Neither fits a fork: the fallback for an input left out is the
        source run's value — not the task's default, and not an error. Skips
        `RunTaskCommand`'s generation and builds its own for that reason.
        """
        from flyte._internal.runtime.types_serde import transform_native_to_typed_interface

        interface = transform_native_to_typed_interface(self.obj.native_interface) if self.obj else None
        if interface is None:
            self.params = []
        else:
            # Rebuilt from the interface every time. Click calls this repeatedly, and deriving
            # the taken names from `self.params` would filter out the options the previous call
            # installed — leaving none by the second pass.
            self.params = _input_options(interface, self.obj.native_interface.inputs, _RESERVED_INPUT_NAMES)
        return super(RunTaskCommand, self).get_params(ctx)

    async def _execute_and_render(self, ctx: click.Context, config: common.CLIConfig):
        from flyte._status import status

        from flyteplugins.union import _fork

        console = common.get_console()
        err = _stderr_console()
        args = self.fork_args
        try:
            code = {"task_template": self.obj, "target_action": args.target_action} if self.obj else {}
            task_action_inputs = parse_task_action_inputs(args.task_action_inputs)
            force_rerun_actions = tuple(args.force_rerun_actions) or None
            typed_inputs = _typed_inputs(ctx)
            task_action_inputs = _route_colliding_inputs(
                typed_inputs, task_action_inputs, args.target_action if self.obj else None
            )
            plan_args: Dict[str, Any] = {
                "force_rerun_actions": force_rerun_actions,
                "task_action_inputs": task_action_inputs,
                "target_action": args.target_action if self.obj else None,
            }
            if args.plan:
                plan = await _fork.fork_plan.aio(args.run, **plan_args)
                _print_plan(console, plan, config.output_format)
                return

            source = None if args.no_plan else await _source_run(args.run)
            if source is not None and not _fork._is_done(source):
                # Shown before anything is submitted, so the duplicate-compute risk is visible.
                await _announce_running_source(err, args, plan_args)

            runner = fork_context(args, config)
            runner._reporter = _CliReporter(err)
            runner._options_disambiguated = True
            status.step(f"Forking {args.run}...")
            result = await runner.fork.aio(
                args.run,
                force_rerun_actions=force_rerun_actions,
                task_action_inputs=task_action_inputs,
                abort_source=args.abort_source,
                wait_for=tuple(args.wait_for) or None,
                wait_timeout=args.wait_timeout,
                **code,
                **typed_inputs,
            )
        except click.ClickException:
            raise
        except Exception as e:
            console.print(
                common.get_panel("Exception", f"[red]✕ Fork failed:[/red] {_fork_failure(e)}", config.output_format)
            )
            raise SystemExit(1) from e

        console.print(common.get_panel("Fork", f"Forked from: {args.run}", config.output_format))
        await self._render_remote_success(console, result, config)


def _stderr_console() -> Any:
    from rich.console import Console

    return Console(stderr=True, color_system="auto", highlight=False)


async def _source_run(run_name: str | None) -> Any:
    """The source run, to tell whether it is still running; None when it cannot be fetched (the
    fork itself then reports why)."""
    if not run_name:
        return None
    try:
        from flyte.remote import Run

        return await Run.get.aio(run_name)
    except Exception as e:
        from flyte._logging import logger

        logger.debug(f"Could not fetch source run {run_name} before forking: {e}")
        return None


def _print_plan(console: Any, plan: Any, output_format: str) -> None:
    """`--plan`: the plan on stdout, as JSON for the json output formats."""
    if output_format in ("json", "json-raw"):
        # Plain text, not rich's colored JSON: this output is meant for pipes.
        click.echo(json.dumps(plan.to_dict(), indent=None if output_format == "json-raw" else 2))
        return
    console.print(f"Source run {plan.source_run} is {plan.source_phase.value.upper()}.")
    console.print(plan)
    _print_tip(console, plan)


def _route_colliding_inputs(
    typed_inputs: Dict[str, Any], task_action_inputs: Dict[str, Dict[str, Any]] | None, target_action: str | None
) -> Dict[str, Dict[str, Any]] | None:
    """Move typed task inputs named like a fork option (``--wait-for`` and the like after the task)
    into the task's override, since as keywords they would mean the fork option."""
    from flyteplugins.union._fork import FORK_OPTION_NAMES, ROOT_ACTION

    colliding = {n: typed_inputs.pop(n) for n in sorted(FORK_OPTION_NAMES & set(typed_inputs))}
    if not colliding:
        return task_action_inputs
    merged = {k: dict(v) for k, v in (task_action_inputs or {}).items()}
    own = merged.setdefault(target_action or ROOT_ACTION, {})
    both = sorted(set(own) & set(colliding))
    if both:
        raise click.UsageError(f"Input(s) {both} were given both as task options and in --task-action-inputs.")
    own.update(colliding)
    return merged


async def _announce_running_source(err: Any, args: "ForkArguments", plan_args: Dict[str, Any]) -> None:
    """Before submitting a fork of a running source: what overlaps, and what happens to the source.

    Informational, so best-effort: a plan that cannot be built does not stop the fork. The one
    exception is an override the source has not reached, when nothing is waited for: the fork would
    fail on it the same way, so it fails here, before anything else happens. With ``--wait-for`` the
    source may reach it while waiting, so it is not checked.
    """
    from flyteplugins.union import _fork
    from flyteplugins.union.errors import SourceActionNotStartedError

    strict = not args.wait_for
    try:
        plan = await _fork._fork_plan(args.run or "", strict=strict, **plan_args)
    except SourceActionNotStartedError:
        if strict:
            raise
        return
    except Exception as e:
        from flyte._logging import logger

        logger.debug(f"Could not build the reuse plan for {args.run}: {e}")
        err.print(f"[yellow]Could not show the reuse plan for {args.run}: {e}[/yellow]")
        return
    then = "It will be aborted after the fork is created." if args.abort_source else "It will keep running."
    err.print(f"Source run {plan.source_run} is {plan.source_phase.value.upper()}. {then}")
    err.print(plan)
    if not args.wait_for:
        _print_tip(err, plan)


def _print_tip(console: Any, plan: Any) -> None:
    if plan.in_flight:
        shown = plan.in_flight[:3]
        names = " ".join(f"--wait-for {a.name}" for a in shown)
        them = "it" if len(shown) == 1 else "them"
        tasks = ", ".join(a.short_task_name for a in shown if a.short_task_name)
        console.print(f"Tip: {names} avoids running {them} twice{f' ({tasks})' if tasks else ''}.")


def _fork_failure(e: BaseException) -> str:
    """The message for a failed fork, without a traceback."""
    from flyteplugins.union._fork import live_fork_disabled_message

    server = live_fork_disabled_message(e)
    if server is not None:
        return (
            "Forking a running run is not enabled for this organization. Wait for it to finish or abort it "
            f"first.\n(server: {server})"
        )
    return str(e)


class _CliReporter:
    """Prints the fork's progress around the submission to stderr."""

    def __init__(self, console: Any):
        self._console = console

    def waiting(self, run_name: str, action: str) -> None:
        self._console.print(f"Waiting for {action} to succeed in {run_name} ...")

    def waited(self, run_name: str, action: str, phase: Any, elapsed: datetime.timedelta) -> None:
        from flyteplugins.union._fork import format_duration

        verb = "succeeded" if phase.value == "succeeded" else phase.value
        self._console.print(f"[green]✓[/green] {action} {verb} after {format_duration(elapsed)}")

    def wait_skipped(self, run_name: str, phase: Any) -> None:
        self._console.print(f"Source run {run_name} already finished ({phase.value}); nothing to wait for.")

    def aborted(self, run_name: str, reason: str) -> None:
        self._console.print(f'Aborted {run_name} (reason: "{reason}")')

    def abort_skipped(self, run_name: str, phase: Any) -> None:
        self._console.print(f"Note: source run {run_name} already finished ({phase.value}); not aborting it.")

    def abort_failed(self, run_name: str, new_run: str, error: BaseException) -> None:
        from flyteplugins.union._fork import abort_failed_message

        self._console.print(f"[yellow]Warning:[/yellow] {abort_failed_message(run_name, new_run, error)}")


class ForkTaskPerFileGroup(TaskPerFileGroup):
    """Group exposing every `env.task` in a python file as a fork target."""

    def _get_command_for_obj(self, ctx: click.Context, obj_name: str, obj: Any) -> click.Command:
        return ForkTaskCommand(
            obj_name=obj_name,
            obj=obj,
            help=obj.docs.__help__str__() if obj.docs else None,
            run_args=self.run_args,
        )


def _merged_fork_args(ctx: click.Context) -> ForkArguments:
    """The options given before RUN (to `flyte fork`) and after it (to RUN), with RUN.

    An option given after RUN wins; repeated options (`--force-rerun-action`) add up.
    """
    from click.core import ParameterSource

    merged = dict(ctx.parent.params) if ctx.parent else {}
    for name, value in ctx.params.items():
        if ctx.get_parameter_source(name) != ParameterSource.COMMANDLINE:
            continue
        before = merged.get(name)
        merged[name] = [*before, *value] if isinstance(value, (list, tuple)) and before else value
    return ForkArguments.from_dict({**merged, "run": ctx.info_name})


def _bind(ctx: click.Context, fork_args: ForkArguments) -> None:
    """Reject the local modes and put the fork's arguments where `flyte run`'s commands read them."""
    # Forking reuses a prior run's actions from the control plane; there is no local equivalent.
    for flag, attr in (("--local", "local"), ("--tui", "tui"), ("--tracked", "tracked")):
        if getattr(fork_args, attr, False):
            raise click.UsageError(f"{flag} cannot be combined with `flyte fork`: forking is remote-only.")
    # Mirror `flyte run`: the per-task input converters read run context off ctx.obj.
    if ctx.obj is not None and hasattr(ctx.obj, "replace"):
        ctx.obj = ctx.obj.replace(run_args=fork_args)
    else:
        import flyte.config

        ctx.obj = common.CLIConfig(config=flyte.config.auto(), ctx=ctx, run_args=fork_args)


class ForkFiles(common.FileGroup):
    """`flyte fork <run>`: one command per python file in the working directory (or a directory).

    It takes the same options as `flyte fork`, before the file, so they may come after RUN too.
    Without a file, `--task-action-inputs` forks the run with its own code.

    `--plan` without a file shows the plan for replaying the source run's own code.

    Local files only: ``flyte run``'s ``deployed-task`` and ``python-script`` targets carry no
    local code changes to fork in (use ``flyte rerun <run> --recover`` for those).
    """

    common_options_enabled = False

    def __init__(
        self, *args: Any, directory: Path | None = None, fork_args: ForkArguments | None = None, **kwargs: Any
    ):
        # A directory inherits the arguments its parent already parsed.
        self._fork_args = fork_args
        if fork_args is None:
            kwargs.setdefault("params", ForkArguments.options())
            kwargs.setdefault("invoke_without_command", True)
        super().__init__(*args, directory=directory, **kwargs)
        if fork_args is None:
            # click calls a group's callback with or without a subcommand, telling which apart.
            self.callback = self._fork_without_file

    def fork_args(self, ctx: click.Context) -> ForkArguments:
        return self._fork_args or _merged_fork_args(ctx)

    def _fork_without_file(self, **_: Any) -> Any:
        ctx = click.get_current_context()
        if ctx.invoked_subcommand is not None or ctx.resilient_parsing:
            return None
        fork_args = self.fork_args(ctx)
        if not fork_args.task_action_inputs and not fork_args.plan:
            # `flyte fork <run>` names the run but nothing to change: show the files to pick from.
            raise NoArgsIsHelpError(ctx)
        if fork_args.target_action:
            raise click.UsageError(
                "--target-action needs the code to run: `flyte fork <run> --target-action <action> <file.py> <task>`."
            )
        _bind(ctx, fork_args)
        command = ForkTaskCommand(obj_name=fork_args.run or "", obj=None, run_args=fork_args)
        with command.make_context(self.name, [], parent=ctx) as sub:
            return command.invoke(sub)

    def get_command(self, ctx: click.Context, filename: str) -> click.Command:
        fork_args = self.fork_args(ctx)
        _bind(ctx, fork_args)
        fp = Path(filename)
        if not fp.exists():
            # Forgetting RUN shifts everything left, so the file lands on RUN and the task name
            # lands here. Say so rather than reporting a file the user never named.
            if fork_args.run and Path(fork_args.run).exists():
                raise click.BadParameter(
                    f"File {filename} does not exist. RUN comes first: `flyte fork <run> {fork_args.run} {filename}`"
                )
            raise click.BadParameter(f"File {filename} does not exist")
        if fp.is_dir():
            return ForkFiles(
                name=filename,
                directory=fp,
                fork_args=fork_args,
                help=f"Fork a run with `*.py` files inside the {fp} directory",
            )
        return ForkTaskPerFileGroup(
            filename=fp,
            run_args=fork_args,
            name=filename,
            help=f"Fork a run with tasks defined in {filename}",
        )


class ForkGroup(common.GroupBase):
    """Top-level `flyte fork`: its options, then RUN, the run to fork, as a subcommand of files."""

    common_options_enabled = False

    def __init__(self, *args: Any, **kwargs: Any):
        kwargs.setdefault("params", ForkArguments.options())
        kwargs.setdefault("subcommand_metavar", "RUN [OPTIONS] FILE TASK [TASK OPTIONS]")
        super().__init__(*args, **kwargs)

    def list_commands(self, ctx: click.Context) -> List[str]:
        return []  # any run name: there is nothing to list

    def get_command(self, ctx: click.Context, cmd_name: str) -> click.Command:
        if cmd_name == "sandbox":
            # `flyte fork sandbox SOURCE NAME` forks a sandbox, not a run: this shadows
            # only a run named exactly "sandbox" (run names are generated unless --name
            # set one). The run-forking options before it are not its own.
            given = [p.opts[0] for p in self.params if ctx.get_parameter_source(p.name) == ParameterSource.COMMANDLINE]
            if given:
                raise click.UsageError(
                    f"{', '.join(given)}: options of forking a run, not of `flyte fork sandbox` (put its own "
                    f"options after it)."
                )
            from flyteplugins.union.cli.sandbox import fork_sandbox

            return fork_sandbox
        # The "command" is RUN, the run to fork.
        return ForkFiles(name=cmd_name, help=f"Fork run {cmd_name} with a task from one of these files.")


fork = ForkGroup(
    name="fork",
    help="""
Fork a run — finished or still running: reuse its succeeded actions, but run your *current* local
code. (`flyte fork sandbox SOURCE NAME` forks a running sandbox instead: see
`flyte fork sandbox --help`.)

```bash
flyte fork ul56wcvgqrb9vzhzz5l2 hello.py my_task
```

A fresh code bundle is built from your working tree, so actions (tasks and traces) whose code
changed re-execute while everything that succeeded and is unchanged is reused. This is "time
travel debugging": go back to a run, change code, and replay only what that change affects.

How it differs from the built-in verbs:

```bash
flyte rerun <run>            # same code, same inputs, everything re-executes
flyte rerun <run> --recover  # same code, reuse succeeded actions (failure recovery)
flyte fork <run> ...         # NEW code, reuse succeeded actions
```

Change the inputs of specific task actions (by action name). Each overridden action and everything
that consumes it re-runs, and its ancestors re-run to call it again. Without `<file.py> <task>`,
the source run's code is replayed:

```bash
flyte fork <run> --task-action-inputs '{"<action>": {"learning_rate": 0.01}}'
flyte fork <run> --task-action-inputs @overrides.json hello.py my_task
```

Apply your code update to one task action instead of the whole run with `--target-action`. Only
that action and the tasks it calls run the updated code; every other action keeps the source run's
code. `<task>` is the task the target action runs, and its input options set that action's inputs.
A fork updates the code of one action; input overrides can go on any number of actions alongside
it:

```bash
flyte fork <run> --target-action a2 hello.py my_task
flyte fork <run> --target-action a2 --task-action-inputs '{"a3": {"x": 1}}' hello.py my_task
```

Force specific actions to re-execute even though they succeeded:

```bash
flyte fork --force-rerun-action a3 <run> hello.py my_task
```

Override task inputs with options after the task name, as with `flyte run`:

```bash
flyte fork <run> hello.py my_task --x 2
```

Every input option is optional. An input you leave out keeps the value the source run was
launched with, so passing none replays the source inputs as they were. Actions recovered from
the source run keep the outputs they produced under its inputs; use `--force-rerun-action` for
any that must re-execute against the new ones.

**Forking a running run.** Where the organization allows it, the source may still be running.
Each action is decided as the fork reaches it: one the source already succeeded at is reused, and
one the source is still running (or has not started) runs again in the fork. So an action in
flight in both runs is computed twice, unless it succeeds in the source first. The source keeps
running unless you pass `--abort-source`. Before submitting, the CLI prints the reuse plan to
stderr (`--no-plan` skips it):

```bash
flyte fork <run> --plan                                  # show the reuse plan; do not fork
flyte -of json fork <run> --plan                         # ...as JSON
flyte fork <run> --wait-for n3-build_features hello.py my_task   # wait for it to succeed first
flyte fork <run> --wait-for n3 --wait-timeout 30m hello.py my_task
flyte fork <run> --abort-source hello.py my_task         # abort the source once the fork exists
```

`--wait-for ACTION` (repeatable) waits for that source action to succeed, so the fork reuses it;
if it fails, is aborted or times out, nothing is forked, and `--wait-timeout` (e.g. `90s`, `30m`,
`2h`) bounds the wait. `--abort-source` aborts the source only after the fork is created, so a
failed fork never costs you the source. Overrides (`--task-action-inputs`, `--target-action`) can
only name actions the running source has already reached, or reaches while `--wait-for` waits.

`flyte fork` takes the run to fork first, then the file and task, with `flyte run`'s options
(image, copy-style, service-account, env, labels, queue and the rest) before them. Forking is
remote-only, since a fork reuses a prior run's actions from the control plane.
""",
)
