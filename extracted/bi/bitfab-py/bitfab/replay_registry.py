"""SDK-owned scenario runner backed by a project-owned function registry."""

from __future__ import annotations

import argparse
import contextlib
import inspect
import json
import logging
import shlex
import signal
import sys
from collections.abc import Iterator, Mapping, Sequence
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import TYPE_CHECKING, Any, Callable, TextIO

from bitfab.cloud_replay_cli import HINT as CLOUD_HINT
from bitfab.function_signature import (
    describe_registered_function,
    register_functions,
    runs_elsewhere_than_this_process,
)
from bitfab.livekit_cloud import import_cloud_sessions, livekit_integration
from bitfab.livekit_scenarios_file import is_yaml_path, read_livekit_scenarios
from bitfab.replay import (
    _REPLAY_PERSISTENCE_TIMEOUT_SECONDS,
    CODE_CHANGE_CHOICES,
    JUDGE_ASSERTIONS_DEPRECATION,
    SKIPPED_SCENARIO_WARNING,
    ReplayConcurrency,
    ReplayExperimentStart,
    ReplayItem,
    ReplayItemFinishEvent,
    ReplayItemFinishProgress,
    ReplayResult,
    ScenarioRunError,
    execute_replay_item,
    experiment_group_required_message,
    experiment_group_skip_conflict_message,
    is_code_change_type,
    nothing_to_replay_reason,
    report_replay_progress,
    serialize_replay_item,
    serialize_replay_result,
)
from bitfab.replay_interrupt import (
    ReplayInterrupt,
    ReplayInterruptSignal,
    describe_replay_interrupt,
)
from bitfab.replay_invocation import cli_flags
from bitfab.replay_processes import build_process_launcher
from bitfab.sandbox import Sandbox
from bitfab.sandbox_modes import SandboxSetting

if TYPE_CHECKING:
    from bitfab.client import Bitfab


@dataclass(frozen=True)
class ReplayRegistration:
    """One project function exposed through the SDK's scenario runner."""

    client: Bitfab
    fn: Callable[..., Any]
    trace_function_key: str
    options: dict[str, Any] = field(default_factory=dict)
    options_factory: Callable[[ReplayRegistryContext], dict[str, Any]] | None = None


@dataclass(frozen=True)
class ReplayRegistryContext:
    """Caller-supplied values used to build per-run executable options."""

    params: Mapping[str, Any]


_MAX_PINNED_TRACE_IDS = 100

_REGISTRY_OPTION_NAMES = frozenset(
    {
        "limit",
        "trace_ids",
        "scenario_ids",
        "name",
        "notes",
        "metadata",
        "max_concurrency",
        "experiment_group_id",
        "experiment_group_name",
        "baseline_experiment_id",
        "agent_session_id",
        "dataset_id",
        "dataset_ids",
        "only_with_assertions",
        "only_drafts",
        "category_ids",
        "skip_assertion_judging",
        "judge_assertions",
        "mock",
        "mock_override",
        "sandboxes",
        "sandbox_modes",
        "adapt_inputs",
        "db_branch",
        "dry_run",
        "attempts",
        "concurrency",
        "on_item_finish",
    }
)


def _validate_registry_options(options: Mapping[str, Any]) -> None:
    unknown = sorted(set(options) - _REGISTRY_OPTION_NAMES)
    if unknown:
        allowed = ", ".join(sorted(_REGISTRY_OPTION_NAMES))
        raise ValueError(
            f"Unknown scenario registry option(s): {', '.join(unknown)}. "
            f"Allowed options: {allowed}."
        )
    on_item_finish = options.get("on_item_finish")
    if on_item_finish is not None and not callable(on_item_finish):
        raise ValueError("Scenario registry option on_item_finish must be callable.")


_child_command_context: dict[str, Any] | None = None


def record_child_command_context(
    registry_path: str, replay_args: Sequence[str], environ: Mapping[str, str]
) -> None:
    """Remember how this process was invoked, before the registry module runs.

    ``primitive="process"`` re-execs this command once per work item, and the
    environment it must hand each child is the one the PARENT was started with.
    A registry module boots the project's world at import (Noah mints a sandbox
    settings module and database path with ``setdefault``), and passing that
    booted environment on would point every child at the parent's sandbox, or
    be refused outright by an entrypoint that checks. Captured here because
    this runs before ``runpy`` loads the registry.
    """
    global _child_command_context
    environ = {
        key: value
        for key, value in environ.items()
        if key != "BITFAB_REPLAY_RESULT_PATH"
    }
    _child_command_context = {
        "registry_path": registry_path,
        "replay_args": list(replay_args),
        "environ": environ,
    }


def child_command_context() -> dict[str, Any] | None:
    return _child_command_context


class ScenarioRegistry:
    """Project-owned registry of the functions scenarios run through.

    ``bitfab-run-scenarios --registry <path>`` loads the module that defines
    one named ``registry`` and runs scenarios through the function an entry
    names. ``ReplayRegistry`` is the deprecated name of this same class.
    """

    def __init__(self) -> None:
        self._entries: dict[str, ReplayRegistration] = {}

    @property
    def names(self) -> tuple[str, ...]:
        """Return registered command names in registration order."""
        return tuple(self._entries)

    def register(
        self,
        name: str,
        client: Bitfab,
        fn: Callable[..., Any],
        *,
        trace_function_key: str | None = None,
        options_factory: (
            Callable[[ReplayRegistryContext], dict[str, Any]] | None
        ) = None,
        **options: Any,
    ) -> ScenarioRegistry:
        """Register the exact callable production invokes.

        Decorated functions carry their trace function key automatically.
        Handler-instrumented or otherwise plain callables must pass
        ``trace_function_key`` explicitly. Pass executable per-function
        behavior such as ``mock_override`` and ``adapt_inputs`` as keyword
        options; the installed command forwards them to
        ``Bitfab.run_scenarios``.
        """
        if not name:
            raise ValueError("Scenario registry names cannot be empty.")
        if name in self._entries:
            raise ValueError(f"Scenario registry already contains '{name}'.")
        if options_factory is not None and not callable(options_factory):
            raise ValueError("Scenario registry options_factory must be callable.")
        key = trace_function_key or getattr(fn, "_bitfab_trace_function_key", None)
        if not key:
            raise ValueError(
                "Scenario registry entry uses a plain function. Set "
                "trace_function_key to the key its production handler records."
            )
        _validate_registry_options(options)
        self._entries[name] = ReplayRegistration(
            client, fn, key, dict(options), options_factory
        )
        return self

    def get(self, name: str) -> ReplayRegistration:
        """Return a registration by its command name."""
        return self._entries[name]


ReplayRegistry = ScenarioRegistry
"""Deprecated: use :class:`ScenarioRegistry`, the same class under its new
name. ``ReplayRegistry`` keeps working and nothing warns at runtime."""


def _positive_integer(raw: str) -> int:
    value = int(raw)
    if value < 1:
        raise argparse.ArgumentTypeError("must be a positive integer")
    return value


def _attempt_count(raw: str) -> int:
    value = _positive_integer(raw)
    if value > 100:
        raise argparse.ArgumentTypeError("must be at most 100")
    return value


def _metadata_pair(raw: str) -> tuple[str, str]:
    key, separator, value = raw.partition("=")
    if not separator or not key.strip():
        raise argparse.ArgumentTypeError(
            f"'{raw}' is not a key=value pair, such as schedule=eod"
        )
    return key.strip(), value


def _comma_separated(raw: str) -> list[str]:
    values = [value.strip() for value in raw.split(",") if value.strip()]
    if not values:
        raise argparse.ArgumentTypeError("must contain at least one value")
    return values


def _registry_dataset_ids(options: Mapping[str, Any]) -> list[str] | None:
    dataset_id = options.get("dataset_id")
    dataset_ids = options.get("dataset_ids")
    if dataset_id is not None and dataset_ids is not None:
        raise ValueError(
            "Scenario registry options dataset_id and dataset_ids are the same "
            "selector: set one of them."
        )
    if dataset_id is not None:
        return [dataset_id]
    return list(dataset_ids) if dataset_ids is not None else None


def _describe_selection(options: Mapping[str, Any]) -> str:
    selection = _describe_selected_traces(options)
    if options.get("only_drafts"):
        return f"{selection} with a draft assertion"
    return selection


def _describe_selected_traces(options: Mapping[str, Any]) -> str:
    scenario_ids = options.get("scenario_ids")
    if scenario_ids:
        return _count_of(len(scenario_ids), "scenario")
    trace_ids = options.get("trace_ids")
    dataset_ids = options.get("dataset_ids")
    if trace_ids and dataset_ids:
        datasets = (
            "the dataset" if len(dataset_ids) == 1 else f"{len(dataset_ids)} datasets"
        )
        return f"{_count_of(len(trace_ids), 'trace')} of {datasets}"
    if trace_ids:
        return _count_of(len(trace_ids), "trace")
    limit = options.get("limit")
    if limit is not None:
        return _count_of(limit, "trace")
    dataset_count = len(options.get("dataset_ids") or [None])
    return (
        f"{dataset_count} datasets' traces" if dataset_count > 1 else "dataset traces"
    )


class _RemovedDbBranchFlag(argparse.Action):
    def __call__(
        self,
        parser: argparse.ArgumentParser,
        namespace: argparse.Namespace,
        values: Any,
        option_string: str | None = None,
    ) -> None:
        parser.error(
            f"{option_string} was removed. Turn the Postgres sandbox on or off "
            'in the registry entry: sandboxes={"postgres": True} or '
            '{"postgres": False}.'
        )


def _pipeline_help(registry: ScenarioRegistry | None) -> str:
    if registry is None:
        return "The registry entry to run."
    return f"The registry entry to run, one of: {', '.join(registry.names)}"


def _require_registry_entry(
    registry: ScenarioRegistry, pipeline: str, stderr: TextIO
) -> None:
    if pipeline in registry.names:
        return
    print(
        f"No registry entry named '{pipeline}'. The registry has: "
        f"{', '.join(registry.names)}",
        file=stderr,
    )
    raise SystemExit(2)


def _count_of(count: int, noun: str) -> str:
    return f"{count} {noun if count == 1 else noun + 's'}"


def _parser(registry: ScenarioRegistry | None) -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Run scenarios through the current code. bitfab-replay is the "
            "deprecated name of this command and takes the same arguments."
        ),
        epilog=(
            f"{CLOUD_HINT} "
            "Under primitive='process' a child launches only when the machine "
            "has memory for it. Tune with BITFAB_REPLAY_MEMORY_THROTTLE=off, "
            "BITFAB_REPLAY_CHILD_MEMORY_MB, BITFAB_REPLAY_MEMORY_FLOOR_MB."
        ),
    )
    parser.add_argument(
        "pipeline",
        help=_pipeline_help(registry),
    )
    parser.add_argument(
        "--limit",
        type=_positive_integer,
        help=(
            "How many traces to run. With no trace IDs or datasets "
            "selected it takes the most recent N. Otherwise it bounds that "
            "selection instead of replacing it."
        ),
    )
    parser.add_argument(
        "--trace-ids",
        type=_comma_separated,
        help=(
            "Traces to run, comma separated. With --dataset-ids it runs "
            "only these members of the datasets, recorded on the experiment "
            "as a subset of them."
        ),
    )
    parser.add_argument(
        "--scenario-ids",
        type=_comma_separated,
        help=(
            "Scenarios to run, comma separated, including scenarios with no "
            "trace behind them. Cannot be combined with --trace-ids or "
            "--dataset-ids. A scenario with no trace runs only with --mock "
            "marked or --mock none."
        ),
    )
    parser.add_argument(
        "--dataset-ids",
        "--dataset-id",
        dest="dataset_ids",
        type=_comma_separated,
        help="Datasets to run, comma separated. Runs the union of their traces.",
    )
    parser.add_argument(
        "--name",
        help=(
            "What this run changes, in a few words, such as 'baseline' or "
            "'shorter system prompt'. Bitfab records the commit, branch, tree "
            "state, datasets, and who ran it with every experiment, so do not "
            "repeat them here."
        ),
    )
    parser.add_argument(
        "--notes",
        help=(
            "Run conditions Bitfab cannot see on its own, such as an "
            "environment override or a forced feature flag. Kept on the "
            "experiment next to its name."
        ),
    )
    parser.add_argument(
        "--metadata",
        action="append",
        type=_metadata_pair,
        metavar="KEY=VALUE",
        help=(
            "A caller-owned tag on the experiment, such as schedule=eod. "
            "Repeat the flag for more tags. Read back and filtered on "
            "through client.experiments."
        ),
    )
    parser.add_argument(
        "--concurrency",
        "--max-concurrency",
        dest="max_concurrency",
        type=_positive_integer,
    )
    parser.add_argument(
        "--code-change",
        metavar="working-tree|last-branch|default-branch|ref|skip|manual",
        help=(
            "Required: the code change this run tests. working-tree is the "
            "uncommitted changes vs HEAD, last-branch the diff against the "
            "branch this one was cut from, default-branch the diff against the "
            "default branch, ref the diff against --code-change-base, skip "
            "none, manual the edits in --code-change-file."
        ),
    )
    parser.add_argument(
        "--code-change-base",
        metavar="BRANCH|COMMIT",
        help="With --code-change ref: the branch or commit to diff against.",
    )
    parser.add_argument(
        "--code-change-file",
        metavar="PATH",
        help="With --code-change manual: a JSON file of { description, files }.",
    )
    parser.add_argument("--no-code-change", action="store_true", help=argparse.SUPPRESS)
    parser.add_argument(
        "--experiment-group-id",
        metavar="UUID",
        help=(
            "Required, except with --dry-run, --resume or "
            "--skip-experiment-group: the experiment group "
            "this run belongs to, one series of experiments testing one thing. "
            "Reuse the id of the group whose runs test the same thing, or pass "
            "a new UUID with --experiment-group-name, named after what this run "
            "tests, to start a group."
        ),
    )
    parser.add_argument(
        "--experiment-group-name",
        metavar="NAME",
        help=(
            "Name the experiment group after what this run tests, when this run "
            "creates it or it has no name yet. A group that already has a name "
            "keeps it. Requires --experiment-group-id."
        ),
    )
    parser.add_argument(
        "--skip-experiment-group",
        action="store_true",
        dest="skip_experiment_group",
        help=(
            "Run without an experiment group, for scripts and schedules whose "
            "runs should not be grouped. Cannot be combined with "
            "--experiment-group-id or --experiment-group-name."
        ),
    )
    parser.add_argument(
        "--agent-session-id",
        metavar="ID",
        help=(
            "The coding agent session that launched this run, stored on the "
            "experiment. Defaults to CLAUDE_CODE_SESSION_ID, CODEX_THREAD_ID or "
            "AGENT_SESSION_ID, the first one set."
        ),
    )
    parser.add_argument(
        "--baseline-experiment-id",
        metavar="UUID|original-traces",
        help=(
            "Compare this run against that earlier experiment. Defaults to the "
            "last matching experiment on the trace function's baseline branch, "
            "then to the original traces. Pass original-traces to always "
            "compare against the original traces."
        ),
    )
    parser.add_argument(
        "--only-with-assertions",
        action="store_true",
        dest="only_with_assertions",
    )
    parser.add_argument(
        "--only-drafts",
        action="store_true",
        dest="only_drafts",
        help=(
            "Run only traces carrying a draft assertion. With "
            "--dataset-ids the run is recorded as a subset of the dataset."
        ),
    )
    parser.add_argument(
        "--category-ids",
        dest="category_ids",
        type=_comma_separated,
        metavar="id1,id2",
        help=(
            "With --trace-ids or --dataset-ids: run only the traces carrying "
            "a confirmed assertion in one of these categories. Which "
            "assertions are judged stays the same."
        ),
    )
    parser.add_argument(
        "--skip-assertion-judging",
        action="store_true",
        dest="skip_assertion_judging",
        help="don't judge confirmed assertions on each run; judging is on by default and costs model calls",
    )
    parser.add_argument(
        "--judge-assertions",
        action="store_true",
        dest="judge_assertions",
        help="deprecated: judging is on by default",
    )
    parser.add_argument("--mock", choices=("none", "all", "marked"))
    parser.add_argument(
        "--db-branch",
        "--no-db-branch",
        nargs=0,
        action=_RemovedDbBranchFlag,
        help=argparse.SUPPRESS,
    )
    parser.add_argument("--params")
    parser.add_argument("--param", action="append", default=[])
    parser.add_argument("--dry-run", action="store_true", dest="dry_run")
    parser.add_argument(
        "--fail-on-error",
        action="store_true",
        dest="fail_on_error",
        help=(
            "Exit 1 after printing the result when any scenario run errored. "
            "Under --dry-run, items whose inputs failed to resolve count."
        ),
    )
    parser.add_argument("--attempts", type=_attempt_count)
    parser.add_argument("--seed")
    parser.add_argument(
        "--resume",
        metavar="EXPERIMENT_ID",
        help=(
            "Continue this experiment: run only the traces and attempts that "
            "did not finish, and keep the ones that did. The traces and "
            "attempts come from the experiment, so selection flags are refused."
        ),
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help=(
            "With --resume, continue even when the experiment had activity in "
            "the last two minutes or its code change differs."
        ),
    )
    parser.add_argument(
        "--retry-errored",
        action="store_true",
        help=(
            "With --resume, also re-run the items that errored, in the same "
            "experiment, replacing their errored results."
        ),
    )
    parser.add_argument(
        "--livekit-sessions",
        type=_comma_separated,
        help=(
            "LiveKit Cloud session IDs (RM_...) of calls to import and run, "
            "comma separated, through an entry that integration.simulate_call() "
            "made. Each call is imported first, as bitfab-import-livekit "
            "--session does (a call imported before keeps its trace), then "
            "run with any --trace-ids. Needs the lk CLI signed in with the "
            "admin role on the project."
        ),
    )
    parser.add_argument(
        "--livekit-project",
        help="With --livekit-sessions, the lk project to read from.",
    )
    parser.add_argument("--execute-item", help=argparse.SUPPRESS)
    return parser


_CLI_INVOCATION_SKIPPED = frozenset(
    {"help", "seed", "execute_item", "livekit_sessions", "livekit_project"}
)


def _cli_flag_value(dest: str, value: Any) -> Any:
    if dest == "param":
        return [raw.partition("=")[0] for raw in value]
    return value


def _cli_invocation_flags(
    parser: argparse.ArgumentParser, args: argparse.Namespace
) -> dict[str, Any]:
    flags: dict[str, Any] = {}
    for action in parser._actions:
        if not action.option_strings or action.dest in _CLI_INVOCATION_SKIPPED:
            continue
        value = getattr(args, action.dest, None)
        if value is None or value == parser.get_default(action.dest):
            continue
        name = action.option_strings[0].lstrip("-")
        if action.nargs == 0:
            if value == action.const:
                flags[name] = True
            continue
        flags[name] = _cli_flag_value(action.dest, value)
    return flags


_RESUME_REFUSED_FLAGS = (
    ("trace_ids", "--trace-ids"),
    ("livekit_sessions", "--livekit-sessions"),
    ("scenario_ids", "--scenario-ids"),
    ("dataset_ids", "--dataset-ids"),
    ("limit", "--limit"),
    ("attempts", "--attempts"),
    ("only_with_assertions", "--only-with-assertions"),
    ("only_drafts", "--only-drafts"),
    ("category_ids", "--category-ids"),
    ("dry_run", "--dry-run"),
)

_RESUME_FIXED_OPTIONS = (
    "limit",
    "trace_ids",
    "scenario_ids",
    "dataset_id",
    "dataset_ids",
    "only_with_assertions",
    "only_drafts",
    "category_ids",
    "attempts",
    "dry_run",
)


def _refuse_selection_flags_with_resume(args: argparse.Namespace) -> None:
    if args.force and args.resume is None:
        raise ValueError("--force only applies to --resume <experiment ID>.")
    if args.retry_errored and args.resume is None:
        raise ValueError("--retry-errored only applies to --resume <experiment ID>.")
    if args.resume is None:
        return
    passed = [
        flag
        for name, flag in _RESUME_REFUSED_FLAGS
        if getattr(args, name) not in (None, False)
    ]
    if passed:
        raise ValueError(
            f"--resume continues experiment {args.resume} with the traces "
            "and attempts it was started with, so it cannot be combined "
            f"with {', '.join(passed)}. Drop them, or start a new run."
        )


def _resume_command(args: argparse.Namespace, experiment_id: str) -> str:
    context = child_command_context()
    registry_path = (
        shlex.quote(str(context["registry_path"])) if context is not None else "<path>"
    )
    carried: list[str] = ["--code-change", args.code_change]
    if args.code_change_file is not None:
        carried += ["--code-change-file", args.code_change_file]
    if args.code_change_base is not None:
        carried += ["--code-change-base", args.code_change_base]
    if args.mock is not None:
        carried += ["--mock", args.mock]
    if args.params is not None:
        carried += ["--params", args.params]
    for param in args.param:
        carried += ["--param", param]
    return " ".join(
        [
            "Resume with: bitfab-run-scenarios --registry",
            registry_path,
            shlex.quote(args.pipeline),
            *(shlex.quote(arg) for arg in carried),
            "--resume",
            shlex.quote(experiment_id),
            *(["--retry-errored"] if args.retry_errored else []),
        ]
    )


SIGINT_EXIT_CODE = 128 + signal.SIGINT
_INTERRUPT_EXIT_CODES: dict[ReplayInterruptSignal, int] = {
    "SIGINT": SIGINT_EXIT_CODE,
    "SIGTERM": 128 + signal.SIGTERM,
}


def _exit_on_interrupt(
    stderr: TextIO, args: argparse.Namespace, interrupted_experiment_ids: list[str]
) -> Callable[[ReplayInterrupt], None]:
    def on_interrupt(interrupt: ReplayInterrupt) -> None:
        experiment_id = interrupt["experiment_id"]
        interrupted_experiment_ids.append(experiment_id)
        print(
            f"{describe_replay_interrupt(experiment_id, interrupt['marked_interrupted'])} "
            f"{_resume_command(args, experiment_id)}",
            file=stderr,
        )
        raise SystemExit(_INTERRUPT_EXIT_CODES[interrupt["signal"]])

    return on_interrupt


def _parse_seed_cases(raw: str, path: str) -> list[dict[str, Any]]:
    stripped = raw.strip()
    if not stripped:
        raise ValueError(f"Seed file '{path}' is empty.")
    if stripped.startswith("["):
        values = json.loads(stripped)
    else:
        values = [json.loads(line) for line in stripped.splitlines() if line.strip()]

    cases: list[dict[str, Any]] = []
    for index, value in enumerate(values):
        if not isinstance(value, dict):
            raise ValueError(
                f'Seed case {index} in {path!r} must be an object with an "input" array.'
            )
        if not isinstance(value.get("input"), list):
            raise ValueError(
                f'Seed case {index} in {path!r} is missing an "input" array. '
                "Wrap a single argument as [arg]."
            )
        if "expected" in value:
            raise ValueError(
                f'Seed case {index} in {path!r} carries "expected", which seeding '
                "does not record: the case is run once and its output is what the "
                "run produced. Remove the field."
            )
        cases.append(value)
    return cases


def _parse_seed_scenarios(raw: str, path: str) -> list[dict[str, Any]]:
    stripped = raw.strip()
    if not stripped:
        raise ValueError(f"Seed file '{path}' is empty.")
    if stripped.startswith("["):
        entries = [
            (f"Entry {index}", value)
            for index, value in enumerate(json.loads(stripped))
        ]
    else:
        entries = [
            (f"Line {number}", json.loads(line))
            for number, line in enumerate(raw.splitlines(), start=1)
            if line.strip()
        ]

    return [_seed_scenario_entry(where, value, path) for where, value in entries]


def _seed_scenario_entry(where: str, value: Any, path: str) -> dict[str, Any]:
    if isinstance(value, str):
        value = {"description": value}
    if not isinstance(value, dict):
        raise ValueError(
            f"{where} of {path!r} must be an object, or a string holding only "
            "the scenario's description."
        )
    description = value.get("description")
    if not isinstance(description, str) or not description.strip():
        raise ValueError(
            f'{where} of {path!r} is missing a "description". Every scenario '
            "needs a description."
        )
    name = value.get("name")
    if name is not None and (not isinstance(name, str) or not name.strip()):
        raise ValueError(
            f'{where} of {path!r} has a blank "name". Remove it, or give the '
            "scenario a title."
        )
    if "input" in value and not isinstance(value["input"], list):
        raise ValueError(
            f'{where} of {path!r} has an "input" that is not an array. '
            "Wrap a single argument as [arg]."
        )
    if "kwargs" in value and not isinstance(value["kwargs"], dict):
        raise ValueError(f'{where} of {path!r} has "kwargs" that is not an object.')
    external_id = value.get("externalId")
    if external_id is not None and (
        not isinstance(external_id, str) or not external_id.strip()
    ):
        raise ValueError(
            f'{where} of {path!r} has an "externalId" that is not a non-empty string.'
        )
    if "expected" in value:
        raise ValueError(
            f'{where} of {path!r} carries "expected", which a scenario does '
            "not record: nothing runs until the scenario is run. Remove the field."
        )
    return value


def _resolve_registry_options(
    registration: ReplayRegistration, params: Mapping[str, Any]
) -> dict[str, Any]:
    options = dict(registration.options)
    if registration.options_factory is not None:
        dynamic_options = registration.options_factory(
            ReplayRegistryContext(params=params)
        )
        if not isinstance(dynamic_options, dict):
            raise ValueError("Scenario registry options_factory must return a dict.")
        _validate_registry_options(dynamic_options)
        options.update(dynamic_options)
    return options


def _given_sandboxes(
    sandboxes: Sequence[Sandbox] | Mapping[str, SandboxSetting] | None,
) -> dict[str, Any]:
    return {} if sandboxes is None else {"sandboxes": sandboxes}


def seed_from_registry(
    registry: ScenarioRegistry,
    pipeline: str,
    cases: Sequence[Mapping[str, Any]],
    *,
    sandboxes: Sequence[Sandbox] | Mapping[str, SandboxSetting] | None = None,
) -> dict[str, Any]:
    """Run each case once through an already-registered pipeline and record it.

    The registration is the point: it already holds the client, the exact
    callable production invokes, and the trace function key a run selects by,
    so a seeded case lands as an original of the function the later scenario run
    selects. A case's ``input`` and ``kwargs`` are the call itself, recorded
    as-is. The registration's ``adapt_inputs`` applies to scenario runs and is not run
    here: it reshapes a recorded call when it is run again (with the case's
    ``metadata`` on ``ctx``), and running it on the case too would apply it
    twice to the same trace. ``sandboxes`` is passed to ``seed_trace``, and a
    service left out uses the client's own setting.
    """
    registration = registry.get(pipeline)
    trace_ids = [
        registration.client.seed_trace(
            registration.trace_function_key,
            registration.fn,
            args=list(case.get("input", [])),
            kwargs=dict(case.get("kwargs") or {}),
            metadata=case.get("metadata"),
            session_id=case.get("session_id"),
            **_given_sandboxes(sandboxes),
        )
        for case in cases
    ]
    return {
        "pipeline": pipeline,
        "traceFunctionKey": registration.trace_function_key,
        "traceIds": trace_ids,
    }


def seed_scenarios_from_registry(
    registry: ScenarioRegistry,
    pipeline: str,
    scenarios: Sequence[Mapping[str, Any]],
) -> dict[str, Any]:
    """Save each case as a scenario of a registered pipeline, without running it.

    Each case's ``input`` and ``kwargs`` are recorded as a call to the
    registered function would record them, under the trace function key
    a run selects by, with the case's ``description`` and optional
    ``name``, ``sandboxes``, ``sandboxModes``, ``trigger``, ``data``,
    ``categoryIds``, and ``externalId``. A case with an ``externalId`` already seeded for the
    function updates that scenario instead of adding one. A case with
    neither ``input`` nor ``kwargs`` is saved with no input yet. Earlier
    versions of the SDK read that as a call with no arguments, which is now
    written ``"input": []``.
    """
    registration = registry.get(pipeline)
    seeded = [
        registration.client._seed_scenario(
            registration.trace_function_key,
            **_seed_scenario_call(scenario),
            name=scenario.get("name"),
            description=scenario["description"],
            sandboxes=scenario.get("sandboxes"),
            sandbox_modes=scenario.get("sandboxModes"),
            trigger=scenario.get("trigger"),
            data=scenario.get("data"),
            category_ids=scenario.get("categoryIds"),
            external_id=scenario.get("externalId"),
        )
        for scenario in scenarios
    ]
    return {
        "pipeline": pipeline,
        "traceFunctionKey": registration.trace_function_key,
        "scenarioIds": [entry["id"] for entry in seeded],
        "outcomes": [entry["outcome"] for entry in seeded],
    }


def _seed_scenario_call(scenario: Mapping[str, Any]) -> dict[str, Any]:
    if "input" not in scenario and "kwargs" not in scenario:
        return {"args": None, "kwargs": None}
    return {
        "args": list(scenario.get("input") or []),
        "kwargs": dict(scenario.get("kwargs") or {}),
    }


def reseed_from_registry(
    registry: ScenarioRegistry,
    pipeline: str,
    trace_ids: Sequence[str],
    *,
    sandboxes: Sequence[Sandbox] | Mapping[str, SandboxSetting] | None = None,
) -> dict[str, Any]:
    registration = registry.get(pipeline)
    reseeded = [
        registration.client.reseed_trace(
            registration.trace_function_key,
            registration.fn,
            trace_id=trace_id,
            **_given_sandboxes(sandboxes),
        )
        for trace_id in trace_ids
    ]
    return {
        "pipeline": pipeline,
        "traceFunctionKey": registration.trace_function_key,
        "reseeded": [
            {
                "traceId": entry["trace_id"],
                "previousRunTraceId": entry["previous_run_trace_id"],
            }
            for entry in reseeded
        ],
    }


_MAX_TRACES_PER_SCENARIO_REQUEST = 100


def _seed_scenarios_from_traces(
    registry: ScenarioRegistry,
    pipeline: str,
    trace_ids: Sequence[str],
) -> dict[str, Any]:
    registration = registry.get(pipeline)
    scenarios: list[dict[str, Any]] = []
    for start in range(0, len(trace_ids), _MAX_TRACES_PER_SCENARIO_REQUEST):
        response = registration.client.http_client.seed_scenarios_from_traces(
            registration.trace_function_key,
            list(trace_ids[start : start + _MAX_TRACES_PER_SCENARIO_REQUEST]),
        )
        scenarios.extend(response["scenarios"])
    return {
        "pipeline": pipeline,
        "traceFunctionKey": registration.trace_function_key,
        "scenarios": scenarios,
    }


def _seed_parser(registry: ScenarioRegistry) -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="bitfab-seed",
        description=(
            "Seed cases, or make scenarios from traces, through a registered pipeline"
        ),
    )
    parser.add_argument("pipeline", help=_pipeline_help(registry))
    source = parser.add_mutually_exclusive_group()
    source.add_argument(
        "--from-trace",
        dest="from_trace",
        type=_comma_separated,
        help=(
            "Make a scenario from each of these traces, which runs with the "
            "trace's recorded inputs. A trace that already has a scenario keeps "
            "it. Nothing runs and no trace is recorded: run the scenarios with "
            "bitfab-run-scenarios --scenario-ids. A trace another function "
            "recorded, or one that is the outcome of a scenario run, is refused."
        ),
    )
    source.add_argument(
        "--cases",
        "--seed",
        dest="cases",
        help=(
            "Seed new cases from a JSON or JSONL file. Each case runs once "
            "through the registered function and is recorded as an original."
        ),
    )
    parser.add_argument(
        "--without-sandbox",
        dest="without_sandbox",
        type=_comma_separated,
        metavar="SERVICES",
        help=(
            "With --cases, run without the client's sandboxes for these services "
            "(comma separated), so their calls reach the real service. Needed "
            "for postgres when the client turns it on, since a seed refuses it."
        ),
    )
    parser.add_argument(
        "--scenarios",
        nargs="?",
        const=True,
        default=False,
        metavar="PATH",
        help=(
            "Save scenarios instead of running cases. Given a path, read the "
            "scenarios from it: a LiveKit scenarios file (.yaml or .yml, as lk "
            "agent simulate reads) seeds each of its scenarios as the call's "
            "input, named by its label and described by its agent_expectations, "
            "and seeding the file again updates the same scenarios by their id "
            "instead of adding more. "
            "With --cases, save each case as a scenario instead of running it. "
            'Each case is an object with a "description" (only the situation '
            "the run starts in, never what the agent did or should do), plus "
            "optional "
            '"name", "input" array, "kwargs", "sandboxes" (each sandbox\'s '
            'starting state, by sandbox name), "sandboxModes" (the sandboxes '
            "it runs with, by sandbox name: a mode name, or true for the "
            'default mode), "trigger", "data", and '
            '"categoryIds", and "externalId" (your own stable name for the '
            "scenario: seeding the same one again updates it instead of adding "
            "another). A case can also be a plain string, which is its "
            'description. A case with no "input" and no "kwargs" is saved '
            "with no input yet, and is left out of runs until one is "
            "written. The function's parameters are sent to Bitfab first, so "
            "inputs can be written for it. Nothing runs and no trace is "
            "recorded; run them with --scenario-ids."
        ),
    )
    return parser


def run_seed_cli(
    registry: ScenarioRegistry,
    argv: list[str] | None = None,
    *,
    stdout: TextIO = sys.stdout,
    stderr: TextIO = sys.stderr,
) -> dict[str, Any]:
    """Run the SDK-owned seed command against a project registry."""
    parser = _seed_parser(registry)
    args = parser.parse_args(argv)
    _require_registry_entry(registry, args.pipeline, stderr)
    if isinstance(args.scenarios, str):
        if args.cases or args.from_trace:
            parser.error(
                "--scenarios PATH reads the scenarios from PATH, so leave out "
                "--cases and --from-trace."
            )
        args.cases = args.scenarios
    if args.scenarios and not args.cases:
        parser.error("--scenarios goes with --cases, or takes a path.")
    if not args.cases and not args.from_trace:
        parser.error("pass --from-trace, --cases, or --scenarios PATH.")
    if args.without_sandbox and (args.from_trace or args.scenarios):
        parser.error("--without-sandbox goes with --cases: nothing else runs.")
    if args.from_trace:
        return _seed_scenarios_from_traces_cli(
            registry, args.pipeline, args.from_trace, stdout=stdout, stderr=stderr
        )
    if args.scenarios:
        return _seed_scenarios_cli(registry, args, stdout=stdout, stderr=stderr)
    cases = _parse_seed_cases(Path(args.cases).read_text(encoding="utf-8"), args.cases)
    print(
        f'[seed] Running {len(cases)} case(s) through "{args.pipeline}"...',
        file=stderr,
    )
    result = seed_from_registry(
        registry,
        args.pipeline,
        cases,
        sandboxes=(
            dict.fromkeys(args.without_sandbox, False) if args.without_sandbox else None
        ),
    )
    trace_ids = result["traceIds"]
    preview = ",".join(trace_ids[:3]) + (",..." if len(trace_ids) > 3 else "")
    print(
        f'[seed] Recorded {len(trace_ids)} trace(s) for "{result["traceFunctionKey"]}". '
        f"Run them with --trace-ids {preview}",
        file=stderr,
    )
    print(json.dumps(result, indent=2), file=stdout)
    return result


def _seed_scenarios_from_traces_cli(
    registry: ScenarioRegistry,
    pipeline: str,
    trace_ids: Sequence[str],
    *,
    stdout: TextIO,
    stderr: TextIO,
) -> dict[str, Any]:
    print(
        f'[seed] Making scenarios from {len(trace_ids)} trace(s) of "{pipeline}"...',
        file=stderr,
    )
    result = _seed_scenarios_from_traces(registry, pipeline, trace_ids)
    for entry in result["scenarios"]:
        print(
            f"[seed] Created scenario {entry['scenarioId']} from trace {entry['traceId']}"
            if entry["created"]
            else f"[seed] Trace {entry['traceId']} already has scenario {entry['scenarioId']}",
            file=stderr,
        )
    scenario_ids = list(
        dict.fromkeys(entry["scenarioId"] for entry in result["scenarios"])
    )
    print(
        "[seed] Nothing ran and no trace was recorded. Each scenario runs with "
        "its trace's recorded inputs. Run them with --scenario-ids "
        + ",".join(scenario_ids),
        file=stderr,
    )
    print(json.dumps(result, indent=2), file=stdout)
    return result


def _seed_scenarios_cli(
    registry: ScenarioRegistry,
    args: argparse.Namespace,
    *,
    stdout: TextIO,
    stderr: TextIO,
) -> dict[str, Any]:
    raw = Path(args.cases).read_text(encoding="utf-8")
    scenarios = (
        read_livekit_scenarios(raw, args.cases)
        if is_yaml_path(args.cases)
        else _parse_seed_scenarios(raw, args.cases)
    )
    _send_seeded_signature(args.pipeline, registry.get(args.pipeline), stderr)
    print(
        f'[seed] Seeding {len(scenarios)} scenario(s) into "{args.pipeline}"...',
        file=stderr,
    )
    result = seed_scenarios_from_registry(registry, args.pipeline, scenarios)
    scenario_ids = result["scenarioIds"]
    for scenario, scenario_id, outcome in zip(
        scenarios, scenario_ids, result["outcomes"], strict=True
    ):
        label = scenario.get("name") or scenario["description"]
        no_inputs = "" if _has_inputs(scenario) else " (no inputs yet)"
        print(
            f"[seed] {SEED_OUTCOME_VERBS.get(outcome, 'Saved')} scenario "
            f"{scenario_id}: {label}{no_inputs}",
            file=stderr,
        )
    print(_seed_scenarios_next_step(scenarios, scenario_ids), file=stderr)
    print(json.dumps(result, indent=2), file=stdout)
    return result


SEED_OUTCOME_VERBS = {
    "created": "Created",
    "updated": "Updated",
    "unchanged": "Kept unchanged",
}

GIVE_SCENARIO_INPUTS = (
    "To give a scenario its inputs, open it in Bitfab and press Generate inputs, or "
    "have a coding agent use save_scenario or generate_scenario"
)


def _has_inputs(scenario: Mapping[str, Any]) -> bool:
    return "input" in scenario or "kwargs" in scenario


def _seed_scenarios_next_step(
    scenarios: Sequence[Mapping[str, Any]], scenario_ids: Sequence[str]
) -> str:
    pairs = list(zip(scenarios, scenario_ids, strict=True))
    with_inputs = [sid for scenario, sid in pairs if _has_inputs(scenario)]
    without_inputs = [sid for scenario, sid in pairs if not _has_inputs(scenario)]
    if not without_inputs:
        preview = ",".join(scenario_ids[:3]) + (",..." if len(scenario_ids) > 3 else "")
        return f"[seed] Run them with --scenario-ids {preview}"
    if not with_inputs:
        return (
            "[seed] None of these scenarios has inputs yet, so a run would skip "
            f"them. {GIVE_SCENARIO_INPUTS}. Then run them with --scenario-ids "
            f"{','.join(scenario_ids)}"
        )
    return (
        "[seed] Run the scenarios with inputs with --scenario-ids "
        f"{','.join(with_inputs)}. These have no inputs yet, so a run would skip "
        f"them: {','.join(without_inputs)}. {GIVE_SCENARIO_INPUTS}."
    )


def _send_seeded_signature(
    name: str, registration: ReplayRegistration, stderr: TextIO
) -> None:
    if runs_elsewhere_than_this_process(registration.fn) is not None:
        return
    [outcome] = register_functions(
        [(name, registration.trace_function_key, registration.fn, registration.client)]
    )
    if outcome["status"] == "not sent":
        print(
            f'[seed] Warning: the parameters of "{name}" were not sent to Bitfab '
            f"({outcome['reason']}). Seeding goes on.",
            file=stderr,
        )
        return
    print(f"[seed] Parameters: {describe_registered_function(outcome)}", file=stderr)


def _load_code_change(path: str | None) -> dict[str, Any] | None:
    if path is None:
        return None
    value = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(value, dict) or not isinstance(value.get("description"), str):
        raise ValueError(
            f"Invalid --code-change-file '{path}': expected {{ description, files }}."
        )
    if not isinstance(value.get("files"), list):
        raise ValueError(
            f"Invalid --code-change-file '{path}': expected {{ description, files }}."
        )
    return value


def _parse_parameter(raw: str) -> tuple[str, Any]:
    key, separator, value = raw.partition("=")
    key = key.strip()
    if not separator or not key:
        raise ValueError(
            f"Invalid --param '{raw}': expected a non-empty name=value pair."
        )
    try:
        return key, json.loads(value)
    except json.JSONDecodeError:
        return key, value


def _load_parameters(path: str | None, raw_parameters: list[str]) -> dict[str, Any]:
    params: dict[str, Any] = {}
    if path is not None:
        value = json.loads(Path(path).read_text(encoding="utf-8"))
        if not isinstance(value, dict):
            raise ValueError(f"Invalid --params file '{path}': expected a JSON object.")
        params.update(value)
    for raw in raw_parameters:
        key, value = _parse_parameter(raw)
        params[key] = value
    return params


def _render_summary(pipeline: str, result: ReplayResult, stderr: TextIO) -> None:
    same = 0
    changed = 0
    errors = 0
    carried_over = 0
    comparable = 0
    for item in result["items"]:
        if item.get("carried_over"):
            carried_over += 1
            continue
        if item.get("original_trace_id"):
            comparable += 1
        if item["error"] is not None:
            errors += 1
        elif not item.get("original_trace_id"):
            continue
        elif item["result"] == item["original_output"]:
            same += 1
        else:
            changed += 1

    print("\n─── Summary ───", file=stderr)
    print(f"  Pipeline: {pipeline}", file=stderr)
    print(f"  Ran:      {len(result['items']) - carried_over}", file=stderr)
    if carried_over > 0:
        print(f"  Finished before resume: {carried_over}", file=stderr)
    if comparable > 0:
        print(f"  Same:     {same}", file=stderr)
        print(f"  Changed:  {changed}", file=stderr)
    if errors > 0:
        print(f"  Errors:   {errors}", file=stderr)
    skipped = len(result.get("skipped_scenarios") or [])
    if skipped > 0:
        print(
            f"  Skipped:  {_count_of(skipped, 'scenario')} "
            "(each reason is printed above)",
            file=stderr,
        )
    print(f"\n  {result['experiment_url']}", file=stderr)


def _exit_if_items_errored(result: ReplayResult, dry_run: bool, stderr: TextIO) -> None:
    items = [item for item in result["items"] if not item.get("carried_over")]
    errored = sum(1 for item in items if item["error"] is not None)
    if errored == 0:
        return
    noun = "resolved items" if dry_run else "items"
    print(
        f"[replay] {errored} of {len(items)} {noun} errored; "
        "exiting 1 because of --fail-on-error",
        file=stderr,
    )
    raise SystemExit(1)


def _render_dry_run(pipeline: str, result: ReplayResult, stderr: TextIO) -> None:
    print("\n─── Dry run ───", file=stderr)
    print(f"  Pipeline: {pipeline}", file=stderr)
    print(f"  Resolved: {len(result['items'])} (nothing was executed)", file=stderr)
    for item in result["items"]:
        print(f"\n  {_item_source(item)}", file=stderr)
        print(f"    args: {json.dumps(item['input'], default=str)}", file=stderr)
    # Current servers record no experiment for a dry run; an older one still does.
    if result["experiment_url"] is not None:
        print(f"\n  {result['experiment_url']}", file=stderr)


_CHILD_OPTION_NAMES = (
    "mock",
    "mock_override",
    "sandboxes",
    "sandbox_modes",
    "adapt_inputs",
    "db_branch",
    "dry_run",
)


def _item_source(item: Mapping[str, Any]) -> str | None:
    return item.get("original_trace_id") or item.get("scenario_id")


def _item_label(item: Mapping[str, Any]) -> str:
    return f"{_item_source(item)}#{item.get('attempt')}"


def _report_item_finish_in_child_process(
    callback: Callable[[ReplayItemFinishEvent], None],
    experiment_id: str,
    item: ReplayItem,
    stderr: TextIO,
    hook_error_path: str | None = None,
) -> None:
    try:
        callback(
            ReplayItemFinishEvent(
                experiment_id=experiment_id, test_run_id=experiment_id, item=item
            )
        )
        return
    except Exception as error:
        message = (
            "[replay] on_item_finish_in_child_process failed for "
            f"{_item_label(item)}: {error}"
        )
    print(message, file=stderr)
    if hook_error_path is None:
        return
    with contextlib.suppress(OSError):
        Path(hook_error_path).write_text(f"{message}\n", encoding="utf-8")


_DELIVERY_LOGGER_NAMES = ("bitfab.otel", "bitfab.http", "bitfab.replay")


class _DeliveryProblems(logging.Handler):
    def __init__(self) -> None:
        super().__init__(logging.WARNING)
        self.counts: dict[str, int] = {}

    def add(self, message: str) -> None:
        with self.lock:
            self.counts[message] = self.counts.get(message, 0) + 1

    def emit(self, record: logging.LogRecord) -> None:
        message = record.getMessage()
        if record.exc_info is not None and record.exc_info[1] is not None:
            message = f"{message}: {record.exc_info[1]}"
        self.add(message)
        if not logging.getLogger().handlers and logging.lastResort is not None:
            logging.lastResort.handle(record)

    def __enter__(self) -> _DeliveryProblems:
        for name in _DELIVERY_LOGGER_NAMES:
            logging.getLogger(name).addHandler(self)
        return self

    def __exit__(self, *exc: object) -> None:
        for name in _DELIVERY_LOGGER_NAMES:
            logging.getLogger(name).removeHandler(self)

    def report(self, label: str) -> str:
        with self.lock:
            counts = list(self.counts.items())
        return "".join(
            f"[replay] span delivery problem for {label}: {message}"
            + (f" (x{count})" if count > 1 else "")
            + "\n"
            for message, count in counts
        )


def _not_a_skipped_scenario_warning(record: logging.LogRecord) -> bool:
    return not str(record.msg).startswith(SKIPPED_SCENARIO_WARNING)


@contextlib.contextmanager
def _skipped_scenario_warnings_left_to_the_command() -> Iterator[None]:
    replay_logger = logging.getLogger("bitfab.replay")
    replay_logger.addFilter(_not_a_skipped_scenario_warning)
    try:
        yield
    finally:
        replay_logger.removeFilter(_not_a_skipped_scenario_warning)


def _report_experiment_start(
    stderr: TextIO, started_experiment_ids: list[str]
) -> Callable[[ReplayExperimentStart], None]:
    def on_experiment_start(experiment: ReplayExperimentStart) -> None:
        started_experiment_ids.append(experiment["experiment_id"])
        print(
            f"[replay] Experiment {experiment['experiment_id']}: "
            f"{experiment['experiment_url']}",
            file=stderr,
        )

    return on_experiment_start


def _chain_item_finish(
    reporter: Callable[[ReplayItemFinishProgress], None],
    registry_callback: Callable[[ReplayItemFinishProgress], None] | None,
    stderr: TextIO,
) -> Callable[[ReplayItemFinishProgress], None]:
    if registry_callback is None:
        return reporter

    def on_item_finish(progress: ReplayItemFinishProgress) -> None:
        reporter(progress)
        try:
            registry_callback(progress)
        except Exception as error:
            print(
                "[replay] on_item_finish failed for "
                f"{_item_label(progress['item'])}: {error}",
                file=stderr,
            )

    return on_item_finish


def _run_assigned_item(
    registration: ReplayRegistration,
    options: dict[str, Any],
    assignment_path: str,
    on_item_finish_in_child_process: Callable[[ReplayItemFinishEvent], None] | None,
    delivery_timeout: float | None,
    *,
    stdout: TextIO,
    stderr: TextIO,
) -> ReplayItem:
    from bitfab.http import flush_traces

    assignment = json.loads(Path(assignment_path).read_text(encoding="utf-8"))
    if "db_branch" in assignment:
        options = {**options, "db_branch": assignment["db_branch"]}
    dry_run = bool(options.get("dry_run"))
    if delivery_timeout is None:
        delivery_timeout = _REPLAY_PERSISTENCE_TIMEOUT_SECONDS
    with _DeliveryProblems() as problems:
        item = execute_replay_item(
            registration.client,
            registration.fn,
            trace_function_key=registration.trace_function_key,
            experiment_id=assignment["experiment_id"],
            server_item=assignment["server_item"],
            replayed_trace_id=assignment["replayed_trace_id"],
            attempt=assignment["attempt"],
            delivery_timeout=delivery_timeout,
            **{name: options[name] for name in _CHILD_OPTION_NAMES if name in options},
        )
        serialized = serialize_replay_item(item)
        result_path = Path(assignment["result_path"])
        partial_path = result_path.with_name(f"{result_path.name}.partial")
        partial_path.write_text(serialized, encoding="utf-8")
        partial_path.replace(result_path)
        print(serialized, file=stdout)
        if on_item_finish_in_child_process is not None:
            _report_item_finish_in_child_process(
                on_item_finish_in_child_process,
                assignment["experiment_id"],
                item,
                stderr,
                assignment.get("hook_error_path"),
            )
        if not dry_run and not flush_traces(delivery_timeout):
            problems.add(
                "delivery was not confirmed within child_delivery_timeout "
                f"({delivery_timeout:g}s). Spans that failed or were still "
                "sending when the child exited may never reach Bitfab."
            )
    delivery_error_path = assignment.get("delivery_error_path")
    report = problems.report(_item_label(item))
    if report:
        print(report, end="", file=stderr)
        if delivery_error_path is not None:
            with contextlib.suppress(OSError):
                Path(delivery_error_path).write_text(report, encoding="utf-8")
    return item


@dataclass(frozen=True)
class _AssertionNarrowing:
    only_with_assertions: bool = False
    only_drafts: bool = False
    category_ids: list[str] | None = None

    def narrows_to_confirmed_assertions(self) -> bool:
        return self.only_with_assertions or self.category_ids is not None

    def narrows(self) -> bool:
        return self.narrows_to_confirmed_assertions() or self.only_drafts

    def keeps(self, assertions: list[dict[str, Any]]) -> bool:
        if self.narrows_to_confirmed_assertions() and not _has_confirmed_assertion(
            assertions, self.category_ids
        ):
            return False
        return not self.only_drafts or _has_draft_assertion(assertions)

    def no_match_message(self) -> str:
        if self.only_drafts:
            return "No traces with a draft assertion matched this selection."
        if self.category_ids is None:
            return "No traces with confirmed assertions matched this selection."
        return (
            "No traces with a confirmed assertion in the given "
            "categories matched this selection."
        )


def _has_draft_assertion(assertions: list[dict[str, Any]]) -> bool:
    return any(assertion.get("status") == "draft" for assertion in assertions)


def _has_confirmed_assertion(
    assertions: list[dict[str, Any]], category_ids: list[str] | None
) -> bool:
    return any(
        assertion.get("status") == "confirmed"
        and (category_ids is None or assertion.get("category_id") in category_ids)
        for assertion in assertions
    )


def _bound_trace_ids(
    client: Bitfab,
    trace_ids: list[str],
    limit: int,
    narrowing: _AssertionNarrowing,
) -> list[str]:
    if not isinstance(limit, int) or isinstance(limit, bool) or limit < 1:
        raise ValueError("limit must be a positive integer.")
    if not narrowing.narrows() or limit >= len(trace_ids):
        return trace_ids[:limit]
    selected = []
    for trace_id in trace_ids:
        result = client.traces.get_assertions(trace_id)
        if result["inheritedFrom"] is None and narrowing.keeps(result["assertions"]):
            selected.append(trace_id)
            if len(selected) == limit:
                break
    if not selected:
        raise ValueError(narrowing.no_match_message())
    return selected


def _pinned_dataset_members(
    client: Bitfab,
    dataset_ids: list[str],
    limit: int,
    narrowing: _AssertionNarrowing,
) -> list[str] | None:
    members = sorted(
        {
            trace_id
            for dataset_id in dataset_ids
            for trace_id in client.datasets.list_traces(dataset_id)["traceIds"]
        }
    )
    if limit >= len(members):
        return None
    if limit > _MAX_PINNED_TRACE_IDS:
        raise ValueError(
            f"Bounding a dataset run to {limit} names one trace ID per "
            f"item, and a run accepts at most "
            f"{_MAX_PINNED_TRACE_IDS}. Drop the limit to run every "
            "selected dataset in full."
        )
    return _bound_trace_ids(client, members, limit, narrowing)


def _require_code_change(args: argparse.Namespace) -> None:
    if args.no_code_change:
        raise ValueError("--no-code-change was replaced by --code-change skip.")
    if args.code_change is None:
        raise ValueError(
            f"--code-change is required: {CODE_CHANGE_CHOICES}. "
            '"ref" takes the branch or commit from --code-change-base, and '
            '"manual" takes the edits from --code-change-file PATH.'
        )
    if not is_code_change_type(args.code_change):
        raise ValueError(
            f"Unknown --code-change '{args.code_change}'. Pass {CODE_CHANGE_CHOICES}. "
            "A file of edits goes in --code-change manual --code-change-file PATH."
        )
    if (args.code_change == "manual") != (args.code_change_file is not None):
        raise ValueError(
            "--code-change-file goes with --code-change manual, and "
            "--code-change manual needs --code-change-file PATH."
        )
    if (args.code_change == "ref") != (args.code_change_base is not None):
        raise ValueError(
            "--code-change-base goes with --code-change ref, and "
            "--code-change ref needs --code-change-base BRANCH|COMMIT."
        )


def _require_experiment_group(args: argparse.Namespace) -> None:
    if args.skip_experiment_group and (
        args.experiment_group_id is not None or args.experiment_group_name is not None
    ):
        raise ValueError(
            experiment_group_skip_conflict_message(
                "--skip-experiment-group",
                "--experiment-group-id",
                "--experiment-group-name",
            )
        )
    if args.dry_run or args.resume is not None or args.skip_experiment_group:
        return
    if args.experiment_group_id is None or not args.experiment_group_id.strip():
        raise ValueError(
            experiment_group_required_message(
                "--experiment-group-id",
                "--experiment-group-name",
                "--skip-experiment-group",
            )
        )


def check_replay_arguments(argv: list[str]) -> None:
    args = _parser(None).parse_args(argv)
    if args.seed is None:
        _require_code_change(args)
        _require_experiment_group(args)
    _refuse_selection_flags_with_resume(args)


def import_livekit_sessions(
    registry: ReplayRegistry, args: argparse.Namespace, stderr: TextIO
) -> list[str]:
    if args.dry_run:
        raise ValueError(
            "--dry-run writes nothing, and --livekit-sessions imports calls. "
            "Import them first with bitfab-import-livekit --session."
        )
    if args.scenario_ids is not None:
        raise ValueError(
            "--livekit-sessions runs calls as traces, so it cannot be "
            "combined with --scenario-ids."
        )
    results, failed = import_cloud_sessions(
        livekit_integration(registry, args.pipeline),
        args.livekit_sessions,
        project=args.livekit_project,
        stderr=stderr,
    )
    replayable = [result["id"] for result in results if result["replayable"]]
    if not replayable and args.trace_ids is None:
        reason = (
            "none of them could be imported"
            if len(failed) == len(args.livekit_sessions)
            else "the other party never spoke in the ones that imported"
        )
        raise ValueError(f"None of the LiveKit sessions can be run again: {reason}.")
    return replayable


def parse_known_replay_arguments(
    registry: ReplayRegistry, argv: list[str]
) -> argparse.Namespace:
    args, _ = _parser(registry).parse_known_args(argv)
    _require_registry_entry(registry, args.pipeline, sys.stderr)
    return args


def registration_for_args(
    registry: ScenarioRegistry, argv: list[str]
) -> ReplayRegistration:
    pipeline = _parser(registry).parse_args(argv).pipeline
    _require_registry_entry(registry, pipeline, sys.stderr)
    return registry.get(pipeline)


def run_replay_cli(
    registry: ScenarioRegistry,
    argv: list[str] | None = None,
    *,
    stdout: TextIO = sys.stdout,
    stderr: TextIO = sys.stderr,
) -> ReplayResult | dict[str, Any]:
    """Run the SDK-owned scenario runner against a project registry.

    The installed ``bitfab-run-scenarios`` executable (also installed under
    its deprecated name ``bitfab-replay``) calls this after loading the registry passed through
    ``--registry``. SDK upgrades own common flags, lifecycle progress, result
    serialization, and summary output.
    """
    parser = _parser(registry)
    args = parser.parse_args(argv)
    _require_registry_entry(registry, args.pipeline, stderr)
    if args.seed is not None:
        return run_seed_cli(registry, argv, stdout=stdout, stderr=stderr)
    _require_code_change(args)
    _require_experiment_group(args)
    registration = registry.get(args.pipeline)
    options = _resolve_registry_options(
        registration, _load_parameters(args.params, args.param)
    )

    _refuse_selection_flags_with_resume(args)
    if args.livekit_sessions is not None:
        args.trace_ids = [
            *(args.trace_ids or []),
            *import_livekit_sessions(registry, args, stderr),
        ]
        args.livekit_sessions = None
    if args.resume is not None:
        for name in _RESUME_FIXED_OPTIONS:
            options.pop(name, None)
        options["resume"] = args.resume
        if args.force:
            options["force"] = True
        if args.retry_errored:
            options["retry_errored"] = True
    else:
        registry_dataset_ids = _registry_dataset_ids(options)
        options.pop("dataset_id", None)
        options.pop("dataset_ids", None)
        if registry_dataset_ids is not None:
            options["dataset_ids"] = registry_dataset_ids

        if options.get("trace_ids") is not None and registry_dataset_ids is not None:
            raise ValueError(
                "Scenario registry options trace_ids and dataset_ids select different "
                "sources and cannot be used together."
            )
        if options.get("scenario_ids") is not None and (
            options.get("trace_ids") is not None or registry_dataset_ids is not None
        ):
            raise ValueError(
                "Scenario registry option scenario_ids selects what to run on its "
                "own, so it cannot be used with trace_ids or dataset_ids."
            )
        if args.scenario_ids is not None and (
            args.trace_ids is not None or args.dataset_ids is not None
        ):
            raise ValueError(
                "--scenario-ids selects what to run on its own, so it cannot be "
                "combined with --trace-ids or --dataset-ids."
            )

        if args.scenario_ids is not None:
            options.pop("trace_ids", None)
            options.pop("dataset_ids", None)
            options["scenario_ids"] = args.scenario_ids
        elif args.trace_ids is not None:
            options.pop("scenario_ids", None)
            options.pop("dataset_ids", None)
            if args.dataset_ids is not None:
                options["dataset_ids"] = args.dataset_ids
            options["trace_ids"] = args.trace_ids
        elif args.dataset_ids is not None:
            options.pop("scenario_ids", None)
            options.pop("trace_ids", None)

        category_ids = (
            args.category_ids
            if args.category_ids is not None
            else options.get("category_ids")
        )
        narrowing = _AssertionNarrowing(
            only_with_assertions=args.only_with_assertions
            or options.get("only_with_assertions", False),
            only_drafts=args.only_drafts or options.get("only_drafts", False),
            category_ids=category_ids,
        )
        bound = args.limit if args.limit is not None else options.get("limit")
        options.pop("limit", None)
        selected_dataset_ids = args.dataset_ids or options.get("dataset_ids")
        if (
            category_ids is not None
            and options.get("trace_ids") is None
            and options.get("scenario_ids") is None
            and selected_dataset_ids is None
        ):
            raise ValueError(
                "--category-ids narrows a trace ID, scenario or dataset "
                "selection. Pass it with --trace-ids, --scenario-ids or "
                "--dataset-ids."
            )

        if options.get("scenario_ids") is not None:
            if bound is not None:
                options["scenario_ids"] = list(options["scenario_ids"])[:bound]
        elif options.get("trace_ids") is not None:
            if bound is not None:
                options["trace_ids"] = _bound_trace_ids(
                    registration.client,
                    options["trace_ids"],
                    bound,
                    narrowing,
                )
        elif selected_dataset_ids is not None:
            if bound is not None:
                pinned = _pinned_dataset_members(
                    registration.client,
                    selected_dataset_ids,
                    bound,
                    narrowing,
                )
                if pinned is not None:
                    options["trace_ids"] = pinned
        else:
            options["limit"] = bound if bound is not None else 10

    registry_scalars = {
        name for name in ("attempts", "max_concurrency") if name in options
    }
    command_values: dict[str, Any] = {
        "name": args.name,
        "notes": args.notes,
        "metadata": dict(args.metadata) if args.metadata else None,
        "max_concurrency": args.max_concurrency,
        "experiment_group_id": args.experiment_group_id,
        "experiment_group_name": args.experiment_group_name,
        "baseline_experiment_id": args.baseline_experiment_id,
        "skip_experiment_group": args.skip_experiment_group or None,
        "agent_session_id": args.agent_session_id,
        "dataset_ids": args.dataset_ids,
        "mock": args.mock,
        "attempts": args.attempts,
        "only_with_assertions": args.only_with_assertions or None,
        "only_drafts": args.only_drafts or None,
        "category_ids": args.category_ids,
        "skip_assertion_judging": args.skip_assertion_judging or None,
    }
    options.update(
        {key: value for key, value in command_values.items() if value is not None}
    )

    if args.judge_assertions:
        print(f"bitfab: {JUDGE_ASSERTIONS_DEPRECATION}", file=stderr)

    if args.dry_run:
        options["dry_run"] = True

    options["code_change"] = args.code_change
    if args.code_change_base is not None:
        options["code_change_base"] = args.code_change_base
    code_change = _load_code_change(args.code_change_file)
    if code_change is not None:
        options["code_change_description"] = code_change["description"]
        options["code_change_files"] = code_change["files"]

    concurrency = options.get("concurrency")
    if concurrency is not None:
        if not isinstance(concurrency, ReplayConcurrency):
            raise ValueError(
                "Scenario registry option concurrency must be a ReplayConcurrency."
            )
        overrides: dict[str, Any] = {}
        if args.max_concurrency is not None:
            overrides["max_concurrency"] = args.max_concurrency
        if args.attempts is not None:
            overrides["attempts"] = args.attempts
        if overrides:
            concurrency = replace(concurrency, **overrides)
        options["concurrency"] = concurrency
        # Only the flags this command merged above are dropped. A scalar the
        # REGISTRY set alongside concurrency= is left in place so replay()
        # raises on the pairing, rather than being silently outranked by the
        # object's default.
        for name in ("attempts", "max_concurrency"):
            if name not in registry_scalars:
                options.pop(name, None)

    on_item_finish_in_child_process = (
        None
        if concurrency is None or options.get("dry_run")
        else concurrency.on_item_finish_in_child_process
    )

    if args.execute_item is not None:
        return _run_assigned_item(
            registration,
            options,
            args.execute_item,
            on_item_finish_in_child_process,
            None if concurrency is None else concurrency.child_delivery_timeout,
            stdout=stdout,
            stderr=stderr,
        )

    registry_on_item_finish = (
        None if options.get("dry_run") else options.get("on_item_finish")
    )
    options["on_item_start"] = report_replay_progress
    started_experiment_ids: list[str] = []
    options["on_experiment_start"] = _report_experiment_start(
        stderr, started_experiment_ids
    )
    options["on_item_finish"] = _chain_item_finish(
        report_replay_progress, registry_on_item_finish, stderr
    )

    own_replay_options = inspect.getattr_static(
        registration.fn, "_bitfab_replay_options", None
    )
    if own_replay_options is not None:
        options = own_replay_options(options)
        concurrency = options.get("concurrency")

    if (
        concurrency is not None
        and concurrency.primitive == "process"
        and "process_launcher" not in options
    ):
        context = child_command_context()
        if context is None:
            raise ValueError(
                "concurrency primitive 'process' re-execs this command per "
                "work item, so it only runs under the installed bitfab-run-scenarios "
                "entrypoint."
            )
        options["process_launcher"] = build_process_launcher(
            registry_path=context["registry_path"],
            replay_args=context["replay_args"],
            environ=context["environ"],
            max_concurrency=concurrency.max_concurrency,
            on_item_start=options["on_item_start"],
            on_item_finish=options["on_item_finish"],
            memory_throttle=bool(concurrency.memory_throttle),
        )

    if args.resume is not None:
        print(
            f'[replay] Resuming experiment {args.resume} from "{registration.trace_function_key}"...',
            file=stderr,
        )
    else:
        attempts = (
            concurrency.attempts
            if concurrency is not None
            else options.get("attempts", 1)
        )
        attempts_note = f" x{attempts} attempts" if attempts > 1 else ""
        print(
            f'[replay] Running {_describe_selection(options)}{attempts_note} from "{registration.trace_function_key}"...',
            file=stderr,
        )

    interrupted_experiment_ids: list[str] = []
    options["on_interrupt"] = _exit_on_interrupt(
        stderr, args, interrupted_experiment_ids
    )
    try:
        with (
            cli_flags(_cli_invocation_flags(parser, args)),
            _skipped_scenario_warnings_left_to_the_command(),
        ):
            result = registration.client.replay(
                registration.trace_function_key, registration.fn, **options
            )
    except ScenarioRunError as error:
        for item in error.items:
            item_error = (
                item["trace_error"]
                or item.get("runner_error")
                or item["replay_error"]
                or item["error"]
            )
            print(f"{_item_source(item)}: {item_error}", file=stderr)
        print(f"Experiment {error.experiment_id}: {error.experiment_url}", file=stderr)
        print(_resume_command(args, error.experiment_id), file=stderr)
        raise
    except BaseException as error:
        if started_experiment_ids and not interrupted_experiment_ids:
            experiment_id = started_experiment_ids[0]
            interrupted = (
                f"[replay] Experiment {experiment_id} stopped. If it did not "
                "finish, Bitfab marks it interrupted within 15 minutes. "
                if isinstance(error, KeyboardInterrupt)
                else ""
            )
            print(
                interrupted + _resume_command(args, experiment_id),
                file=stderr,
            )
        raise

    skipped_scenarios = result.get("skipped_scenarios") or []
    for skipped in skipped_scenarios:
        print(f"Bitfab: {skipped['message']}", file=stderr)
    if not result["items"] and skipped_scenarios:
        print(serialize_replay_result(result), file=stdout)
        raise ValueError(
            f"All {len(skipped_scenarios)} selected scenario(s) were skipped, so "
            "nothing was run. The reason for each is above."
        )
    if args.dry_run:
        _render_dry_run(args.pipeline, result, stderr)
    else:
        _render_summary(args.pipeline, result, stderr)
    print(serialize_replay_result(result), file=stdout)
    # A command that selected nothing did nothing, so it must not exit 0. This
    # is the shape an unseeded corpus takes: --limit 10 against a trace function
    # with no traces reads as a clean run rather than as no run.
    if not result["items"]:
        reason = nothing_to_replay_reason(registration.fn)
        raise ValueError(
            f'No traces matched "{registration.trace_function_key}", so nothing '
            "was run. Seed cases with --seed, or capture a trace first."
            + (f" {reason}" if reason is not None else "")
        )
    if args.fail_on_error:
        _exit_if_items_errored(result, args.dry_run, stderr)
    return result
