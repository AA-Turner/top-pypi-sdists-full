"""Thin CLI escape hatch for callable robot/teleop scripts:
  - ``dreamscale record --local-dir ./demos --task "..." --robot mod:attr --teleop mod:fn``
  - ``dreamscale run custom --model <model|deployment> --instruction "..." --robot mod:attr``
"""

from __future__ import annotations

import contextlib
import importlib
import sys
from collections.abc import Callable
from pathlib import Path
from typing import Annotated, Any

import typer

from dreamscale import errors
from dreamscale.policy.arbiter import record as run_record_loop
from dreamscale.policy.facade import connect
from dreamscale.recorder import Recorder


def load_entrypoint(spec: str) -> Any:
    """Import ``module:attr`` (allowing dotted attributes like ``pkg.mod:Factory.make``)."""
    raw = str(spec or "").strip()
    if ":" not in raw:
        raise typer.BadParameter(
            f"{spec!r} must use 'module:attribute' format (e.g. my_robot:robot)"
        )
    mod_name, attr_path = raw.split(":", 1)
    if not mod_name.strip() or not attr_path.strip():
        raise typer.BadParameter(f"{spec!r} must name both a module and an attribute")
    cwd = str(Path.cwd())
    if cwd not in sys.path:
        sys.path.insert(0, cwd)
    try:
        obj: Any = importlib.import_module(mod_name.strip())
    except Exception as exc:
        raise typer.BadParameter(f"could not import module {mod_name!r}: {exc}") from exc
    for part in attr_path.strip().split("."):
        if not hasattr(obj, part):
            raise typer.BadParameter(f"{mod_name!r} has no attribute {attr_path!r}")
        obj = getattr(obj, part)
    return obj


@contextlib.contextmanager
def open_robot_adapter(spec: str):
    """Resolve ``--robot mod:attr`` into ``(observe, act)`` callables, managing context/close."""
    target = load_entrypoint(spec)
    if isinstance(target, type) or (
        callable(target) and not (hasattr(target, "observe") and hasattr(target, "act"))
    ):
        target = target()

    cm = target if (hasattr(target, "__enter__") and hasattr(target, "__exit__")) else None
    if cm is not None:
        robot = cm.__enter__()
    else:
        robot = target

    try:
        observe = getattr(robot, "observe", None)
        act = getattr(robot, "act", None)
        if not callable(observe) or not callable(act):
            raise typer.BadParameter(
                f"--robot {spec!r} must provide callable .observe(ctx) and .act(action, ctx)"
            )
        yield observe, act
    except BaseException as exc:
        if cm is not None:
            cm.__exit__(type(exc), exc, exc.__traceback__)
        elif hasattr(robot, "close") and callable(robot.close):
            robot.close()
        raise
    else:
        if cm is not None:
            cm.__exit__(None, None, None)
        elif hasattr(robot, "close") and callable(robot.close):
            robot.close()


def _resolve_teleop(spec: str) -> Callable[[Any], Any]:
    obj = load_entrypoint(spec)
    if not callable(obj):
        raise typer.BadParameter(f"--teleop {spec!r} must be a callable teleop(ctx) -> action|None")
    return obj


def _format_engage_refused(joint: int, delta: float, tolerance: float) -> None:
    typer.secho(
        f"Teleop engage refused: joint {joint} delta {delta:.4f} exceeds tolerance {tolerance:.4f}",
        err=True,
        fg="yellow",
    )


def record_command(
    task: Annotated[
        str,
        typer.Option("--task", help="Task instruction label recorded on each episode."),
    ],
    robot: Annotated[
        str,
        typer.Option(
            "--robot",
            help="Robot entrypoint as module:attr providing .observe(ctx) and .act(action, ctx).",
        ),
    ],
    teleop: Annotated[
        str,
        typer.Option("--teleop", help="Teleop callable as module:fn taking StepContext."),
    ],
    dataset: Annotated[
        str | None,
        typer.Option(
            "--dataset",
            help="Dreamscale Dataset name to stream episodes into (creates or appends).",
        ),
    ] = None,
    local_dir: Annotated[
        Path | None,
        typer.Option("--local-dir", help="Local folder to write LeRobot v3.0 episodes into."),
    ] = None,
    tag: Annotated[
        list[str] | None,
        typer.Option("--tag", help="Optional dataset tag (repeatable, e.g. --tag teleop)."),
    ] = None,
    fps: Annotated[float, typer.Option("--fps", min=1.0, max=100.0)] = 30.0,
    max_steps: Annotated[int | None, typer.Option("--max-steps", min=1)] = None,
    blend_steps: Annotated[int, typer.Option("--blend-steps", min=1)] = 5,
    max_step: Annotated[float | None, typer.Option("--max-step", min=0.000001)] = None,
    engage_tolerance: Annotated[
        float | None, typer.Option("--engage-tolerance", min=0.000001)
    ] = None,
    real_time: Annotated[
        bool, typer.Option("--real-time/--no-real-time", help="Pace the loop to --fps.")
    ] = True,
    auto_finalize: Annotated[
        bool,
        typer.Option(
            "--auto-finalize/--no-auto-finalize",
            help="Automatically finalize the cloud Dataset version when uploads drain.",
        ),
    ] = True,
    drain_timeout: Annotated[
        float,
        typer.Option(
            "--drain-timeout",
            min=0.0,
            help="Seconds to wait for cloud uploads to drain on exit before returning.",
        ),
    ] = 30.0,
) -> None:
    """Record cold-start teleoperation demonstrations into a Dreamscale Dataset or local folder."""
    if not dataset and local_dir is None:
        raise typer.BadParameter("provide --dataset and/or --local-dir")
    teleop_fn = _resolve_teleop(teleop)
    try:
        with open_robot_adapter(robot) as (observe, act):
            rec = Recorder(
                dataset=dataset,
                local_dir=local_dir,
                tags=tag,
                fps=fps,
                auto_finalize=auto_finalize,
            )
            try:
                result = run_record_loop(
                    task=task,
                    observe=observe,
                    act=act,
                    teleop=teleop_fn,
                    recorder=rec,
                    fps=fps,
                    max_steps=max_steps,
                    real_time=real_time,
                    blend_steps=blend_steps,
                    max_step=max_step,
                    engage_tolerance=engage_tolerance,
                    on_engage_refused=_format_engage_refused,
                )
            finally:
                summary = rec.close(drain_timeout_s=drain_timeout)
    except errors.DreamscaleError as exc:
        typer.echo(exc.render(), err=True)
        raise typer.Exit(code=1) from exc
    recorded_steps = result.episode.steps if result.episode is not None else 0
    dest = dataset if dataset else str(local_dir)
    extra = ""
    if dataset:
        if summary.finalized:
            ver = f" v{summary.dataset_version}" if summary.dataset_version else ""
            extra = f" (finalized{ver})"
        elif summary.pending_segments > 0:
            extra = f" ({summary.pending_segments} segment(s) still draining locally)"
    typer.echo(
        f"Recorded {summary.episodes_completed} episode(s) ({recorded_steps} steps) "
        f"to {dest}{extra}"
    )


def run_custom_command(
    model: Annotated[
        str,
        typer.Option("--model", help="Model name or deployment ref (<account>/<slug>)."),
    ],
    instruction: Annotated[
        str,
        typer.Option("--instruction", help="Task instruction for the policy."),
    ],
    robot: Annotated[
        str,
        typer.Option(
            "--robot",
            help="Robot entrypoint as module:attr providing .observe(ctx) and .act(action, ctx).",
        ),
    ],
    teleop: Annotated[
        str | None,
        typer.Option("--teleop", help="Optional clutch-in teleop callable as module:fn."),
    ] = None,
    record_dataset: Annotated[
        str | None,
        typer.Option(
            "--record-dataset",
            help="Optional Dreamscale Dataset name to stream rollouts/interventions into.",
        ),
    ] = None,
    record_dir: Annotated[
        Path | None,
        typer.Option("--record-dir", help="Optional local folder for LeRobot v3.0 recording."),
    ] = None,
    tag: Annotated[
        list[str] | None,
        typer.Option("--tag", help="Optional dataset tag when using --record-dataset."),
    ] = None,
    max_actions: Annotated[int | None, typer.Option("--max-actions", min=1)] = None,
    fps: Annotated[
        float | None,
        typer.Option("--fps", min=1.0, max=100.0, help="Recording FPS (defaults to policy rate)."),
    ] = None,
    blend_steps: Annotated[int, typer.Option("--blend-steps", min=1)] = 5,
    max_step: Annotated[float | None, typer.Option("--max-step", min=0.000001)] = None,
    engage_tolerance: Annotated[
        float | None, typer.Option("--engage-tolerance", min=0.000001)
    ] = None,
) -> None:
    """Run a cloud policy on a custom robot with optional clutch-in teleop and recording."""
    teleop_fn = _resolve_teleop(teleop) if teleop is not None else None
    try:
        with open_robot_adapter(robot) as (observe, act):
            with connect(model) as policy:
                rec_fps = fps if fps is not None else float(policy.runtime_contract.action_hz)
                rec = (
                    Recorder(
                        dataset=record_dataset,
                        local_dir=record_dir,
                        tags=tag,
                        deployment=getattr(policy, "deployment_id", None),
                        fps=rec_fps,
                    )
                    if (record_dataset is not None or record_dir is not None)
                    else None
                )
                try:
                    result = policy.run(
                        instruction=instruction,
                        observe=observe,
                        act=act,
                        max_actions=max_actions,
                        teleop=teleop_fn,
                        recorder=rec,
                        blend_steps=blend_steps,
                        max_step=max_step,
                        engage_tolerance=engage_tolerance,
                        on_engage_refused=_format_engage_refused,
                    )
                finally:
                    if rec is not None:
                        rec.close()
    except errors.DreamscaleError as exc:
        typer.echo(exc.render(), err=True)
        raise typer.Exit(code=1) from exc
    typer.echo(f"Completed {result.actions} actions ({result.stop_reason}).")
