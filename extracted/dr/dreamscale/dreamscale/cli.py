"""dreamscale CLI (typer, like the sandbox CLI). Every DreamscaleError renders
problem+cause+fix and exits 1."""

from __future__ import annotations

import inspect
import os
import sys
from enum import StrEnum
from math import ceil
from pathlib import Path
from typing import Annotated

import click
import typer
from typer.completion import completion_init, install_callback
from typer.core import TyperCommand, TyperGroup

_CONTEXT_SETTINGS = {"help_option_names": ["-h", "--help"]}
DEFAULT_CLI_KEEP_WARM_S = 300

completion_init()


def _keep_warm_option():
    # Hidden: shared models close on exit. Older non-shared models still honour it.
    return typer.Option(None, "--keep-warm", min=0, max=3600, hidden=True)


# --steady-send: an opt-in floor between requests (hidden). Bare, 400 ms; with "=MS", MS.
STEADY_SEND_DEFAULT_MS = 400
STEADY_SEND_MIN_MS, STEADY_SEND_MAX_MS = 50, 2000
_STEADY_SEND = "--steady-send"
_STEADY_SEND_VALUE = "--steady-send-ms"  # reached through --steady-send=MS


class SteadySendCommand(TyperCommand):
    """Reads --steady-send's value only after "=": `--steady-send=250` becomes the hidden
    value option, while a bare `--steady-send` stays a flag, so a following token is never
    taken as its value (`--steady-send 250` leaves 250 as an argument)."""

    def parse_args(self, ctx: click.Context, args: list[str]) -> list[str]:
        rewritten: list[str] = []
        for index, arg in enumerate(args):
            if arg == "--":
                rewritten.extend(args[index:])
                break
            if arg.startswith(f"{_STEADY_SEND}="):
                rewritten += [_STEADY_SEND_VALUE, arg.partition("=")[2]]
            else:
                rewritten.append(arg)
        return super().parse_args(ctx, rewritten)


def _check_steady_send_ms(value: str | None) -> int | None:
    if value is None:
        return None
    try:
        ms = int(value)
    except ValueError:
        ms = None
    if ms is None or not STEADY_SEND_MIN_MS <= ms <= STEADY_SEND_MAX_MS:
        raise typer.BadParameter(
            f"{value!r} isn't a send interval. Use whole milliseconds from "
            f"{STEADY_SEND_MIN_MS} to {STEADY_SEND_MAX_MS}, e.g. --steady-send=400.",
            param_hint=f"'{_STEADY_SEND}'",
        )
    return ms


def _steady_send_options():
    return (
        typer.Option(False, _STEADY_SEND, hidden=True),
        typer.Option(None, _STEADY_SEND_VALUE, hidden=True, callback=_check_steady_send_ms),
    )


def _steady_send(flag: bool, ms: int | None) -> int | None:
    """The send floor in milliseconds, or None (absent: today's behaviour)."""
    if ms is not None:
        return ms
    return STEADY_SEND_DEFAULT_MS if flag else None


def _sim_view(non_interactive: bool) -> bool:
    """Whether `dreamscale sim` opens its viewer window. Not with --non-interactive, and not
    on Linux without an X display (over SSH): the simulators show frames with OpenCV, whose
    only window backend is X, and with no display it aborts the process."""
    if non_interactive:
        return False
    if sys.platform.startswith("linux") and not os.environ.get("DISPLAY"):
        typer.echo(
            "No display (DISPLAY is unset): running without the viewer window. "
            "Set DISPLAY to show it, or add --output-root <dir> to save a video.",
            err=True,
        )
        return False
    return True


def _keep_warm(model: str, keep_warm: int | None, checkpoint: str | None = None) -> int:
    """Seconds to keep a session reserved after a task. The server ignores keep-warm for
    shared models, so the CLI asks for none and says nothing about it. A deployment's own
    keep-warm setting decides for its sessions, so the CLI adds no default there either."""
    from dreamscale.models_cmd import SHARED_BASE_MODELS, SHARED_MODELS

    if checkpoint not in (None, "base"):
        if keep_warm is not None:
            typer.echo(
                "--keep-warm doesn't apply to deployments; their own setting decides. "
                f"Set it with: dreamscale deployments keep-warm {checkpoint} 10m|30m|…|always",
                err=True,
            )
        return 0 if keep_warm is None else keep_warm
    if model in SHARED_MODELS or model in SHARED_BASE_MODELS:
        return 0
    return DEFAULT_CLI_KEEP_WARM_S if keep_warm is None else keep_warm


def _model_name(value: str | None) -> str | None:
    """--model takes a public name (pi0.5-bimanualyam) or the internal id; a name only the
    control plane lists resolves through it."""
    from dreamscale.model_names import resolve_model

    return resolve_model(value) if value else value


# Options every `dreamscale run <robot>` command shares: each call builds a fresh
# typer.Option, so robot commands declare the same flags with the same help.
def _instruction_option():
    return typer.Option(
        None, "--instruction", help="Run one task, then exit (default: prompt for tasks)."
    )


def _mode_option():
    return typer.Option(
        "auto", "--mode",
        help="async (replan continuously) or sync (finish each chunk). Default: the model's "
        "own (sync for Praxis-1, async for the rest).",
    )


def _engine_option():
    """`--engine`, from scripts written for older SDKs: hidden, any value, ignored with a note
    (``_note_engine_ignored``)."""
    return typer.Option(None, "--engine", hidden=True)


def _note_engine_ignored(engine: str | None, what: str = "--engine") -> None:
    """One line on stderr when an older script still passes ``what``; nothing is sent."""
    from dreamscale.config import ENGINE_NOT_NEEDED

    if engine is not None:
        typer.echo(f"Note: {what} {ENGINE_NOT_NEEDED}, so it is ignored.", err=True)


def _max_actions_option():
    return typer.Option(
        None,
        "--max-actions",
        min=1,
        max=18000,
        help="Action limit per task (default: run until Ctrl+C).",
    )


_REGION_HELP = "Where to serve: auto (nearest), available, or a region id such as us-west."


def _region_option():
    return typer.Option("available", "--region", help=_REGION_HELP)


def _provider_option():
    """`--provider`, from scripts that pin a server: hidden, still passed on, with a note
    (``_note_provider_deprecated``)."""
    return typer.Option(None, "--provider", hidden=True)


def _note_provider_deprecated(provider: str | None) -> None:
    """One line on stderr when a script still passes --provider; its value is still sent."""
    from dreamscale.config import PROVIDER_DEPRECATED

    if provider is not None:
        typer.echo(f"Note: --provider {PROVIDER_DEPRECATED}.", err=True)


def _speed_option():
    return typer.Option(
        "standard", "--speed", help="standard, fast or ultrafast, where the model supports it."
    )


def _rtc_option():
    return typer.Option(
        "auto",
        "--rtc",
        help="Advanced real-time chunking: auto (the model's default), on, off, train_time "
        "or inference_time.",
    )


_DEPLOYMENT_ARG = "Deployment: <account>/<slug>, its slug, or its ckpt_… ID."


def _checkpoint_option():
    return typer.Option(
        None,
        "--deployment",
        "--checkpoint",
        help="Deployment to run: <account>/<slug>, its slug or its ckpt_… ID "
        "(`dreamscale deployments list`), or base.",
    )


def _context_option():
    return typer.Option(
        "auto",
        "--context",
        help="Isaac 0.5 frame history: auto (the deployment's own), on (last 3 frames) or "
        "off (1 frame).",
    )


def _action_smoothing_option():
    return typer.Option(
        "auto",
        "--action-smoothing",
        help="Chunk joining for async with RTC off: auto, continuation, motion, output or "
        "crossfade (experimental).",
    )


def _smoothing_new_weight_option():
    return typer.Option(None, "--smoothing-new-weight", min=0, max=1, hidden=True)


def _smoothing_correction_steps_option():
    return typer.Option(
        None,
        "--smoothing-correction-steps",
        min=1,
        hidden=True,
        help="Motion: recurring correction gain. Handover: maximum duration in ticks. "
        "Crossfade: window in action steps.",
    )


def _smoothing_time_scale_option():
    return typer.Option(
        None,
        "--smoothing-time-scale",
        min=0.000001,
        hidden=True,
        help="Experimental crossfade: the sigmoid's time scale in action steps (default: an "
        "eighth of the window).",
    )


def _smoothing_reference_speed_option():
    return typer.Option(
        None,
        "--smoothing-reference-speed",
        min=0.000001,
        hidden=True,
        help="Experimental adaptive response scale in joint units per second; not a safety "
        "limit.",
    )


def _savgol_option():
    return typer.Option(
        False,
        "--savgol",
        help="Apply Savitzky-Golay smoothing to continuous arm joints within each chunk "
        "(default: off).",
    )


def _trace_dir_option():
    return typer.Option(
        "--trace-dir", help="Save a recording of each task under this directory."
    )


def _trace_images_option():
    return typer.Option(
        False,
        "--trace-images",
        help="Include camera frames in recordings (needs --trace-dir).",
    )


def _effort_option():
    return typer.Option(
        None,
        "--effort",
        help="LLM reasoning effort: low, medium (default), high, xhigh or max.",
    )


def _max_cost_option():
    return typer.Option(
        None,
        "--max-cost",
        min=0.000001,
        max=1000,
        help="LLM credit limit per task (default: none).",
    )


# Policy-only options; an LLM run rejects them when given on the command line.
_POLICY_OPTIONS = (
    "mode", "max_actions", "keep_warm", "region", "provider", "rtc", "checkpoint", "context",
    "action_smoothing", "smoothing_new_weight", "smoothing_correction_steps",
    "smoothing_reference_speed", "smoothing_time_scale", "savgol", "trace_dir", "trace_images",
    "hud",
    "hud_job",
    "steady_send", "steady_send_ms",
)


def _is_llm(model: str) -> bool:
    from dreamscale_core.llm import MODELS

    return model in MODELS


def _reject_policy_options(ctx: typer.Context) -> None:
    from click.core import ParameterSource

    for param in ctx.command.params:
        if (
            param.name in _POLICY_OPTIONS
            and ctx.get_parameter_source(param.name) == ParameterSource.COMMANDLINE
        ):
            raise typer.BadParameter(f"{param.opts[0]} does not apply to LLM execution.")


def _verbose_option():
    return typer.Option(False, "--verbose", help="Show diagnostic details.")


def _group(help_text: str) -> typer.Typer:
    return typer.Typer(
        context_settings=_CONTEXT_SETTINGS,
        invoke_without_command=True,
        no_args_is_help=False,
        help=help_text,
    )


def _show_group_help(ctx: typer.Context) -> None:
    if ctx.invoked_subcommand is None:
        typer.echo(ctx.get_help())
        raise typer.Exit()


class CreateFirstGroup(TyperGroup):
    """`dreamscale train --dataset …` runs the hidden `create`; any first word that isn't a
    subcommand goes there too, for its fix."""

    def parse_args(self, ctx: click.Context, args: list[str]) -> list[str]:
        if args and args[0] not in self.commands and args[0] not in ctx.help_option_names:
            args = ["create", *args]
        return super().parse_args(ctx, args)


class SimTransport(StrEnum):
    auto = "auto"
    quic = "quic"
    relay = "relay"


class ImageCache(StrEnum):
    jpeg = "jpeg"
    png = "png"


app = typer.Typer(
    add_completion=False,
    context_settings=_CONTEXT_SETTINGS,
    no_args_is_help=True,
    help="Dreamscale: fast serverless inference for your robots.",
)
run_app = _group("Run a task on a physical robot.")
robots_app = _group("Set up and maintain robots.")
yam_app = _group("Set up and maintain YAM.")
so101_app = _group("Set up and maintain SO-101.")
franka_app = _group("Set up and maintain Franka (experimental).")
ur_app = _group("Set up and maintain a Universal Robots arm (experimental).")
xarm7_app = _group("Set up and maintain two xArm 7s (experimental).")
openarm_app = _group("Set up and maintain an Anvil OpenARM (experimental).")
models_app = _group("See and manage the models your organization can run.")
sessions_app = _group("Manage cloud sessions.")
deployments_app = _group("Deploy and manage your fine-tuned models.")
endpoints_app = _group("Older name for `dreamscale deployments`.")
checkpoints_app = _group("Older name for `dreamscale deployments`.")
integrations_app = _group("Connect Dreamscale to other tools.")
train_app = typer.Typer(
    cls=CreateFirstGroup,
    context_settings=_CONTEXT_SETTINGS,
    invoke_without_command=True,
    no_args_is_help=False,
    help="Fine-tune a base model on your LeRobot dataset, on Dreamscale's GPUs.\n\n"
    "Start a run: dreamscale train --dataset NAME --base BASE (or --dataset hf://owner/name). "
    "Its options: dreamscale train create --help",
)
datasets_app = _group("Keep your LeRobot datasets on Dreamscale and train on them.")
hud_app = _group("Record and grade runs on HUD (hud.ai).")
hugging_face_app = _group("Read your private Hugging Face repos.")
inspect_robots_app = _group("Evaluate Dreamscale models with Inspect Robots.")
auth_app = _group("Manage this machine's sign-in.")
data_sharing_app = _group("Share your robot data with a model's maker, for a lower price.")
terms_app = _group("Accept the licence terms a model needs before it runs.")
for group_app in (
    run_app, robots_app, so101_app, yam_app, franka_app, ur_app, xarm7_app, openarm_app,
    models_app,
    sessions_app,
    deployments_app, endpoints_app, checkpoints_app, integrations_app, hud_app,
    hugging_face_app, inspect_robots_app, train_app, auth_app, datasets_app, data_sharing_app,
    terms_app,
):
    group_app.callback()(_show_group_help)
robots_app.add_typer(so101_app, name="so101")
robots_app.add_typer(yam_app, name="yam")
robots_app.add_typer(franka_app, name="franka")  # FRANKA.experimental
robots_app.add_typer(ur_app, name="ur")
robots_app.add_typer(xarm7_app, name="xarm7")  # XARM7.experimental
robots_app.add_typer(openarm_app, name="openarm")  # OPENARM.experimental
app.add_typer(run_app, name="run")
app.add_typer(robots_app, name="robots")
app.add_typer(models_app, name="models")
app.add_typer(sessions_app, name="sessions")
# Integrations (--hud, --inspect-robots) work but stay out of help until they launch; set
# this to False to list them.
_LAUNCH_HIDDEN = True
app.add_typer(deployments_app, name="deployments")
app.add_typer(endpoints_app, name="endpoints", hidden=True)
app.add_typer(checkpoints_app, name="checkpoints", hidden=True)
app.add_typer(train_app, name="train")
app.add_typer(datasets_app, name="datasets")
app.add_typer(datasets_app, name="dataset", hidden=True)
# `dreamscale login` stays a top-level command; auth holds the rest of signing in.
app.add_typer(auth_app, name="auth")
app.add_typer(data_sharing_app, name="data-sharing")
app.add_typer(terms_app, name="terms")
integrations_app.add_typer(hud_app, name="hud")
integrations_app.add_typer(hugging_face_app, name="hugging-face")
integrations_app.add_typer(inspect_robots_app, name="inspect-robots")
app.add_typer(integrations_app, name="integrations", hidden=_LAUNCH_HIDDEN)
# A request's own Hugging Face token; without one the control plane uses the connected one.
_HF_TOKEN_HELP = (
    "Hugging Face token for this request (default: $HF_TOKEN, else your connected one)."
)
_HIGH_DROP_RATE_HELP = (
    "Bypass only the high-removal check for the dataset and individual tasks "
    "(each checked from at least five episodes). Structural checks still apply."
)


def _show_version(value: bool) -> None:
    if value:
        from dreamscale import __version__

        typer.echo(f"dreamscale {__version__}")
        # Status goes to stderr so `dreamscale --version` stays one parseable line.
        from dreamscale.update_check import update_status

        status = update_status(__version__)
        if status is not None:
            message, color, command = status
            typer.secho(message, err=True, fg=color)
            if command:
                typer.echo(f"Update: {command}", err=True)
        raise typer.Exit()


@app.callback()
def main(
    _version: bool = typer.Option(
        False,
        "--version",
        callback=_show_version,
        is_eager=True,
        expose_value=False,
        help="Show the version and exit.",
    ),
    _install_completion: bool = typer.Option(
        None,
        "--install-completion",
        callback=install_callback,
        expose_value=False,
        help="Install shell completion.",
    ),
) -> None:
    """Dreamscale command line."""
    from dreamscale import control

    control.CLIENT = "cli"


def _run(fn, **kwargs) -> None:
    from dreamscale import errors

    try:
        fn(**kwargs)
    except errors.DreamscaleError as error:
        typer.echo(error.render())
        raise typer.Exit(code=1) from error
    except KeyboardInterrupt as exc:
        typer.echo("Canceled. Cleaned up any active Dreamscale session.")
        raise typer.Exit(code=130) from exc


def run_or_exit(fn, **kwargs) -> None:
    """Run ``fn(**kwargs)`` as a command does: a DreamscaleError printed and exit 1, or exit 130
    on Ctrl-C. A deployment base's create runs its work in it."""
    # Through _run, which older bases still call and tests patch, so one patch holds for both.
    _run(fn, **kwargs)


def _ensure_extras(extras, *, label, setup_command) -> None:
    """Install the optional packages a command needs the first time it runs, then rerun it."""
    from dreamscale.extras import ensure_extras

    _run(ensure_extras, extras=list(extras), label=label, setup_command=setup_command)


def _hud_options():
    return (
        typer.Option(
            False, "--hud", hidden=_LAUNCH_HIDDEN,
            help="Record each task on HUD with video and your grade.",
        ),
        typer.Option(
            None, "--hud-job", hidden=_LAUNCH_HIDDEN, help="HUD job name (needs --hud).",
        ),
    )


def _check_hud_options(hud: bool, hud_job: str | None) -> None:
    if hud_job is not None and not hud:
        raise typer.BadParameter("--hud-job names a HUD job; add --hud to record on HUD.")


def _ensure_hud_setup() -> None:
    """After the hud extra is installed: set HUD up first when this computer is not."""
    from dreamscale.integrations import hud as integration

    if integration.api_key() is None:
        typer.echo("HUD is not set up on this computer yet; setting it up now.")
        _run(integration.run_setup)


# `dreamscale login` is the way in; `auth login` is there for whoever looks for it under auth.
@auth_app.command("login", help="Sign in on this machine (same as `dreamscale login`).")
@app.command()
def login(
    api_key: str | None = typer.Option(
        None,
        "--api-key",
        help="Save this API key instead of signing in with a browser.",
        hide_input=True,
        prompt="API key",
        prompt_required=False,
    ),
) -> None:
    """Sign in on this machine."""
    from dreamscale import errors
    from dreamscale.quickstart import run_login
    from dreamscale.terminal import make_progress_printer

    print_fn = make_progress_printer()
    try:
        run_login(api_key=api_key, print_fn=print_fn)
    except errors.DreamscaleError as error:
        close = getattr(print_fn, "close", None)
        if close:
            close()
        typer.echo(error.render())
        raise typer.Exit(code=1) from error
    except KeyboardInterrupt as exc:
        close = getattr(print_fn, "close", None)
        if close:
            close()
        typer.echo("Canceled. Cleaned up any active Dreamscale session.")
        raise typer.Exit(code=130) from exc
    finally:
        close = getattr(print_fn, "close", None)
        if close:
            close()


@auth_app.command("whoami")
def auth_whoami() -> None:
    """Show the account and organization this machine is signed in as."""
    from dreamscale.quickstart import run_whoami

    _run(run_whoami)


@auth_app.command("logout")
def auth_logout() -> None:
    """Sign out on this machine and revoke its login key."""
    from dreamscale.quickstart import run_logout

    _run(run_logout)


@app.command()
def doctor(
    mode: str = typer.Argument(
        "core",
        help="What to check: core, sim, all, so101, yam, franka, ur, xarm7 or openarm.",
    ),
    config: Annotated[
        Path | None,
        typer.Option("--config", help="Rig config path (yam, franka, ur, xarm7, openarm)."),
    ] = None,
    model: str | None = typer.Option(
        None,
        "--model",
        callback=_model_name,
        help="With a robot: model to check access to.",
    ),
) -> None:
    """Check your setup."""
    from dreamscale.embodiments import EMBODIMENTS

    embodiment = EMBODIMENTS.get(mode.lower())
    if embodiment is not None:
        if config is not None and not embodiment.rig_config:
            raise typer.BadParameter(f"--config applies to robots with a rig file, not {mode}.")
        # Doctor opens the cameras too, so it installs what run and setup would.
        if embodiment.extras:
            _ensure_extras(
                list(embodiment.load(embodiment.extras)()), label=embodiment.label,
                setup_command=embodiment.setup_command,
            )
        _run_robot_command(
            embodiment.load(embodiment.doctor),
            **({"config_path": config} if config else {}),
            **({"model": model} if model is not None else {}),
        )
        return
    if config is not None:
        raise typer.BadParameter("--config applies to doctor yam.")
    if model is not None:
        raise typer.BadParameter("--model applies to a robot: doctor so101 or doctor yam.")
    from dreamscale.doctor import run_doctor

    _run(run_doctor, mode=mode)


def _sim_list(benchmark: str | None, task_suite: str | None, *, json_output: bool,
              every: bool = False) -> None:
    """`dreamscale sim [<benchmark>] [--task-suite <suite> | --all] --list`: offline."""
    from dreamscale.sim.benchmarks import BENCHMARK_MODELS
    from dreamscale.sim.hosted import HOSTED_BENCHMARKS
    from dreamscale.sim.task_list import run_list

    if benchmark is None and task_suite is not None:
        raise typer.BadParameter("--task-suite needs a benchmark: dreamscale sim <benchmark> "
                                 "--task-suite <suite> --list", param_hint="--task-suite")
    if benchmark is not None and benchmark not in BENCHMARK_MODELS \
            and benchmark not in HOSTED_BENCHMARKS:
        raise typer.BadParameter(
            "choose a benchmark: dreamscale sim libero, robocasa365, molmospaces, roboeval, "
            "abc or robolab",
            param_hint="benchmark",
        )
    if benchmark is None and every:
        raise typer.BadParameter("--all needs a benchmark: dreamscale sim <benchmark> --all "
                                 "--list", param_hint="--all")
    try:
        run_list(benchmark, task_suite, json_output=json_output, every=every,
                 print_fn=typer.echo)
    except ValueError as exc:
        raise typer.BadParameter(str(exc), param_hint="--task-suite") from exc


def _sim_hosted(benchmark: str, *, model: str | None, task_id: str | None,
                task_suite: str | None, episodes: int | None, max_units: int | None,
                json_output: bool, artifacts: Path | None, local_only: list[str],
                no_view: bool, task_ids: list[str] | None = None) -> None:
    """`dreamscale sim robolab` or `robotwin`: a run on Dreamscale's simulators, nothing
    installed here."""
    import importlib.util

    from dreamscale import errors
    from dreamscale.sim import hosted
    from dreamscale.terminal import ProgressPrinter

    if local_only:
        raise typer.BadParameter(f"{', '.join(local_only)} only applies to a simulator run on "
                                 "this computer")
    cap = hosted.EPISODES_MAX[benchmark]
    if episodes is not None and not 1 <= episodes <= cap:
        raise typer.BadParameter(f"{benchmark}: --episodes is 1-{cap}", param_hint="--episodes")
    interactive = sys.stdout.isatty() and not json_output
    progress = ProgressPrinter(show_header=False) if interactive else None
    view = interactive and not no_view and (max_units or 1) == 1 and _sim_view(False)
    if view and importlib.util.find_spec("cv2") is None:
        typer.echo("Install dreamscale[cameras] for the live window.", err=True)
        view = False
    try:
        code = hosted.run_hosted(
            benchmark=benchmark, model=model, task_id=task_id, task_suite=task_suite,
            task_ids=task_ids, episodes=episodes or hosted.DEFAULT_EPISODES,
            max_units=max_units or hosted.DEFAULT_MAX_UNITS,
            json_output=json_output, artifacts=artifacts,
            print_fn=progress or typer.echo, err_fn=lambda line: typer.echo(line, err=True),
            live_wait=progress is not None, view=view,
        )
    except errors.DreamscaleError as error:
        if progress is not None:
            progress.close()
        typer.echo(error.render(), err=json_output)
        raise typer.Exit(code=1) from error
    except KeyboardInterrupt as exc:  # before the run was created: nothing to cancel
        typer.echo("Canceled.", err=json_output)
        raise typer.Exit(code=hosted.CANCELED_EXIT) from exc
    finally:
        if progress is not None:
            progress.close()
    raise typer.Exit(code=code)


@app.command(cls=SteadySendCommand)
def sim(
    ctx: typer.Context,
    benchmark: str | None = typer.Argument(
        None, help="libero, robocasa365, molmospaces, roboeval, abc, or robolab (runs on "
        "Dreamscale's simulators)."
    ),
    model: str | None = typer.Option(
        None,
        "--model",
        callback=_model_name,
        # No model list here: `dreamscale models list` shows only what the organization can run.
        help="Required: the model to run. `dreamscale models list` lists yours.",
    ),
    every: bool = typer.Option(
        False, "--all", help="Run every task in the benchmark.",
    ),
    task_suite: str | None = typer.Option(
        None,
        "--task-suite",
        help="Run every task in a suite. `dreamscale sim <benchmark> --list` lists them.",
    ),
    task_id: str | None = typer.Option(
        None,
        "--task-id",
        help="Run one task, such as libero_spatial/0 or CloseFridge. `dreamscale sim "
        "<benchmark> --task-suite <suite> --list` lists a suite's.",
    ),
    random_task: bool = typer.Option(
        False, "--random", help="Run one task, picked at random.",
    ),
    task_seed: int = typer.Option(
        0,
        "--task-seed",
        help="Seed for the task's initial state (abc: the scene, upstream's eval world N).",
    ),
    keep_warm: int | None = _keep_warm_option(),
    max_steps: int | None = typer.Option(
        None,
        "--max-steps",
        min=1,
        help="Action-step limit (default: the task's horizon).",
    ),
    max_duration: float | None = typer.Option(
        None,
        "--max-duration",
        min=0.1,
        help="Time limit in seconds, instead of --max-steps.",
    ),
    non_interactive: bool = typer.Option(
        False,
        "--non-interactive",
        help="No viewer; print a JSON summary at the end (with --list: the list as JSON).",
    ),
    transport: Annotated[
        SimTransport,
        typer.Option(
            "--transport",
            help="auto (QUIC, then relay), quic or relay.",
        ),
    ] = SimTransport.auto,
    region: str | None = typer.Option(
        None,
        "--region",
        help=_REGION_HELP,
    ),
    verbose: bool = typer.Option(False, "--verbose", "-v", help="Show diagnostic details."),
    output_root: Annotated[
        Path | None,
        typer.Option(
            "--output-root",
            help="Save the run's artifacts to this directory.",
        ),
    ] = None,
    steady_send: bool = _steady_send_options()[0],
    steady_send_ms: str | None = _steady_send_options()[1],
    list_tasks: bool = typer.Option(
        False,
        "--list",
        help="List the benchmarks, a benchmark's suites, or with --task-suite or --all its "
        "tasks, instead of running.",
    ),
    # RoboLab's options (dreamscale.sim.hosted). --json and --artifacts are older spellings of
    # --non-interactive and --output-root.
    episodes: int | None = typer.Option(
        None, "--episodes", min=1, metavar="N",
        help="Hosted runs: episodes per task (default 4; robolab allows 1-50).",
    ),
    no_view: bool = typer.Option(False, "--no-view", help="Hosted runs: don't open the live view."),
    max_units: int | None = typer.Option(
        None, "--max-units", min=1, max=4, metavar="N",
        help="Hosted runs: simulators to run tasks on at once, 1-4 (default 1).",
    ),
    json_flag: bool = typer.Option(False, "--json", hidden=True),
    artifacts: Annotated[Path | None, typer.Option("--artifacts", hidden=True)] = None,
    sim_mode: str | None = typer.Option(
        None, "--mode",
        help="sync (the simulation waits for each chunk) or async (it keeps running while the "
        "next chunk is planned), for a model that runs both (default: sync).",
    ),
) -> None:
    """Run a simulated benchmark's tasks: --all, --task-suite, --task-id or --random."""
    non_interactive = non_interactive or json_flag
    output_root = output_root or artifacts
    if list_tasks:
        _sim_list(benchmark, task_suite, json_output=non_interactive, every=every)
        return
    if (
        benchmark is None
        and not every
        and not random_task
        and task_suite is None
        and task_id is None
        and task_seed == 0
        and keep_warm is None
        and max_steps is None
        and max_duration is None
        and not non_interactive
        and transport == SimTransport.auto
        and region is None
        and not verbose
        and output_root is None
        and model is None
        and not steady_send
        and steady_send_ms is None
        and episodes is None
        and max_units is None
    ):
        typer.echo(ctx.get_help())
        raise typer.Exit()
    from dreamscale.sim.hosted import HOSTED_BENCHMARKS

    if benchmark in HOSTED_BENCHMARKS:
        local_only = [
            flag for flag, given in (
                ("--task-seed", task_seed != 0), ("--keep-warm", keep_warm is not None),
                ("--max-steps", max_steps is not None),
                ("--max-duration", max_duration is not None),
                ("--transport", transport != SimTransport.auto), ("--region", region is not None),
                ("--steady-send", steady_send or steady_send_ms is not None),
                ("--mode", sim_mode is not None),
            ) if given
        ]
        if model is None:
            from dreamscale import errors

            raise click.MissingParameter(
                f"Choose what {HOSTED_BENCHMARKS[benchmark]} runs. {errors.SEE_MODELS}",
                param_hint="'--model'",
                param_type="option",
            )
        picks = _sim_picks(benchmark, every=every, task_suite=task_suite, task_id=task_id,
                           random_task=random_task)
        if random_task and not non_interactive:
            typer.echo(f"Random task: {picks[0].id}")
        whole = len(picks) == 1 and picks[0].task == "all"  # RoboLab: a suite
        _sim_hosted(
            benchmark, model=model,
            task_id=picks[0].id if len(picks) == 1 and not whole else None,
            task_suite=picks[0].suite if whole else None,
            task_ids=[p.id for p in picks] if len(picks) > 1 else None,
            episodes=episodes, max_units=max_units, json_output=non_interactive,
            artifacts=output_root, local_only=local_only, no_view=no_view,
        )
        return
    if episodes is not None or max_units is not None:
        raise typer.BadParameter(f"--episodes and --max-units don't apply to {benchmark}")
    from dreamscale.sim.benchmarks import (
        BENCHMARK_LABELS,
        BENCHMARK_MODELS,
        default_task_horizon,
        libero_runner,
        validate_selection,
    )

    floor_ms = _steady_send(steady_send, steady_send_ms)
    steady = {"steady_send": floor_ms} if floor_ms is not None else {}

    if benchmark not in BENCHMARK_MODELS:
        raise typer.BadParameter(
            "choose a benchmark: dreamscale sim libero, robocasa365, molmospaces, roboeval, "
            "abc or robolab",
            param_hint="benchmark",
        )
    if model is None:
        from dreamscale import errors

        raise click.MissingParameter(
            f"Choose what {BENCHMARK_LABELS[benchmark]} runs. {errors.SEE_MODELS}",
            param_hint="'--model'",
            param_type="option",
        )
    picks = _sim_picks(benchmark, every=every, task_suite=task_suite, task_id=task_id,
                       random_task=random_task)
    deployment_ref = None
    if benchmark == "abc":
        from dreamscale.checkpoints_cmd import may_name_deployment

        if may_name_deployment(model):
            deployment_ref = model
    keep_warm = _keep_warm(model, keep_warm, deployment_ref)
    if max_steps is not None and max_duration is not None:
        raise typer.BadParameter("choose only one episode budget: --max-steps or --max-duration")
    # Every task is checked before the first opens a session: a model trained on one suite
    # refuses the others here, not halfway through the run.
    for pick in picks:
        try:
            validate_selection(benchmark, model, pick.suite, pick.task)
        except ValueError as exc:
            raise typer.BadParameter(str(exc), param_hint="--model") from exc
    view = _sim_view(non_interactive)
    if benchmark == "libero":  # the other benchmarks prepare their own simulator runtimes
        from dreamscale import errors

        _ensure_extras(["sim"], label="LIBERO", setup_command=errors.COMMAND_SIM)
    from dreamscale.sim.sim_arm import _sim_contract, run_sim

    runner = libero_runner(model) if benchmark == "libero" else None
    default_mode = runner.default_mode if runner is not None else None
    if sim_mode is not None and default_mode is None:
        raise typer.BadParameter(f"--mode doesn't apply to {model} on {benchmark}",
                                 param_hint="--mode")
    if sim_mode not in (None, "sync", "async"):
        raise typer.BadParameter("--mode is sync or async", param_hint="--mode")
    libero_steps = max_steps if max_duration is None else max(1, ceil(max_duration * 20))

    def run_one(pick, root: Path | None):
        """One task (MolmoSpaces: its selection of episodes); returns the runner's result."""
        if runner is not None:
            return runner.run(
                model=model, task_suite=pick.suite, task_id=pick.task, task_seed=task_seed,
                max_steps=libero_steps, region=region, json_output=non_interactive,
                output_root=root, view=view,
                **({"mode": sim_mode or default_mode} if default_mode is not None else {}),
            )
        if benchmark == "abc":
            # The YAM robot's simulator: the robot's own session and run loop (sim/abc.py),
            # not a catalog sim. --task-seed picks the scene (upstream's eval world N).
            from dreamscale.sim.abc import run_abc

            return run_abc(
                model=model, task_suite=pick.suite, task_id=0, task_seed=task_seed,
                max_steps=max_steps, max_duration=max_duration, view=view,
                real_time=True, json_output=non_interactive, keep_warm=keep_warm,
                transport=transport.value, region=region, output_root=root, **steady,
            )
        if benchmark == "molmospaces":
            from dreamscale.sim.molmospaces import run_molmospaces

            return run_molmospaces(
                model=model, task_suite=pick.suite, task_id=pick.task, task_seed=task_seed,
                max_steps=max_steps, max_duration=max_duration, view=view,
                tui=not non_interactive, real_time=True, json_output=non_interactive,
                keep_warm=keep_warm, transport=transport.value, region=region,
                verbose=verbose, output_root=root, **steady,
            )
        contract = _sim_contract(model)
        resolved_max_steps = (
            max(1, ceil(max_duration * contract.action_hz))
            if max_duration is not None
            else max_steps or default_task_horizon(benchmark, pick.suite, pick.task,
                                                   action_hz=contract.action_hz)
        )
        return run_sim(
            **({"benchmark": benchmark} if benchmark != "libero" else {}),
            model=model,
            max_steps=resolved_max_steps,
            # A time limit counts every tick; a step budget counts what the sim's model counts.
            **({"count_holds": True} if max_duration is not None else {}),
            view=view,
            tui=not non_interactive,
            real_time=True,
            transport=transport.value,
            region=region,
            task_suite=pick.suite,
            task_id=pick.task,
            task_seed=task_seed,
            keep_warm=keep_warm,
            verbose=verbose,
            json_output=non_interactive,
            output_root=root,
            **steady,
        )

    _sim_local_run(benchmark, model, picks, run_one, random_task=random_task,
                   json_output=non_interactive, output_root=output_root)


def _sim_picks(benchmark: str, *, every: bool, task_suite: str | None, task_id: str | None,
               random_task: bool) -> list:
    """The run's tasks from exactly one of --all, --task-suite, --task-id and --random."""
    from dreamscale.sim.selection import select

    try:
        return select(benchmark, every=every, suite=task_suite, task_id=task_id,
                      random_task=random_task)
    except ValueError as exc:
        hint = ("--task-id" if task_id is not None and task_suite is None and not every
                and not random_task else "--task-suite" if task_suite is not None
                and not every and task_id is None and not random_task else None)
        raise typer.BadParameter(str(exc), param_hint=hint) from exc


def _succeeded(result) -> bool:
    """A runner's result: SimResult (done), an episode (success) or a summary (every episode
    succeeded)."""
    if isinstance(result, dict):
        return bool(result.get("episodes")) and result.get("successes") == result["episodes"]
    return bool(getattr(result, "done", False) or getattr(result, "success", False))


def _task_folder(task_id: str) -> str:
    return task_id.replace("/", "-")


def _sim_local_run(benchmark: str, model: str, picks: list, run_one, *, random_task: bool,
                   json_output: bool, output_root: Path | None) -> None:
    """Run the tasks on this computer, one after another, then their success rate."""
    import json

    from dreamscale import errors
    from dreamscale.model_names import public_model
    from dreamscale.sim.benchmarks import BENCHMARK_LABELS

    label = BENCHMARK_LABELS[benchmark]
    if random_task and benchmark != "molmospaces" and not json_output:  # MolmoSpaces says
        typer.echo(f"Random task: {picks[0].id}")  # once it has picked
    rows: list[dict] = []

    def finish() -> None:
        if len(picks) < 2:
            return
        wins = sum(row["success"] for row in rows)
        pct = f" ({round(100 * wins / len(rows))}%)" if rows else ""
        typer.echo(f"Success rate: {wins}/{len(rows)}{pct}"
                   + (f", {len(picks) - len(rows)} not run" if len(rows) < len(picks) else ""))
        if json_output:
            typer.echo(json.dumps({"benchmark": benchmark, "model": public_model(model),
                                   "tasks": rows, "successes": wins, "episodes": len(rows),
                                   "tasks_total": len(picks)}, sort_keys=True))

    try:
        for k, pick in enumerate(picks, 1):
            if len(picks) > 1:
                typer.echo(f"[{k}/{len(picks)}] {label} {pick.id}")
            root = output_root
            if root is not None and len(picks) > 1:
                root = Path(root) / _task_folder(pick.id)
            rows.append({"task_id": pick.id, "success": _succeeded(run_one(pick, root))})
            if len(picks) > 1:
                typer.echo(f"{'✓ Success' if rows[-1]['success'] else '✗ Not done'}: {pick.id}")
    except errors.DreamscaleError as error:
        typer.echo(error.render())
        finish()
        raise typer.Exit(code=1) from error
    except KeyboardInterrupt as exc:
        typer.echo("Canceled. Cleaned up any active Dreamscale session.")
        finish()
        raise typer.Exit(code=130) from exc
    except ValueError as exc:
        finish()
        raise typer.BadParameter(str(exc), param_hint="--model") from exc
    finish()


@models_app.command("list")
def models(
    json_output: bool = typer.Option(False, "--json", help="Print raw JSON."),
    verbose: bool = typer.Option(
        False, "--verbose", "-v", help="Show where each model serves and its live state."
    ),
) -> None:
    """List models your organization can run."""
    from dreamscale.models_cmd import run_models

    _run(run_models, json_output=json_output, verbose=verbose)


@sessions_app.command("list")
def sessions(
    json_output: bool = typer.Option(False, "--json", help="Print raw JSON."),
    org: bool = typer.Option(False, "--org", help="Show open sessions across your organization."),
) -> None:
    """List your open sessions (or your organization's with --org)."""
    from dreamscale.sessions_cmd import run_sessions

    _run(run_sessions, json_output=json_output, org=org)


@sessions_app.command("stop")
def stop(
    session_id: str = typer.Argument(None, help="Session ID."),
    all: bool = typer.Option(False, "--all", help="Stop all your open sessions."),
    org: bool = typer.Option(
        False, "--org", help="Allow stopping any open session in your organization."
    ),
) -> None:
    """Stop a session, or all of them, to end billing."""
    from dreamscale.sessions_cmd import run_stop

    _run(run_stop, session_id=session_id, stop_all=all, org=org)


_GRIPPER_RANGE_OPTION = typer.Option(
    None,
    "--gripper-range",
    help="A custom robot: closed:open per arm in your gripper's units (repeat left then right "
    "for two arms).",
    hidden=True,
)
# The create options `given` carries that aren't its robot's: each base reads them itself.
# Every other option a base's create gets is a robot flag (deploy_bases.create_flags).
_CREATE_OPTIONS = ("path", "rtc", "rtc_max_delay")


_REGION_FALLBACK_OPTION = typer.Option(
    None, "--region-fallback/--no-region-fallback",
    help="If its region is full, start its server in the next-closest region (default on; "
    "each request then takes a little longer). Change it later with `dreamscale "
    "deployments fallback`.",
)


def _flag(name: str) -> str:
    return "--" + name.replace("_", "-")


def _one_of(names: list[str], conjunction: str = "or") -> str:
    """Names for help text: "A, B or C" (or "A, B and C")."""
    return ", ".join(names[:-1]) + (f" {conjunction} " if len(names) > 1 else "") + names[-1]


def _base_labels(predicate=lambda base: True) -> str:
    """The listed deployment bases' names for help text, from their registry ("A, B or C");
    an unlisted base is never named."""
    from dreamscale import deploy_bases

    labels = [base.label for base in deploy_bases.bases() if base.listed_as and predicate(base)]
    return _one_of(labels)


def _base_names(*others: str, mark_default: bool = False) -> str:
    """The names `--base` lists for help text, from the registry ("A, B or C"), then
    ``others``; with ``mark_default``, the default base's says so. An unlisted base is never
    named."""
    from dreamscale import deploy_bases

    default = deploy_bases.default().listed_as if mark_default else None
    return _one_of([*(f"{name} (default)" if name == default else name
                      for name in deploy_bases.listed()), *others])


_CREATE_HELP = (
    f"Deploy fine-tuned weights of {_base_labels()} (pick with --base) from Hugging Face (any "
    "huggingface.co link works, including a checkpoint folder's page) or from a local folder "
    "(only the files the build reads are uploaded; a re-run sends nothing new)."
)
_RTC_HELP = (
    f"Set a {_base_labels(lambda base: base.rtc.set is not None)} deployment's RTC for its new "
    "sessions (no rebuild), as its base allows."
)


def _declared_by(flag: str, text, *, predicate=None) -> str:
    """What each listed deployment base whose create fields declare ``flag`` takes, for help
    text: ``text(field)`` of the field it writes, the bases taking the same named together ("A:
    x; B and C: y"). An unlisted base is never named."""
    from dreamscale import deploy_bases
    from dreamscale.deploy_bases import create_flags

    labels: dict[str, list[str]] = {}
    for base in deploy_bases.bases():
        if not base.listed_as:
            continue
        for field in create_flags.fields(base) or ():
            if (field.flag is not None and field.flag.name == flag
                    and (predicate is None or predicate(field))):
                labels.setdefault(text(field), []).append(base.label)
    return "; ".join(f"{_one_of(names, 'and')}: {said}" for said, names in labels.items())


# What each camera parser (deploy_bases.create_flags.PARSERS) takes, as --camera's help says it:
# {<item key>} is that item's choices.
_CAMERA_FORMS = {
    "camera_key_slot": "key=slot ({slot})",
    "camera_key_feature": "key=feature, the checkpoint camera it fills",
    "camera_key_role": "key=role ({role})",
    "camera_key_view": "key=view, the checkpoint camera view it fills",
    "camera_key_view_crop": "key=view or key=view:top,left,height,width ({view})",
}


def _camera_form(field) -> str:
    choices = {item.key: ", ".join(item.choices) for item in field.items if item.choices}
    if field.flag.parse == "camera_key_feature" and "feature" in choices:
        return f"key=feature ({choices['feature']})"
    return _CAMERA_FORMS[field.flag.parse].format(**choices)


def _joint_unit_form(field) -> str:
    units = _one_of(list(field.choices)) if field.choices else "e.g. rad or deg"
    return f"the unit your robot's joint positions are in ({units})"


_CAMERA_OPTION = typer.Option(
    None, "--camera", help=f"Repeat for each camera. {_declared_by('--camera', _camera_form)}."
)
_ARM_OPTION = typer.Option(
    None, "--arm",
    help=_declared_by(
        "--arm",
        lambda _: "repeat side:joints for each arm, left before right",
        predicate=lambda field: field.flag.parse == "arm_side_joints",
    )
    + ". For bases with an arm selector, use right or both (default both).",
)


@deployments_app.command("create", help=_CREATE_HELP)
@endpoints_app.command("create", help=_CREATE_HELP)
def deployments_create(
    repo: str | None = typer.Argument(
        None, help="Hugging Face repo (hf://owner/name, owner/name or a huggingface.co link), "
        "or a local checkpoint folder (./folder). Omit with --official."
    ),
    base: str | None = typer.Option(
        None, "--base",
        help=f"Base model: {_base_names(mark_default=True)}. A folder `dreamscale train download` "
        "made needs none: its base is read from it."
    ),
    preset: str | None = typer.Option(
        None,
        "--preset",
        help="π0.5: bimanual_yam, so101, arx5 or custom; FLUX 3 Action: bimanual_xarm7; ABC-VLA "
        "and Xiaomi-Robotics-1: bimanual_yam or custom; Verne V0.5: bimanual_yam; GR00T N1.7 "
        "and Isaac 0.5: bimanual_yam, so101 or custom; MolmoAct2: so101, bimanual_yam, droid "
        "or custom; Rho: bimanual_yam, so101, libero, roboeval or custom; LingBot-VA: "
        "bimanual_yam, so101, droid or custom.",
    ),
    camera: list[str] | None = _CAMERA_OPTION,
    image_size: str | None = typer.Option(
        None, "--image-size", help="HEIGHTxWIDTH, e.g. 360x640.", hidden=True
    ),
    action_dim: int | None = typer.Option(
        None, "--action-dim", help="Action dimension.", hidden=True
    ),
    state_dim: int | None = typer.Option(None, "--state-dim", help="State dimension.", hidden=True),
    chunk: int | None = typer.Option(
        None, "--chunk", help="Actions executed per chunk (1-64).", hidden=True
    ),
    hz: float | None = typer.Option(None, "--hz", help="Control rate in Hz the weights expect."),
    dataset: str | None = typer.Option(
        None,
        "--dataset",
        help="Dataset whose normalization stats to use (e.g. libero_spatial), or the "
        "checkpoint's embodiment tag, depending on the base (see `deployments inspect`).",
        hidden=True,
    ),
    context: int | None = typer.Option(
        None, "--context", help="Observation frames: 1 or 3.", hidden=True
    ),
    path: str | None = typer.Option(
        None, "--path", help="π0.5: the checkpoint in the repo, e.g. checkpoints/55000; "
        "Praxis-1: the export's folder in the repo (default: the latest)."
    ),
    horizon: int | None = typer.Option(
        None, "--horizon", help="π0.5: actions the model predicts per chunk (default 50)."
    ),
    executed: int | None = typer.Option(
        None, "--executed", help="π0.5: actions executed per chunk (default: the horizon); "
        "Praxis-1: actions the robot runs before asking again (1-21, default 21)."
    ),
    token_length: int | None = typer.Option(
        None, "--token-length", help="π0.5: prompt length in tokens (default 200)."
    ),
    image_resize: str | None = typer.Option(
        None, "--image-resize", help="Override frame resizing: letterbox224 or center_crop224.",
    ),
    clip_state: bool | None = typer.Option(
        None, "--clip-state/--no-clip-state", help="Override normalized state clipping.",
    ),
    no_state_in_prompt: bool = typer.Option(
        False, "--no-state-in-prompt", help="π0.5: the checkpoint was trained without the "
        "state in its prompt."
    ),
    delta_mask: str | None = typer.Option(
        None, "--delta-mask", help="π0.5: 1 or 0 per action, comma separated (1 = relative "
        "to the state), or none."
    ),
    rtc: str | None = typer.Option(
        None, "--rtc", help="π0.5 and Isaac 0.5: off, test-time or trained; ABC-VLA, "
        "Xiaomi-Robotics-1, Verne V0.5 and MolmoAct2: off or trained; GR00T N1.7, Praxis-1, "
        "Rho and LingBot-VA: off (default: detected)."
    ),
    rtc_prefix: int | None = typer.Option(
        None, "--rtc-prefix", help="Isaac 0.5, ABC-VLA, Xiaomi-Robotics-1, Verne V0.5 and "
        "MolmoAct2: with trained RTC, at most this many planned actions pinned per request, "
        "within what the checkpoint was trained on (default: all of them, at most 4 for "
        "ABC-VLA)."
    ),
    steps: int | None = typer.Option(
        None, "--steps", help="ABC-VLA: denoising steps (default 10, as upstream).",
    ),
    joint_unit: str | None = typer.Option(
        None, "--joint-unit",
        help=_declared_by("--joint-unit", _joint_unit_form) + ".",
        hidden=True,
    ),
    rtc_max_delay: int | None = typer.Option(
        None, "--rtc-max-delay", help="π0.5: the delay trained RTC was trained with (1-15)."
    ),
    revision: str | None = typer.Option(None, "--revision", help="Branch, tag or commit."),
    # Older name: what the slug is made from (a deployment's name is its slug).
    name: str | None = typer.Option(None, "--name", hidden=True),
    hf_token: str | None = typer.Option(None, "--hf-token", help=_HF_TOKEN_HELP),
    region: str = typer.Option(
        "auto",
        "--region",
        help="Where it serves: a region id such as us-west or japan (the server lists the live "
        "ones), or auto: the nearest one its base serves, measured from here.",
    ),
    no_wait: bool = typer.Option(False, "--no-wait", help="Return once the build starts."),
    keep_warm: str | None = typer.Option(
        None,
        "--keep-warm",
        help="How long its server stays up after the last robot leaves: off, 10m, 30m, 1h, 2h, "
        "6h, 12h or always (billed as server time; default off).",
    ),
    slug: str | None = typer.Option(
        None,
        "--slug",
        help="Its name, the <model> of <account>/<model> (default: from the repo, plus the "
        "checkpoint's step).",
    ),
    region_fallback: bool | None = _REGION_FALLBACK_OPTION,
    engine: str | None = _engine_option(),
    official: str | None = typer.Option(
        None, "--official", help="Instead of a repo: one of the base's own published "
        "checkpoints by name (`deployments list` shows them)."
    ),
    arm: list[str] | None = _ARM_OPTION,
    gripper_range: list[str] | None = _GRIPPER_RANGE_OPTION,
    ee_frame: str | None = typer.Option(
        None, "--ee-frame", help="The frame id your robot's end-effector poses are in.",
    ),
    gripper_unit: str | None = typer.Option(
        None, "--gripper-unit",
        help=_declared_by("--gripper-unit", lambda field: _one_of(list(field.choices))) + ".",
    ),
    waist: bool = typer.Option(
        False, "--waist",
        help=_declared_by("--waist", lambda _: "the custom robot has a waist") + ".",
    ),
    mobile_base: bool = typer.Option(
        False, "--mobile-base",
        help=_declared_by("--mobile-base", lambda _: "the custom robot has a mobile base") + ".",
    ),
    asset_id: str | None = typer.Option(
        None,
        "--asset-id",
        help="π0.5 openpi: normalization statistics asset id when the checkpoint holds several.",
    ),
    joint_frame: str | None = typer.Option(
        None,
        "--joint-frame",
        help="MolmoAct2 SO-101: as_recorded or molmoact2_legacy.",
    ),
    tag: str | None = typer.Option(
        None,
        "--tag",
        help="MolmoAct2: norm_stats.json tag to serve when an export holds several.",
    ),
) -> None:
    """Deploy fine-tuned weights (``_CREATE_HELP``: every listed deployment base)."""
    from dreamscale import deploy_bases
    from dreamscale.checkpoints_cmd import BASE_LABELS, downloaded_base, parse_base

    given = {
        "image_size": image_size, "action_dim": action_dim, "state_dim": state_dim,
        "chunk": chunk, "dataset": dataset, "context": context, "path": path,
        "horizon": horizon, "executed": executed, "token_length": token_length,
        **({"image_resize": image_resize} if image_resize is not None else {}),
        **({"clip_state": clip_state} if clip_state is not None else {}),
        "no_state_in_prompt": no_state_in_prompt or None, "delta_mask": delta_mask, "rtc": rtc,
        "rtc_max_delay": rtc_max_delay, "gripper_range": gripper_range or None,
        "asset_id": asset_id, "joint_frame": joint_frame, "tag": tag,
        "arm": arm or None, "ee_frame": ee_frame, "gripper_unit": gripper_unit,
        "waist": waist or None, "mobile_base": mobile_base or None,
    }

    _note_engine_ignored(engine)
    if official is not None:
        if repo is not None:
            raise typer.BadParameter("give a repo or --official, not both", param_hint="'repo'")
        if base is None:
            raise typer.BadParameter("an official checkpoint names its base with --base",
                                     param_hint="'--base'")
        try:
            chosen = parse_base(base)
        except ValueError as error:
            raise typer.BadParameter(str(error), param_hint="'--base'") from None
        create_official = deploy_bases.named(chosen).create.official
        if create_official is None:
            raise typer.BadParameter(f"{BASE_LABELS.get(chosen, chosen)} has no official "
                                     "checkpoints", param_hint="'--official'")
        if hz is not None:  # an official checkpoint runs at the rate it was trained at
            raise typer.BadParameter("an official checkpoint runs at its own rate; omit --hz",
                                     param_hint="'--hz'")
        create_official(
            official=official, preset=preset, camera=camera,
            given={k: v for k, v in given.items() if v is not None}, rtc=rtc, name=name,
            region=region, wait=not no_wait, keep_warm=keep_warm, slug=slug,
            region_fallback=region_fallback,
        )
        return
    if repo is None:
        raise typer.BadParameter("a repo or local folder is required (or --official)",
                                 param_hint="'repo'")
    try:
        chosen = parse_base(base or downloaded_base(repo, path))
    except ValueError as error:
        raise typer.BadParameter(str(error), param_hint="'--base'") from None

    # Every base has its own create, which takes every option.
    create = deploy_bases.named(chosen).create.command
    if create is None:
        raise typer.BadParameter(f"{BASE_LABELS.get(chosen, chosen)} deployments can't be "
                                 "created with this dreamscale", param_hint="'--base'")
    create(
        repo=repo, given=given, preset=preset, camera=camera, hz=hz, path=path,
        executed=executed, steps=steps, joint_unit=joint_unit, rtc=rtc,
        rtc_prefix=rtc_prefix, revision=revision, name=name, hf_token=hf_token,
        region=region, wait=not no_wait, keep_warm=keep_warm, slug=slug,
        region_fallback=region_fallback,
    )


@deployments_app.command("inspect")
@endpoints_app.command("inspect")
def deployments_inspect(
    repo: str = typer.Argument(
        ..., help="Hugging Face repo (hf://owner/name, owner/name or a huggingface.co link), "
        "or a local π0.5 checkpoint folder (./folder; nothing is uploaded)."
    ),
    base: str = typer.Option(
        "auto", "--base", help=f"{_base_names('auto')}."
    ),
    path: str | None = typer.Option(
        None, "--path", help="π0.5: the checkpoint in the repo, e.g. checkpoints/55000."
    ),
    revision: str | None = typer.Option(None, "--revision", help="Branch, tag or commit."),
    hf_token: str | None = typer.Option(None, "--hf-token", help=_HF_TOKEN_HELP),
    json_output: bool = typer.Option(False, "--json", help="Print raw JSON."),
) -> None:
    """Show a repo's (or a local folder's) robot shape, what was detected and where from."""
    from dreamscale.checkpoints_cmd import downloaded_base, parse_base, run_inspect

    try:
        chosen = parse_base(base, allow_auto=True)
    except ValueError as error:
        raise typer.BadParameter(str(error), param_hint="'--base'") from None
    if chosen == "auto":
        try:
            chosen = downloaded_base(repo, path) or chosen
        except ValueError as error:
            raise typer.BadParameter(str(error), param_hint="'--base'") from None
    _run(
        run_inspect, repo=repo, revision=revision, hf_token=hf_token, json_output=json_output,
        base=chosen, path=path,
    )


@deployments_app.command("list")
@endpoints_app.command("list")
@checkpoints_app.command("list")
def deployments_list(
    model: str | None = typer.Option(
        None, "--model", help="Only deployments of this model.", callback=_model_name
    ),
    archived: bool = typer.Option(
        False, "--archived", help="Include archived deployments.",
    ),
    json_output: bool = typer.Option(False, "--json", help="Print raw JSON."),
) -> None:
    """List your organization's deployments."""
    from dreamscale.checkpoints_cmd import run_list

    _run(run_list, model=model, include_archived=archived, json_output=json_output)


@deployments_app.command("show")
@endpoints_app.command("show")
@checkpoints_app.command("show")
def deployments_show(
    checkpoint_id: str = typer.Argument(..., help=_DEPLOYMENT_ARG),
    json_output: bool = typer.Option(False, "--json", help="Print raw JSON."),
) -> None:
    """Show a deployment's status, build progress or error."""
    from dreamscale.checkpoints_cmd import run_show

    _run(run_show, checkpoint_id=checkpoint_id, json_output=json_output)


# Hidden, kept for old scripts: sessions run a deployment only when they name it.
@endpoints_app.command("use")
@checkpoints_app.command("use")
def deployments_default(
    checkpoint: str = typer.Argument(..., help="Deployment ID (ckpt_…), or `base`."),
    model: str | None = typer.Option(
        None,
        "--model",
        callback=_model_name,
        help="Model to set it for (default: the deployment's model; required for base).",
    ),
) -> None:
    """Make a deployment (or base) the default for its model."""
    from dreamscale.checkpoints_cmd import run_use

    _run(run_use, checkpoint=checkpoint, model=model)


@deployments_app.command("keep-warm")
def deployments_keep_warm(
    checkpoint_id: str = typer.Argument(..., help=_DEPLOYMENT_ARG),
    value: str = typer.Argument(
        ...,
        help="How long its server stays up after the last robot leaves: off, 10m, 30m, 1h, "
        "2h, 6h, 12h or always (billed as server time).",
    ),
    take_over_from: str | None = typer.Option(
        None,
        "--take-over-from",
        help="Move always-on from this deployment once this one is warm.",
    ),
    robots: int | None = typer.Option(
        None,
        "--robots",
        min=1,
        max=64,
        help="Autoscaling deployments: how many robots stay ready (billed as at least that "
        "many robots while kept warm).",
    ),
    now: bool = typer.Option(
        False,
        "--now",
        help="Start it now rather than at the first robot, held for VALUE from now, and wait "
        "until it is ready (Ctrl-C stops waiting, not the server).",
    ),
) -> None:
    """Keep a deployment's server warm between runs."""
    from dreamscale.checkpoints_cmd import KEEP_WARM_VALUES, run_keep_warm

    if value not in KEEP_WARM_VALUES:
        raise typer.BadParameter(f"use one of {', '.join(KEEP_WARM_VALUES)}", param_hint="VALUE")
    if now and value == "off":
        raise typer.BadParameter("--now needs a keep-warm: 10m … always", param_hint="'--now'")
    _run(
        run_keep_warm,
        checkpoint_id=checkpoint_id,
        keep_warm=value,
        take_over_from=take_over_from,
        robots=robots,
        **({"now": True} if now else {}),
    )


@deployments_app.command("rtc", help=_RTC_HELP)
def deployments_rtc(
    checkpoint_id: str = typer.Argument(..., help=_DEPLOYMENT_ARG),
    method: str = typer.Argument(..., help="off, test-time or trained, as the deployment's "
                                 "base allows (most run off or trained)."),
    max_delay: int | None = typer.Option(
        None, "--max-delay", help="π0.5: the delay trained RTC was trained with (1-15). "
        "FLUX 3 Action: the most planned actions pinned per request (default: all it trained)."
    ),
) -> None:
    """Set a deployment's RTC for its new sessions (``_RTC_HELP``: the bases with a setting)."""
    from dreamscale.checkpoints_cmd import parse_rtc, run_rtc

    try:
        parse_rtc(method)
    except ValueError as error:
        message = str(error).replace("--rtc", "METHOD")
        raise typer.BadParameter(message, param_hint="METHOD") from None
    _run(run_rtc, checkpoint_id=checkpoint_id, method=method, max_delay=max_delay)


@deployments_app.command("region")
def deployments_region(
    checkpoint_id: str = typer.Argument(..., help=_DEPLOYMENT_ARG),
    region: str = typer.Argument(
        ...,
        help="Target region id (e.g. us-west, us-east, japan, eu-west), or auto for nearest.",
    ),
) -> None:
    """Move a deployment to another served region without rebuilding."""
    from dreamscale.checkpoints_cmd import parse_region, run_region

    try:
        chosen = parse_region(region)
    except ValueError as error:
        raise typer.BadParameter(str(error), param_hint="REGION") from None
    _run(run_region, checkpoint_id=checkpoint_id, region=chosen)


@deployments_app.command("archive")
def deployments_archive(
    checkpoint_id: str = typer.Argument(..., help=_DEPLOYMENT_ARG),
) -> None:
    """Archive a deployment: hides it from default lists and turns keep-warm off."""
    from dreamscale.checkpoints_cmd import run_archive

    _run(run_archive, checkpoint_id=checkpoint_id, archived=True)


@deployments_app.command("unarchive")
def deployments_unarchive(
    checkpoint_id: str = typer.Argument(..., help=_DEPLOYMENT_ARG),
) -> None:
    """Restore an archived deployment back to the active list."""
    from dreamscale.checkpoints_cmd import run_archive

    _run(run_archive, checkpoint_id=checkpoint_id, archived=False)


@deployments_app.command("revisions")
def deployments_revisions(
    checkpoint_id: str = typer.Argument(..., help=_DEPLOYMENT_ARG),
    json_output: bool = typer.Option(False, "--json", help="Print raw JSON."),
) -> None:
    """List a deployment's revision history."""
    from dreamscale.checkpoints_cmd import run_revisions

    _run(run_revisions, checkpoint_id=checkpoint_id, json_output=json_output)


@deployments_app.command("promote")
def deployments_promote(
    checkpoint_id: str = typer.Argument(..., help=_DEPLOYMENT_ARG),
    source: str | None = typer.Argument(
        None, help="Hugging Face repo (hf://owner/repo or owner/repo) to build as a new revision."
    ),
    from_deployment: str | None = typer.Option(
        None, "--from-deployment",
        help="Instantly promote weights from an already-ready deployment.",
    ),
    from_run: str | None = typer.Option(
        None, "--from-run", help="Promote a checkpoint from a training run (tr_…).",
    ),
    step: int | None = typer.Option(
        None, "--step", min=1, help="Training checkpoint step with --from-run.",
    ),
    revision: str | None = typer.Option(None, "--revision", help="HF branch, tag or commit."),
    path: str | None = typer.Option(None, "--path", help="Checkpoint subfolder in the HF repo."),
    hf_token: str | None = typer.Option(None, "--hf-token", help=_HF_TOKEN_HELP),
    note: str | None = typer.Option(None, "--note", help="Short label for this revision."),
    no_wait: bool = typer.Option(False, "--no-wait", help="Return once the revision build starts."),
) -> None:
    """Promote new weights into an existing deployment in place (zero-downtime)."""
    from dreamscale.checkpoints_cmd import run_promote

    if sum(bool(x) for x in (source, from_deployment, from_run)) != 1:
        raise typer.BadParameter(
            "pass exactly one source: a HF repo argument, --from-deployment, or --from-run"
        )
    _run(
        run_promote,
        checkpoint_id=checkpoint_id,
        source=source,
        revision=revision,
        source_path=path,
        hf_token=hf_token,
        from_deployment=from_deployment,
        from_run=from_run,
        step=step,
        note=note,
        wait=not no_wait,
    )


@deployments_app.command("rollback")
def deployments_rollback(
    checkpoint_id: str = typer.Argument(..., help=_DEPLOYMENT_ARG),
    to: str | None = typer.Option(
        None, "--to", help="Specific revision number (e.g. 1) or rev_… ID to activate.",
    ),
) -> None:
    """Roll a deployment back to its previous ready revision (or --to a specific revision)."""
    from dreamscale.checkpoints_cmd import run_rollback

    _run(run_rollback, checkpoint_id=checkpoint_id, to=to)


@deployments_app.command("fallback")
def deployments_fallback(
    checkpoint_id: str = typer.Argument(..., help=_DEPLOYMENT_ARG),
    setting: str = typer.Argument(..., help="on or off."),
) -> None:
    """Whether a deployment's server may start in the next-closest region when its own is
    full (on by default; the next-closest region is a little farther). For its next server;
    no rebuild."""
    from dreamscale.checkpoints_cmd import parse_on_off, run_fallback

    try:
        on = parse_on_off(setting)
    except ValueError as error:
        raise typer.BadParameter(str(error), param_hint="SETTING") from None
    _run(run_fallback, checkpoint_id=checkpoint_id, on=on)


@deployments_app.command("engine", hidden=True)
def deployments_engine(
    checkpoint_id: str | None = typer.Argument(None, help=_DEPLOYMENT_ARG),
    engine: str | None = typer.Argument(None),
) -> None:
    """From scripts written for older SDKs: changes nothing and sends nothing (Praxis-1 has
    one engine)."""
    # Always said: the command itself is what is no longer needed, whatever it was given.
    _note_engine_ignored("", "`dreamscale deployments engine`")


@deployments_app.command("rename")
def deployments_rename(
    checkpoint_id: str = typer.Argument(
        ..., help="Deployment: <account>/<slug>, its slug, or its ckpt_… ID."
    ),
    slug: str | None = typer.Argument(
        None,
        help="Its new slug, the <model> of <account>/<model> (the old one keeps working until "
        "another deployment takes it).",
    ),
    slug_option: str | None = typer.Option(None, "--slug", hidden=True),
) -> None:
    """Rename a deployment: its name is its slug."""
    from dreamscale.checkpoints_cmd import run_rename

    if slug is not None and slug_option is not None and slug != slug_option:
        raise typer.BadParameter("give the new slug once")
    slug = slug or slug_option
    if slug is None:
        raise typer.BadParameter("give the new slug", param_hint="SLUG")
    _run(run_rename, checkpoint_id=checkpoint_id, slug=slug.strip())


@deployments_app.command("restart")
def deployments_restart(
    checkpoint_id: str = typer.Argument(..., help=_DEPLOYMENT_ARG),
) -> None:
    """Stop the deployment's server now; with Always on a fresh one starts at once.

    A connected robot loses its connection and reconnects to a new server on its next
    request (the SDK holds it still meanwhile).
    """
    from dreamscale.checkpoints_cmd import run_restart

    _run(run_restart, checkpoint_id=checkpoint_id)


@deployments_app.command("stop")
def deployments_stop(
    checkpoint_id: str = typer.Argument(..., help=_DEPLOYMENT_ARG),
) -> None:
    """Stop the deployment's server now and keep none warm (turns its keep-warm off).

    The next robot starts a fresh server; a connected robot loses its connection.
    """
    from dreamscale.checkpoints_cmd import run_stop

    _run(run_stop, checkpoint_id=checkpoint_id)


@deployments_app.command("rm")
@deployments_app.command("remove", hidden=True)
@endpoints_app.command("rm")
@checkpoints_app.command("rm")
def deployments_rm(
    checkpoint_id: str = typer.Argument(..., help=_DEPLOYMENT_ARG),
    yes: bool = typer.Option(False, "--yes", "-y", help="Delete without asking."),
) -> None:
    """Permanently delete a deployment (owners only). It cannot be undone."""
    from dreamscale.checkpoints_cmd import run_rm

    _run(run_rm, checkpoint_id=checkpoint_id, yes=yes)


def _run_train(fn, **kwargs) -> dict:
    """`_run` for training: Ctrl-C has already said what carries on, so exit quietly."""
    from dreamscale import errors

    try:
        return fn(**kwargs)
    except errors.DreamscaleError as error:
        typer.echo(error.render())
        raise typer.Exit(code=1) from error
    except KeyboardInterrupt as exc:
        raise typer.Exit(code=130) from exc


def _check_base(value: str | None) -> str | None:
    import re

    from dreamscale._training_families import families as training_families

    if value in (None, "auto"):
        return None
    if re.fullmatch(r"tr_[0-9a-f]{24}", value):  # one of your runs: start from its checkpoint
        return value
    if training_families.is_base(value):  # a training base, or its alias
        return training_families.stored_base(value)
    if value.startswith(("hf://", "https://huggingface.co/")):
        raise typer.BadParameter(
            f"import it as a deployment first: dreamscale deployments create {value} (then "
            "--base <its name>); a checkpoint trains from its deployment"
        )
    # one of your deployments made from a run (its id, slug or account/slug): the server says
    # whether it is one; a run or deployment id is whole
    prefixed = value.startswith(("tr_", "ckpt_"))
    if (re.fullmatch(r"ckpt_[0-9a-f]{24}", value) if prefixed else re.fullmatch(
        r"[A-Za-z0-9][A-Za-z0-9._-]{0,63}(/[A-Za-z0-9][A-Za-z0-9._-]{0,63})?", value
    )):
        return value
    raise typer.BadParameter(
        f"use auto, {', '.join(training_families.public_bases())}, one of your runs (tr_…) or "
        "one of your deployments"
    )


_TRAIN_POSITIONAL = typer.Argument(None, hidden=True, show_default=False)
_TRAIN_DATASETS = typer.Option(
    None, "--dataset", help="The dataset to train on: one of yours (towels, towels@2, "
    "acme/towels) or a Hugging Face one (hf://owner/name[@revision]). Repeat it for several "
    "datasets, which train together (they must match after the column mapping).",
    show_default=False,
)

_TRAIN_INPUT_OPTION = typer.Option(
    None, "--input", metavar="NAME=FILE.json",
    help="Something the base takes beside the dataset, as a JSON file (e.g. urdf=robot.json, "
    "the robot's URDF and its arms). Repeat for more.",
)
_TRAIN_CAMERA_OPTION = typer.Option(
    None, "--camera", help="A camera and its image slot, e.g. top=base (base, left_wrist, "
    "right_wrist); repeat for each. Default: chosen by the cameras' names."
)


def _rtc_choice(rtc: bool, no_rtc: bool) -> bool | None:
    """``--rtc`` / ``--no-rtc``, or None: the base's own default."""
    if rtc and no_rtc:
        raise typer.BadParameter("pass --rtc or --no-rtc, not both")
    return True if rtc else False if no_rtc else None


@train_app.command("create", hidden=True)
def train_create(
    positional: list[str] | None = _TRAIN_POSITIONAL,
    dataset: list[str] | None = _TRAIN_DATASETS,
    base: str | None = typer.Option(
        None, "--base", callback=_check_base,
        help="Start from pi0.5 (π0.5 base), flux-3-action-base (FLUX 3 Action), "
        "xiaomi-robotics-1 (Xiaomi-Robotics-1), gr00t-n1.7 (GR00T N1.7), praxis-1-base "
        "(Praxis-1; any robot), cosmos3-nano-policy (Cosmos 3 Nano Policy), abc-vla-base "
        "(ABC-VLA), molmoact2-base (MolmoAct2), rho-base (Rho; alias rho), lingbot-va-base "
        "(LingBot-VA; alias lingbot-va), isaac05-base "
        "(Isaac 0.5; alias isaac0.5), isaac-0.5-yam (Isaac 0.5 YAM), isaac-0.5-so101 "
        "(Isaac 0.5 SO-101) or pi0.5-rtc-yam (π0.5 RTC YAM, our "
        "checkpoint trained on bimanual YAM; any robot) where your organization has them, one of "
        "your runs (tr_…: its latest checkpoint, or --base-step), or one of your deployments: one "
        "made from a run, or a π0.5, FLUX 3 Action or Xiaomi-Robotics-1 checkpoint you imported "
        "(the checkpoint it serves). Required.",
    ),
    base_step: int | None = typer.Option(
        None, "--base-step", min=1, help="With --base tr_…: start from this step's checkpoint."
    ),
    normalization: str | None = typer.Option(
        None, "--normalization", hidden=True,
        help="auto (default), inherit or recompute: a run continuing one of yours keeps its "
        "normalization (auto: unless the data moved far); recompute normalizes with this "
        "dataset, also from a base trained on another robot.",
    ),
    steps: int | None = typer.Option(
        None, "--steps", min=10, max=60_000, help="Training length in steps (default: Auto)."
    ),
    max_usd: float | None = typer.Option(
        None, "--max-usd", min=0.01, help="Train as long as this many dollars buys, instead."
    ),
    mode: str | None = typer.Option(
        None, "--mode",
        help="Training mode: full (default) or fast (LoRA adapter fine-tuning, merged into "
        "standard deployable weights on supported bases).",
    ),
    tier: str | None = typer.Option(
        None, "--tier", hidden=True,
        help="Compute tier: standard (lower cost; may briefly pause and resume automatically) or "
        "express (dedicated capacity, uninterrupted).",
    ),
    rtc: bool = typer.Option(
        False, "--rtc", help="Train with real-time chunking (RTC) where the base offers it "
        "(flux-3-action-base and praxis-1-base: experimental, off by default)."
    ),
    no_rtc: bool = typer.Option(
        False, "--no-rtc", help="Train without real-time chunking (RTC; on by default for pi0.5)."
    ),
    name: str | None = typer.Option(
        None, "--name", help="Display name (default: <model> · <dataset>)."
    ),
    notes: str | None = typer.Option(
        None, "--notes", help="Optional notes attached to the run (e.g. sweep or eval context)."
    ),
    hf_token: str | None = typer.Option(None, "--hf-token", help=_HF_TOKEN_HELP),
    yes: bool = typer.Option(False, "--yes", "-y", help="Accept the quote without asking."),
    quote: bool = typer.Option(
        False, "--quote", help="Show the quote and stop: nothing is started, even with --yes."
    ),
    wait: bool = typer.Option(
        True, "--wait/--no-wait",
        help="Wait for the run to finish (use --no-wait to return once it starts).",
    ),
    deploy: bool = typer.Option(
        False, "--deploy",
        help="Wait for training to reach ready, then deploy the latest checkpoint.",
    ),
    region: str | None = typer.Option(
        None, "--region",
        help="With --deploy: where the deployment serves (e.g. us-west, japan, or auto for "
        "nearest).",
    ),
    into: str | None = typer.Option(
        None, "--into",
        help="With --deploy: promote into an existing deployment (<account>/<slug>, slug, or "
        "ckpt_…) instead of creating a new one.",
    ),
    deploy_note: str | None = typer.Option(
        None, "--deploy-note", help="With --deploy --into: short revision label.",
    ),
    json_output: bool = typer.Option(
        False, "--json", help="Print the run (with --quote: the quote) as JSON."
    ),
    no_clean: bool = typer.Option(
        False, "--no-clean", help="Skip heuristic cleaning and idle trimming (structural checks "
        "for NaN, corrupt videos, and broken timestamps still run)."
    ),
    allow_high_drop_rate: bool = typer.Option(
        False, "--allow-high-drop-rate",
        help=_HIGH_DROP_RATE_HELP + " By default, high removal ends the run before training "
        "charges. A run with no usable episodes still fails.",
    ),
    image_cache: Annotated[ImageCache, typer.Option(
        "--image-cache",
        help="Cache training images as lossless PNG on supported bases (uses more storage).",
    )] = ImageCache.jpeg,
    learning_rate: float | None = typer.Option(
        None, "--learning-rate", min=0, max=0.01,
        help="Peak learning rate. Default: the recipe's for the batch (continuing from one of "
        "your runs with --base tr_…: half the recipe's, at most that run's).",
    ),
    batch_size: int | None = typer.Option(
        None, "--batch-size", min=1,
        help="Global batch: π0.5 64, 128, 256 or 512; FLUX 3 Action 32, 64, 128 or 256. "
        "Default: from the data. The quote follows it.",
    ),
    warmup_steps: int | None = typer.Option(
        None, "--warmup-steps", min=1, help="Steps warming up to the peak learning rate. "
        "Default: the recipe's.",
    ),
    schedule: str | None = typer.Option(
        None, "--schedule", help="π0.5's learning rate after its warm-up: cosine (decays over "
        "the run) or constant. Default: the recipe's for the batch.",
    ),
    checkpoint_every: int | None = typer.Option(
        None, "--checkpoint-every", min=1, help="Save a deployable checkpoint every N steps "
        "(at most 20 a run; the last step always saves). Default: 5 a run.",
    ),
    prompt: str | None = typer.Option(None, "--prompt", hidden=True),
    obs_hz: float | None = typer.Option(
        None, "--obs-hz", help="Observation rate in Hz, up to the recorded rate (default: 10).",
    ),
    image_resize: str | None = typer.Option(
        None, "--image-resize", help="Frame resize: letterbox224 (default) or center_crop224.",
    ),
    clip_state: bool | None = typer.Option(
        None, "--clip-state/--no-clip-state", help="Clip normalized state values (default: off).",
    ),
    state_dropout: float | None = typer.Option(
        None, "--state-dropout", help="Probability of omitting the state, from 0 to below 1.",
    ),
    aug_rotation: bool | None = typer.Option(
        None, "--aug-rotation/--no-aug-rotation", help="Use rotation augmentation (default: on).",
    ),
    weight_decay: float | None = typer.Option(
        None, "--weight-decay", help="Nonnegative optimizer weight decay (default: 1e-10).",
    ),
    ema_decay: str | None = typer.Option(
        None, "--ema-decay", help="Moving-average decay in [0, 1), or none (default: 0.99).",
    ),
    seed: int | None = typer.Option(None, "--seed", help="Random seed (default: 0)."),
    no_hardware_check: bool = typer.Option(False, "--no-hardware-check", hidden=True),
    no_trim_idle: bool = typer.Option(
        False, "--no-trim-idle", help="Keep idle starts and ends of episodes while still running "
        "auto-clean."
    ),
    no_preflight: bool = typer.Option(
        False, "--no-preflight", help="Skip the pre-run structural dataset health check before "
        "confirming (structural checks still run free before training starts)."
    ),
    state: str | None = typer.Option(
        None, "--state", help="The state's columns, joined in order (a+b). Default: "
        "observation.state."
    ),
    action: str | None = typer.Option(
        None, "--action", help="The action's columns, joined in order (a+b). Default: action."
    ),
    camera: list[str] | None = _TRAIN_CAMERA_OPTION,
    ee_state: str | None = typer.Option(
        None, "--ee-state", metavar="COLUMNS",
        help="For a base that learns end-effector poses: the measured pose columns, each arm's "
        "xyz then its rotation (a+b, or column[0-8,10-18]). With --ee-action and --ee-rotation.",
    ),
    ee_action: str | None = typer.Option(
        None, "--ee-action", metavar="COLUMNS",
        help="The commanded end-effector pose columns, laid out as --ee-state.",
    ),
    ee_rotation: str | None = typer.Option(
        None, "--ee-rotation",
        help="The poses' rotation: quat_xyzw, quat_wxyz, matrix, axis_angle or rot6d.",
    ),
    run_input: list[str] | None = _TRAIN_INPUT_OPTION,
    sample_weight: str | None = typer.Option(
        None, "--sample-weight", metavar="COLUMN",
        help="A one-value column with each episode's sample weight (the same value on every "
        "frame): its samples are drawn that many times as often; 0 leaves it out. π0.5 and "
        "FLUX 3 Action.",
    ),
    loss_mask: str | None = typer.Option(
        None, "--loss-mask", metavar="COLUMN",
        help="A one-value column, 1 on frames whose actions shouldn't train (0 elsewhere): they "
        "stay in their episode as context. π0.5 and FLUX 3 Action.",
    ),
    eval_fraction: float | None = typer.Option(
        None, "--eval-fraction", min=0.05, max=0.3,
        help="Hold this share of the episodes out (0.05-0.3) and report a held-out loss per "
        "checkpoint. Off by default. Held-out loss is a poor proxy for task success in "
        "diffusion and flow-matching policies (it often rises while the policy improves): try "
        "checkpoints on the robot.",
    ),
    auto_deploy: bool = typer.Option(
        False, "--auto-deploy",
        help="Auto-deploy the first usable mid-run checkpoint into one versioned deployment so "
        "you can test early while training continues.",
    ),
    auto_pause_on_guardrail: bool = typer.Option(
        False, "--auto-pause-on-guardrail",
        help="Automatically pause training (paying only for completed steps) if a silent-failure "
        "guardrail detects flatlined or diverging loss.",
    ),
) -> None:
    """Quote and fine-tune a base model on a dataset (one confirm)."""
    from dreamscale_core.training_inputs import TrainingOptions

    from dreamscale import errors
    from dreamscale.checkpoints_cmd import parse_region
    from dreamscale.train_cmd import run_create
    from dreamscale.trainings import ACTIVE, parse_inputs, parse_mapping, upload_first

    if positional:
        # The form before --dataset: a folder uploads first; a name moves to the flag.
        first = positional[0]
        try:
            if first.startswith((".", "/", "~")) or Path(first).expanduser().is_dir():
                raise upload_first(first)
            raise errors.DreamscaleError(errors.ErrorInfo(
                code="dataset_flag_required",
                problem="dreamscale train takes --dataset and --base",
                cause=f"{first} was given without --dataset",
                fix=f"dreamscale train --dataset {first} --base BASE",
            ))
        except errors.DreamscaleError as error:
            typer.echo(error.render())
            raise typer.Exit(code=1) from error
    if not dataset:
        typer.echo(errors.catalog("dataset_required").render())
        raise typer.Exit(code=1)
    if not deploy:
        if region is not None:
            raise typer.BadParameter("--region requires --deploy", param_hint="'--region'")
        if into is not None:
            raise typer.BadParameter("--into requires --deploy", param_hint="'--into'")
        if deploy_note is not None:
            raise typer.BadParameter(
                "--deploy-note requires --deploy --into", param_hint="'--deploy-note'"
            )
    else:
        if not wait:
            raise typer.BadParameter(
                "--deploy waits for training to finish before deploying; omit --no-wait",
                param_hint="'--deploy'",
            )
        if into is not None:
            into = into.strip()
            if not into:
                raise typer.BadParameter("--into cannot be empty", param_hint="'--into'")
        if deploy_note is not None and into is None:
            raise typer.BadParameter("--deploy-note requires --into", param_hint="'--deploy-note'")
        if region is not None and into is not None:
            raise typer.BadParameter(
                "--region cannot be combined with --into (an existing deployment keeps its own "
                "region; move it with `dreamscale deployments region`)",
                param_hint="'--region'",
            )
        if region is not None:
            try:
                region = parse_region(region)
            except ValueError as error:
                raise typer.BadParameter(str(error), param_hint="'--region'") from None
    if steps is not None and max_usd is not None:
        raise typer.BadParameter("pass --steps or --max-usd, not both (neither: Auto)")
    if base_step is not None and not (base or "").startswith("tr_"):
        raise typer.BadParameter("--base-step goes with --base tr_…")
    if normalization not in (None, "auto", "inherit", "recompute"):
        raise typer.BadParameter("--normalization: auto, inherit or recompute")
    if mode not in (None, "full", "fast"):
        raise typer.BadParameter("--mode must be full or fast", param_hint="'--mode'")
    if tier not in (None, "standard", "express"):
        raise typer.BadParameter("--tier must be standard or express", param_hint="'--tier'")
    if schedule not in (None, "cosine", "constant"):
        raise typer.BadParameter("--schedule: cosine or constant")
    no_hardware_check = no_hardware_check or no_clean  # the older, hidden spelling
    no_trim_idle = no_trim_idle or no_clean
    inputs = _run_train(parse_inputs, specs=run_input) if run_input else None
    training_options = {key: value for key, value in {
        "obs_hz": obs_hz, "image_resize": image_resize,
        "clip_state": clip_state, "state_dropout": state_dropout, "aug_rotation": aug_rotation,
        "weight_decay": weight_decay, "seed": seed,
    }.items() if value is not None}
    if ema_decay is not None:
        try:
            training_options["ema_decay"] = (
                None if ema_decay.lower() == "none" else float(ema_decay)
            )
        except ValueError:
            raise typer.BadParameter("use a decay in [0, 1), or none",
                                     param_hint="--ema-decay") from None
    try:
        TrainingOptions.model_validate(training_options)
    except ValueError as error:
        raise typer.BadParameter(str(error)) from None
    run = _run_train(
        run_create, dataset=dataset[0] if len(dataset) == 1 else dataset, base=base,
        steps=steps, max_usd=max_usd, training_mode=mode, compute_tier=tier,
        rtc=_rtc_choice(rtc, no_rtc),
        name=name, notes=notes, hf_token=hf_token, learning_rate=learning_rate, prompt=prompt,
        hardware_check=not no_hardware_check, trim_idle=not no_trim_idle,
        allow_high_drop_rate=allow_high_drop_rate, yes=yes,
        wait=wait, deploy=deploy, region=region, into=into, deploy_note=deploy_note,
        json_output=json_output, quote_only=quote, preflight=not no_preflight,
        eval_fraction=eval_fraction,
        mapping=_run_train(
            parse_mapping, state=state, action=action, cameras=camera, weight=sample_weight,
            loss_mask=loss_mask, ee_state=ee_state, ee_action=ee_action, ee_rotation=ee_rotation,
        ),
        inputs=inputs,
        base_step=base_step, normalization=normalization, batch_size=batch_size,
        warmup_steps=warmup_steps, lr_schedule=schedule, checkpoint_every=checkpoint_every,
        image_cache=image_cache.value,
        auto_deploy=auto_deploy,
        auto_pause_on_guardrail=auto_pause_on_guardrail,
        **({"training_options": training_options} if training_options else {}),
    )
    if run.get("status") == "failed":
        raise typer.Exit(code=1)
    if deploy and not quote and run:
        deploy_error = run.get("deploy_error")
        if run.get("status") in ACTIVE or (
            isinstance(deploy_error, dict) and deploy_error.get("code") == "interrupted"
        ):
            raise typer.Exit(code=130)
        deployment = run.get("deployment")
        if (
            run.get("status") != "ready"
            or deploy_error is not None
            or not isinstance(deployment, dict)
            or deployment.get("status") == "failed"
        ):
            raise typer.Exit(code=1)


@datasets_app.command("check")
def datasets_check(
    folder: str = typer.Argument(..., help="The LeRobot dataset's root folder."),
    no_clean: bool = typer.Option(
        False, "--no-clean", help="Only run structural integrity checks (skip heuristic cleaning)."
    ),
    no_trim_idle: bool = typer.Option(
        False, "--no-trim-idle", help="Keep idle starts and ends of episodes."
    ),
    allow_high_drop_rate: bool = typer.Option(
        False, "--allow-high-drop-rate", help=_HIGH_DROP_RATE_HELP,
    ),
    json_output: bool = typer.Option(False, "--json", help="Print the check report as JSON."),
) -> None:
    """Check a local LeRobot folder with auto-clean before uploading or training."""
    from dreamscale.datasets_cmd import run_check

    _run_train(
        run_check,
        folder=folder,
        hardware_check=not no_clean,
        trim_idle=not (no_trim_idle or no_clean),
        allow_high_drop_rate=allow_high_drop_rate,
        json_output=json_output,
    )


@datasets_app.command("upload")
def datasets_upload(
    folder: str = typer.Argument(..., help="The LeRobot dataset's root folder."),
    name: str | None = typer.Option(
        None, "--name", help="The dataset's name (default: the folder's, made valid)."
    ),
    no_check: bool = typer.Option(
        False, "--no-check", help="Skip reading the recordings here (training checks them again)."
    ),
    concurrency: int = typer.Option(8, "--concurrency", hidden=True, min=1, max=64),
    json_output: bool = typer.Option(False, "--json", help="Print the dataset as JSON."),
) -> None:
    """Upload a folder: what's new is sent, and a new version recorded. Rerun it to resume."""
    from dreamscale.datasets_cmd import run_upload

    _run_train(run_upload, folder=folder, name=name, check=not no_check,
               concurrency=concurrency, json_output=json_output)


@datasets_app.command("import")
def datasets_import(
    source: str = typer.Argument(
        ..., help="hf://OWNER/NAME, with /FOLDER and @REVISION if you need them."
    ),
    name: str | None = typer.Option(
        None, "--name", help="The dataset's name (default: the repo's)."
    ),
    hf_token: str | None = typer.Option(None, "--hf-token", help=_HF_TOKEN_HELP),
    no_wait: bool = typer.Option(False, "--no-wait", help="Return once the copy starts."),
    json_output: bool = typer.Option(False, "--json", help="Print the dataset as JSON."),
) -> None:
    """Copy a Hugging Face dataset in, on our side. Importing again copies only what changed."""
    from dreamscale.datasets_cmd import run_import

    _run_train(run_import, source=source, name=name, hf_token=hf_token, wait=not no_wait,
               json_output=json_output)


@datasets_app.command("list")
def datasets_list(
    json_output: bool = typer.Option(False, "--json", help="Print the datasets as JSON."),
) -> None:
    """Your datasets."""
    from dreamscale.datasets_cmd import run_list

    _run_train(run_list, json_output=json_output)


@datasets_app.command("show")
def datasets_show(
    name: str = typer.Argument(..., help="NAME, or NAME@N for one version."),
    json_output: bool = typer.Option(False, "--json", help="Print the dataset as JSON."),
) -> None:
    """A dataset's summary, versions and runs; follows a running import."""
    from dreamscale.datasets_cmd import run_show

    _run_train(run_show, name=name, json_output=json_output)


@datasets_app.command("download")
def datasets_download(
    name: str = typer.Argument(..., help="NAME, or NAME@N for one version."),
    folder: str | None = typer.Argument(None, help="Where to (default: ./NAME)."),
) -> None:
    """Download a version into a LeRobot folder. Rerun it to resume."""
    from dreamscale.datasets_cmd import run_download

    _run_train(run_download, name=name, folder=folder)


@datasets_app.command("rename")
def datasets_rename(
    name: str = typer.Argument(..., help="NAME"),
    new_name: str = typer.Argument(
        ..., help="Its new name (the old one keeps working until another dataset takes it)."
    ),
) -> None:
    """Rename a dataset."""
    from dreamscale.datasets_cmd import run_rename

    _run_train(run_rename, name=name, new_name=new_name)


@datasets_app.command("rm")
@datasets_app.command("remove", hidden=True)
def datasets_rm(
    name: str = typer.Argument(..., help="NAME for the whole dataset, or NAME@N for one version."),
    yes: bool = typer.Option(False, "--yes", "-y", help="Delete without asking."),
) -> None:
    """Delete a dataset or one version, for good. What was made from it keeps working."""
    from dreamscale.datasets_cmd import run_rm

    _run_train(run_rm, name=name, yes=yes)


@train_app.command("list")
def train_list(
    json_output: bool = typer.Option(False, "--json", help="Print raw JSON."),
) -> None:
    """List your organization's training runs."""
    from dreamscale.train_cmd import run_list

    _run_train(run_list, json_output=json_output)


@train_app.command("show")
@train_app.command("status", hidden=True)
def train_show(
    run_id: str = typer.Argument(..., help="Training run ID (tr_…)."),
    json_output: bool = typer.Option(False, "--json", help="Print raw JSON."),
) -> None:
    """Show a training run; follows it live while it runs."""
    from dreamscale.train_cmd import run_show

    run = _run_train(run_show, run_id=run_id, json_output=json_output)
    if run.get("status") == "failed":
        raise typer.Exit(code=1)


@train_app.command("note")
def train_note(
    run_id: str = typer.Argument(..., help="Training run ID (tr_…)."),
    text: str | None = typer.Argument(None, help="Notes to attach to the run."),
    clear: bool = typer.Option(False, "--clear", help="Clear existing notes."),
    name: str | None = typer.Option(None, "--name", help="Also rename the run."),
    json_output: bool = typer.Option(False, "--json", help="Print the updated run as JSON."),
) -> None:
    """Attach, update, or clear notes (and optionally rename) a training run."""
    from dreamscale.train_cmd import run_note

    if clear and text is not None:
        raise typer.BadParameter("pass notes text or --clear, not both")
    if not clear and text is None and name is None:
        raise typer.BadParameter("pass notes text, --clear, or --name")
    _run_train(
        run_note, run_id=run_id, notes=text, clear=clear, name=name, json_output=json_output
    )


@train_app.command("star")
def train_star(
    run_id: str = typer.Argument(..., help="Training run ID (tr_…)."),
    step: int = typer.Option(..., "--step", min=1, help="Saved checkpoint step (1-based)."),
    label: str | None = typer.Option(
        None, "--label", help='Short label for the checkpoint (e.g. "best on real robot").'
    ),
    clear_label: bool = typer.Option(False, "--clear-label", help="Clear the checkpoint's label."),
    unstar: bool = typer.Option(False, "--unstar", help="Remove the star from this checkpoint."),
    label_only: bool = typer.Option(
        False, "--label-only", help="Update only the label without changing starred state."
    ),
    json_output: bool = typer.Option(False, "--json", help="Print the updated run as JSON."),
) -> None:
    """Star/unstar and/or label a saved checkpoint on a training run."""
    from dreamscale.train_cmd import run_star

    if label is not None and clear_label:
        raise typer.BadParameter("pass --label or --clear-label, not both")
    if unstar and label_only:
        raise typer.BadParameter("pass --unstar or --label-only, not both")
    if label_only and label is None and not clear_label:
        raise typer.BadParameter("--label-only requires --label or --clear-label")
    starred: bool | None
    if unstar:
        starred = False
    elif label_only or (clear_label and label is None):
        starred = None
    else:
        starred = True
    _run_train(
        run_star,
        run_id=run_id,
        step=step,
        starred=starred,
        label=label,
        clear_label=clear_label,
        json_output=json_output,
    )


@train_app.command("stop")
def train_stop(
    run_id: str = typer.Argument(..., help="Training run ID (tr_…)."),
    yes: bool = typer.Option(False, "--yes", "-y", help="Stop without asking."),
) -> None:
    """Stop a training run: it saves, you pay for the steps it completed, and it can resume."""
    from dreamscale.train_cmd import run_cancel

    _run_train(run_cancel, run_id=run_id, yes=yes)


@train_app.command("cancel", hidden=True)
def train_cancel(
    run_id: str = typer.Argument(..., help="Training run ID (tr_…)."),
    yes: bool = typer.Option(False, "--yes", "-y", help="Stop without asking."),
) -> None:
    """The older name of `stop`."""
    from dreamscale.train_cmd import run_cancel

    _run_train(run_cancel, run_id=run_id, yes=yes)


@train_app.command("checkpoint")
def train_checkpoint(
    run_id: str = typer.Argument(..., help="Training run ID (tr_…)."),
    deploy: bool = typer.Option(
        False, "--deploy",
        help="Deploy the saved checkpoint once written (promoting into the run's single "
        "deployment, never spawning duplicates).",
    ),
    into: str | None = typer.Option(
        None, "--into",
        help="Existing deployment (<account>/<slug>, slug, or ckpt_…) to promote into when "
        "--deploy is set.",
    ),
    region: str | None = typer.Option(
        None, "--region",
        help="Serving region for the first deployment when --deploy is set.",
    ),
    note: str | None = typer.Option(
        None, "--note", help="Short revision note when promoting with --deploy.",
    ),
) -> None:
    """Save a deployable checkpoint now; the run keeps training."""
    from dreamscale.train_cmd import run_checkpoint

    if not deploy and (into is not None or region is not None or note is not None):
        raise typer.BadParameter("--into, --region, and --note require --deploy")
    _run_train(
        run_checkpoint,
        run_id=run_id,
        deploy=deploy,
        into=into,
        region=region,
        note=note,
    )


@train_app.command("auto-deploy")
def train_auto_deploy(
    run_id: str = typer.Argument(..., help="Training run ID (tr_…)."),
    mode: str = typer.Option(
        "first", "--mode",
        help="'first' (auto-deploy first usable checkpoint) or 'latest' (promote every new "
        "checkpoint as a new revision of ONE deployment).",
    ),
    into: str | None = typer.Option(
        None, "--into",
        help="Existing deployment (<account>/<slug>, slug, or ckpt_…) to promote into.",
    ),
    region: str | None = typer.Option(
        None, "--region", help="Serving region if a new deployment is created.",
    ),
    note: str | None = typer.Option(None, "--note", help="Short revision note."),
    off: bool = typer.Option(False, "--off", help="Turn off mid-run auto-deploy."),
) -> None:
    """Enable or disable mid-run auto-deploy into one versioned deployment."""
    from dreamscale.train_cmd import run_auto_deploy

    if mode not in ("first", "latest"):
        raise typer.BadParameter("--mode must be 'first' or 'latest'", param_hint="'--mode'")
    _run_train(
        run_auto_deploy,
        run_id=run_id,
        enabled=not off,
        mode=mode,
        into=into,
        region=region,
        note=note,
    )


@train_app.command("guardrails")
def train_guardrails(
    run_id: str = typer.Argument(..., help="Training run ID (tr_…)."),
    auto_pause: bool | None = typer.Option(
        None, "--auto-pause/--no-auto-pause",
        help="Automatically pause training if a silent-failure guardrail triggers.",
    ),
    dismiss: bool = typer.Option(
        False, "--dismiss", help="Dismiss the active guardrail warning on this run.",
    ),
) -> None:
    """Configure silent-failure guardrails on a training run."""
    from dreamscale.train_cmd import run_guardrails

    if auto_pause is None and not dismiss:
        raise typer.BadParameter("Pass --auto-pause, --no-auto-pause, or --dismiss.")
    _run_train(
        run_guardrails,
        run_id=run_id,
        auto_pause=auto_pause,
        dismiss=True if dismiss else None,
    )


@train_app.command("extend")
def train_extend(
    run_id: str = typer.Argument(..., help="Finished or stopped training run ID (tr_…)."),
    steps: int | None = typer.Option(
        None, "--steps", min=10, max=60_000, help="Additional training steps to run.",
    ),
    max_usd: float | None = typer.Option(
        None, "--max-usd", help="Incremental USD budget (instead of --steps).",
    ),
    step: int | None = typer.Option(
        None, "--step", min=1, help="Parent checkpoint step to continue from (default: latest).",
    ),
    learning_rate: float | None = typer.Option(
        None, "--learning-rate", help="Optional learning rate override.",
    ),
    normalization: str | None = typer.Option(
        None, "--normalization", help="Normalization mode: auto, inherit, or recompute.",
    ),
    mode: str | None = typer.Option(
        None, "--mode", help="Training mode override: full or fast (default: inherit parent).",
    ),
    tier: str | None = typer.Option(
        None, "--tier", hidden=True,
        help="Compute tier override: standard or express (default: inherit).",
    ),
    name: str | None = typer.Option(None, "--name", help="Optional name for the extension run."),
    auto_deploy: bool = typer.Option(
        False, "--auto-deploy", help="Auto-deploy the first usable checkpoint of the extension.",
    ),
    auto_pause_on_guardrail: bool = typer.Option(
        False, "--auto-pause-on-guardrail",
        help="Auto-pause the extension if silent-failure guardrails trigger.",
    ),
    quote: bool = typer.Option(False, "--quote", help="Show the locked quote without starting."),
    yes: bool = typer.Option(False, "--yes", "-y", help="Accept the locked quote without asking."),
    no_wait: bool = typer.Option(False, "--no-wait", help="Return once the extension starts."),
    json_output: bool = typer.Option(False, "--json", help="Print raw JSON."),
) -> None:
    """Extend a finished or stopped training run from its latest checkpoint."""
    from dreamscale.train_cmd import run_extend

    if steps is not None and max_usd is not None:
        raise typer.BadParameter("Pass --steps or --max-usd, not both.")
    if normalization not in (None, "auto", "inherit", "recompute"):
        raise typer.BadParameter("--normalization must be auto, inherit, or recompute.")
    if mode not in (None, "full", "fast"):
        raise typer.BadParameter("--mode must be full or fast", param_hint="'--mode'")
    if tier not in (None, "standard", "express"):
        raise typer.BadParameter("--tier must be standard or express", param_hint="'--tier'")
    run = _run_train(
        run_extend,
        run_id=run_id,
        additional_steps=steps,
        max_usd=max_usd,
        base_step=step,
        learning_rate=learning_rate,
        normalization=normalization,
        training_mode=mode,
        compute_tier=tier,
        name=name,
        auto_deploy=auto_deploy,
        auto_pause_on_guardrail=auto_pause_on_guardrail,
        yes=yes,
        wait=not no_wait,
        quote_only=quote,
        json_output=json_output,
    )
    if run.get("status") == "failed":
        raise typer.Exit(code=1)


@train_app.command("resume")
def train_resume(
    run_id: str = typer.Argument(..., help="Training run ID (tr_…)."),
    yes: bool = typer.Option(False, "--yes", "-y", help="Accept the price without asking."),
    no_wait: bool = typer.Option(False, "--no-wait", help="Return once it resumes."),
    json_output: bool = typer.Option(False, "--json", help="Print the run as JSON."),
) -> None:
    """Resume a stopped training run for its remaining steps."""
    from dreamscale.train_cmd import run_resume

    run = _run_train(run_resume, run_id=run_id, yes=yes, wait=not no_wait,
                     json_output=json_output)
    if run.get("status") == "failed":
        raise typer.Exit(code=1)


@train_app.command("rm")
def train_rm(
    run_id: str = typer.Argument(..., help="Training run ID (tr_…)."),
    yes: bool = typer.Option(False, "--yes", "-y", help="Delete without asking."),
) -> None:
    """Permanently delete a training run (one still going is canceled first)."""
    from dreamscale.train_cmd import run_rm

    _run_train(run_rm, run_id=run_id, yes=yes)


@train_app.command("download")
def train_download(
    run_id: str = typer.Argument(..., help="Training run ID (tr_…)."),
    step: int | None = typer.Option(
        None, "--step", min=1, help="Checkpoint step (default: the latest)."
    ),
    output: str | None = typer.Option(
        None, "--output", "-o", help="File or folder to save it in (default: here)."
    ),
    link: bool = typer.Option(
        False, "--link", help="Print a signed link (valid an hour) instead of downloading."
    ),
) -> None:
    """Download a checkpoint and its training contract as a tar archive."""
    from dreamscale.train_cmd import run_download

    _run_train(run_download, run_id=run_id, step=step, output=output, link=link)


@train_app.command("deploy")
def train_deploy(
    run_id: str = typer.Argument(..., help="Training run ID (tr_…)."),
    step: int | None = typer.Option(
        None, "--step", min=1, help="Checkpoint step (default: the latest)."
    ),
    into: str | None = typer.Option(
        None, "--into",
        help="Promote into an existing deployment (<account>/<slug>, slug, or ckpt_…) instead "
        "of creating a new one.",
    ),
    note: str | None = typer.Option(
        None, "--note", help="Short revision label when promoting with --into.",
    ),
    region: str = typer.Option(
        "auto", "--region",
        help="Where it serves: a region id such as us-west or japan, or auto: the nearest one "
        "its base serves, measured from here.",
    ),
    no_wait: bool = typer.Option(False, "--no-wait", help="Return once the build starts."),
    region_fallback: bool | None = _REGION_FALLBACK_OPTION,
    executed: int | None = typer.Option(
        None, "--executed", min=1,
        help="Rows the robot executes per chunk (default: the run's; Xiaomi-Robotics-1 about "
        "two thirds of a second at its data's rate, FLUX.3 Action the whole chunk).",
    ),
    engine: str | None = _engine_option(),
) -> None:
    """Deploy a checkpoint of a training run (no form: the dataset defined the robot)."""
    from dreamscale.checkpoints_cmd import parse_region
    from dreamscale.train_cmd import run_deploy

    _note_engine_ignored(engine)
    try:
        region = parse_region(region)
    except ValueError as error:
        raise typer.BadParameter(str(error)) from None
    deployment = _run_train(
        run_deploy, run_id=run_id, step=step, region=region, region_fallback=region_fallback,
        executed=executed, into=into, note=note, wait=not no_wait,
    )
    if deployment.get("status") == "failed":
        raise typer.Exit(code=1)


def _ensure_so101() -> None:
    from dreamscale import errors

    _ensure_extras(["so101"], label="SO-101", setup_command=errors.COMMAND_QUICKSTART)


@so101_app.command("setup")
def robots_so101_setup(
    cli: bool = typer.Option(
        False, "--cli", help="Answer terminal prompts instead of using the setup page.",
    ),
    host: str = typer.Option("0.0.0.0", "--host", help="Setup page server host."),
    port: int = typer.Option(8765, "--port", min=1, max=65535, help="Setup page server port."),
) -> None:
    """Install SO-101 support, then choose its cameras and port."""
    if cli:
        from dreamscale.quickstart import run_quickstart

        _run(run_quickstart)
        return
    from dreamscale import errors
    from dreamscale.hardware.so101_setup import run_so101_page

    _ensure_extras(["so101"], label="SO-101", setup_command=errors.COMMAND_QUICKSTART)
    _run_robot_command(run_so101_page, host=host, port=port)


@so101_app.command("calibrate")
def robots_so101_calibrate() -> None:
    """Calibrate the arm, step by step."""
    from dreamscale.calibrate import run_calibrate

    _ensure_so101()

    _run(run_calibrate)


@so101_app.command("home")
def robots_so101_home(
    set_pose: bool = typer.Option(
        False,
        "--set",
        help="Save the current pose as home (motors go limp so you can pose the arm).",
    ),
) -> None:
    """Move to the home pose, then release motor torque."""
    from dreamscale.homing import run_home, run_set_home

    _ensure_so101()

    _run(run_set_home if set_pose else run_home)


@so101_app.command("release")
def robots_so101_release() -> None:
    """Release motor torque. Support the arm first."""
    from dreamscale.homing import run_release

    _ensure_so101()

    _run(run_release)


def _run_robot_command(fn, **kwargs):
    from dreamscale import errors
    from dreamscale.hardware.rig import RigFault

    try:
        _run(fn, **kwargs)
    except RigFault as exc:
        # The same problem/cause/fix shape as catalog errors, for every robot.
        typer.echo(errors.ErrorInfo(
            code="robot_fault",
            problem=str(exc),
            cause="the robot refused a command or could not confirm what it is doing",
            fix="keep the arm supported and the stop within reach, correct the reported "
            "item, then run the command again",
        ).render())
        raise typer.Exit(code=1) from exc
    except (RuntimeError, ValueError, OSError) as exc:
        typer.echo(str(exc))
        raise typer.Exit(code=1) from exc


_run_yam_command = _run_robot_command


@yam_app.command("setup")
def robots_yam_setup(
    cli: bool = typer.Option(
        False,
        "--cli",
        help="Pick from numbered terminal prompts instead of LAN camera previews.",
    ),
    config: Annotated[Path | None, typer.Option("--config", help="Rig config path.")] = None,
    host: str = typer.Option("0.0.0.0", "--host", help="Camera preview server host."),
    port: int = typer.Option(8765, "--port", min=1, max=65535, help="Camera preview server port."),
) -> None:
    """Install YAM support and assign cameras and CAN ports."""
    from dreamscale.extras import yam_extras
    from dreamscale.hardware.yam_config import DEFAULT_CONFIG_PATH

    _ensure_extras(yam_extras(), label="YAM", setup_command="dreamscale robots yam setup")

    if cli:
        from dreamscale.hardware.yam_cli_setup import run_cli_setup

        _run_yam_command(run_cli_setup, config_path=config or DEFAULT_CONFIG_PATH)
    else:
        from dreamscale.hardware.yam_setup import run_setup

        _run_yam_command(run_setup, config_path=config or DEFAULT_CONFIG_PATH, host=host, port=port)


@yam_app.command("home")
def robots_yam_home(
    config: Annotated[Path | None, typer.Option("--config", help="Rig config path.")] = None,
) -> None:
    """Move to the home pose, then release motor torque."""
    from dreamscale.hardware.yam_config import DEFAULT_CONFIG_PATH
    from dreamscale.hardware.yam_home import home_yam

    _ensure_extras(["yam"], label="YAM", setup_command="dreamscale robots yam setup")

    _run_yam_command(home_yam, config_path=config or DEFAULT_CONFIG_PATH)


@yam_app.command("release")
def robots_yam_release(
    config: Annotated[Path | None, typer.Option("--config", help="Rig config path.")] = None,
) -> None:
    """Release motor torque. Support the arms first."""
    from dreamscale.hardware.yam_config import DEFAULT_CONFIG_PATH
    from dreamscale.hardware.yam_hold import release_yam

    _ensure_extras(["yam"], label="YAM", setup_command="dreamscale robots yam setup")

    _run_yam_command(release_yam, config_path=config or DEFAULT_CONFIG_PATH)


@franka_app.command("setup")
def robots_franka_setup(
    cli: bool = typer.Option(
        False, "--cli", help="Answer terminal prompts instead of using the setup page.",
    ),
    config: Annotated[Path | None, typer.Option("--config", help="Rig config path.")] = None,
    host: str = typer.Option("0.0.0.0", "--host", help="Setup page server host."),
    port: int = typer.Option(8765, "--port", min=1, max=65535, help="Setup page server port."),
) -> None:
    """Install Franka support, choose its cameras and check the arm."""
    from dreamscale.embodiments import FRANKA
    from dreamscale.extras import franka_extras
    from dreamscale.hardware.franka_config import DEFAULT_CONFIG_PATH
    from dreamscale.hardware.franka_setup import run_franka_page, run_franka_setup

    _experimental_notice(FRANKA)
    _ensure_extras(franka_extras(), label="Franka", setup_command="dreamscale robots franka setup")
    path = config or DEFAULT_CONFIG_PATH
    if cli:
        _run_robot_command(run_franka_setup, config_path=path)
    else:
        _run_robot_command(run_franka_page, config_path=path, host=host, port=port)


@ur_app.command("setup")
def robots_ur_setup(
    cli: bool = typer.Option(
        False, "--cli", help="Answer terminal prompts instead of using the setup page.",
    ),
    config: Annotated[Path | None, typer.Option("--config", help="Rig config path.")] = None,
    host: str = typer.Option("0.0.0.0", "--host", help="Setup page server host."),
    port: int = typer.Option(8765, "--port", min=1, max=65535, help="Setup page server port."),
) -> None:
    """Install Universal Robots support, choose the arm, cameras and gripper, and check them."""
    from dreamscale.embodiments import UR
    from dreamscale.extras import ur_extras
    from dreamscale.hardware.ur_config import DEFAULT_CONFIG_PATH
    from dreamscale.hardware.ur_setup import run_ur_page, run_ur_setup

    _experimental_notice(UR)
    _ensure_extras(
        ur_extras(), label="Universal Robots", setup_command="dreamscale robots ur setup"
    )
    path = config or DEFAULT_CONFIG_PATH
    if cli:
        _run_robot_command(run_ur_setup, config_path=path)
    else:
        _run_robot_command(run_ur_page, config_path=path, host=host, port=port)


@ur_app.command("home")
def robots_ur_home(
    set_pose: bool = typer.Option(
        False,
        "--set",
        help="Save where the arm is now as home (move it there with freedrive first).",
    ),
    config: Annotated[Path | None, typer.Option("--config", help="Rig config path.")] = None,
) -> None:
    """Move slowly to the home pose and open the gripper; the arm then holds."""
    from dreamscale.hardware.ur_config import DEFAULT_CONFIG_PATH
    from dreamscale.hardware.ur_home import home_ur, set_home_ur

    _ensure_extras(["ur"], label="Universal Robots", setup_command="dreamscale robots ur setup")
    _run_robot_command(
        set_home_ur if set_pose else home_ur, config_path=config or DEFAULT_CONFIG_PATH
    )


@xarm7_app.command("setup")
def robots_xarm7_setup(
    config: Annotated[Path | None, typer.Option("--config", help="Rig config path.")] = None,
) -> None:
    """Install xArm 7 support, choose each arm's address and gripper and the cameras, and check
    them."""
    from dreamscale.embodiments import XARM7
    from dreamscale.extras import xarm7_extras
    from dreamscale.hardware.xarm7_config import DEFAULT_CONFIG_PATH
    from dreamscale.hardware.xarm7_setup import run_xarm7_setup

    _experimental_notice(XARM7)
    _ensure_extras(xarm7_extras(), label="xArm 7", setup_command="dreamscale robots xarm7 setup")
    _run_robot_command(run_xarm7_setup, config_path=config or DEFAULT_CONFIG_PATH)


@xarm7_app.command("home")
def robots_xarm7_home(
    set_pose: bool = typer.Option(
        False,
        "--set",
        help="Save where the arms are now as home (move them there in UFACTORY Studio first).",
    ),
    config: Annotated[Path | None, typer.Option("--config", help="Rig config path.")] = None,
) -> None:
    """Open the grippers and move both arms slowly to the home pose; the arms then hold."""
    from dreamscale.hardware.xarm7_config import DEFAULT_CONFIG_PATH
    from dreamscale.hardware.xarm7_home import home_xarm7, set_home_xarm7

    _ensure_extras(["xarm7"], label="xArm 7", setup_command="dreamscale robots xarm7 setup")
    _run_robot_command(
        set_home_xarm7 if set_pose else home_xarm7, config_path=config or DEFAULT_CONFIG_PATH
    )


@openarm_app.command("setup")
def robots_openarm_setup(
    config: Annotated[Path | None, typer.Option("--config", help="Rig config path.")] = None,
) -> None:
    """Say which arms and cameras your model was recorded with, on an Anvil Devbox."""
    from dreamscale.embodiments import OPENARM
    from dreamscale.hardware.openarm_config import DEFAULT_CONFIG_PATH
    from dreamscale.hardware.openarm_setup import run_openarm_setup

    _experimental_notice(OPENARM)
    _run_robot_command(run_openarm_setup, config_path=config or DEFAULT_CONFIG_PATH)


@openarm_app.command("home")
def robots_openarm_home(
    set_pose: bool = typer.Option(
        False, "--set", help="Save where the arms are now as home.",
    ),
    config: Annotated[Path | None, typer.Option("--config", help="Rig config path.")] = None,
) -> None:
    """Move the arms slowly to the home pose; they then hold."""
    from dreamscale.hardware.openarm_config import DEFAULT_CONFIG_PATH
    from dreamscale.hardware.openarm_home import home_openarm, set_home_openarm

    _run_robot_command(
        set_home_openarm if set_pose else home_openarm, config_path=config or DEFAULT_CONFIG_PATH
    )


@franka_app.command("recover")
def robots_franka_recover(
    config: Annotated[Path | None, typer.Option("--config", help="Rig config path.")] = None,
) -> None:
    """Clear the arm's error after a reflex, once you have checked why it stopped."""
    from dreamscale.hardware.franka_config import DEFAULT_CONFIG_PATH
    from dreamscale.hardware.franka_runner import recover_franka

    _ensure_extras(["franka"], label="Franka", setup_command="dreamscale robots franka setup")
    _run_robot_command(recover_franka, config_path=config or DEFAULT_CONFIG_PATH)


@hud_app.command("setup")
def integrations_hud_setup(
    api_key: str | None = typer.Option(
        None,
        "--api-key",
        help="Save this HUD API key instead of prompting.",
        hide_input=True,
    ),
) -> None:
    """Install HUD support and save your HUD API key."""
    from dreamscale.integrations import hud as integration

    _ensure_extras(["hud"], label="HUD", setup_command=integration.SETUP_COMMAND)
    _run(integration.run_setup, api_key=api_key)


@hugging_face_app.command("setup")
def integrations_hugging_face_setup(
    token: str | None = typer.Option(
        None, "--token", help="Connect this read token instead of signing in.", hide_input=True,
    ),
    paste: bool = typer.Option(
        False, "--paste", help="Paste a read token instead of signing in with Hugging Face.",
    ),
) -> None:
    """Connect Hugging Face (read-only) to your Dreamscale account: sign in with Hugging Face,
    or a read token."""
    from dreamscale.integrations import hugging_face as integration

    _run(integration.run_setup, token=token, paste=paste)


@hugging_face_app.command("status")
def integrations_hugging_face_status() -> None:
    """Show the connected Hugging Face account and token."""
    from dreamscale.integrations import hugging_face as integration

    status: dict = {}
    _run(lambda: status.update(integration.run_status()))
    if status.get("failed_at"):
        raise typer.Exit(code=1)


@hugging_face_app.command("remove")
def integrations_hugging_face_remove(
    yes: bool = typer.Option(False, "--yes", "-y", help="Remove without asking."),
) -> None:
    """Disconnect Hugging Face: Dreamscale deletes the token."""
    from dreamscale.integrations import hugging_face as integration

    _run(integration.run_remove, yes=yes)


@data_sharing_app.command("status")
def data_sharing_status() -> None:
    """Show each model family offering data sharing, its prices and whether you share."""
    from dreamscale import data_sharing_cmd

    _run(data_sharing_cmd.run_status)


_FAMILY_HELP = "The model family, e.g. Bagel-Robotics-1 (optional while only one offers sharing)."


@data_sharing_app.command("on")
def data_sharing_on(
    family: str | None = typer.Argument(None, help=_FAMILY_HELP),
    accept_terms: bool = typer.Option(
        False, "--accept-terms", help="Accept the family's terms (shown) without asking.",
    ),
) -> None:
    """Share your organization's data on a model family: shows its terms, then starts."""
    from dreamscale import data_sharing_cmd

    _run(data_sharing_cmd.run_on, family=family, accept_terms=accept_terms)


@data_sharing_app.command("off")
def data_sharing_off(
    family: str | None = typer.Argument(None, help=_FAMILY_HELP),
) -> None:
    """Stop sharing your organization's data on a model family."""
    from dreamscale import data_sharing_cmd

    _run(data_sharing_cmd.run_off, family=family)


@terms_app.command("accept")
def terms_accept(
    terms: str = typer.Argument(..., help="The terms' id, as a refused session names it."),
) -> None:
    """Accept a model's licence terms for your organization: shows them, then records it."""
    from dreamscale import terms_cmd

    _run(terms_cmd.run_accept, terms_id=terms)


@inspect_robots_app.command("setup")
def integrations_inspect_robots_setup() -> None:
    """Install Inspect Robots support and check it works."""
    from dreamscale.integrations import inspect_robots as integration

    _ensure_extras(
        [integration.EXTRA], label="Inspect Robots", setup_command=integration.SETUP_COMMAND,
    )
    _run(integration.run_setup)


def _robot_run_command(embodiment):
    """`dreamscale run <robot>`: the shared options, with the robot's own joint units,
    defaults and (for a rig file) --config, all from its dreamscale.embodiments entry."""
    unit = embodiment.unit
    parameters = [
        ("ctx", typer.Context, inspect.Parameter.empty),
        ("instruction", str | None, _instruction_option()),
        ("model", str | None, typer.Option(
            None,
            "--model",
            callback=_model_name,
            help="Required: a model from `dreamscale models list`, or a deployment as "
            "<account>/<slug>."
            if embodiment.policy_models else
            f"Required: your deployment for {embodiment.label}, as <account>/<slug>.",
        )),
        ("mode", str, _mode_option()),
        ("engine", str | None, _engine_option()),
        *([("config", Annotated[Path | None, typer.Option("--config", help="Rig config path.")],
            None)] if embodiment.rig_config else []),
        ("max_actions", int | None, _max_actions_option()),
        ("keep_warm", int | None, _keep_warm_option()),
        ("region", str, _region_option()),
        ("region_fallback", bool | None, typer.Option(
            None, "--region-fallback/--no-region-fallback",
            help="Allow a shared-model session to start in the next supported region if "
            "its preferred region is full. An explicit --region is strict by default.",
        )),
        ("provider", str | None, _provider_option()),
        ("speed", str, _speed_option()),
        ("rtc", str, _rtc_option()),
        ("checkpoint", str | None, _checkpoint_option()),
        ("context", str, _context_option()),
        ("effort", str | None, _effort_option()),
        ("max_cost", float | None, _max_cost_option()),
        ("max_joint_step", float | None, typer.Option(
            embodiment.max_joint_step,
            "--max-joint-step",
            min=0.000001,
            help=f"Max {unit} a command may lead the measured joint position.",
        )),
        ("max_joint_velocity", float | None, typer.Option(
            embodiment.max_joint_velocity,
            "--max-joint-velocity",
            min=0.000001,
            help=f"Joint speed cap in {unit} per second, homing included.",
        )),
        ("action_smoothing", str, _action_smoothing_option()),
        ("smoothing_new_weight", float | None, _smoothing_new_weight_option()),
        ("smoothing_correction_steps", int | None, _smoothing_correction_steps_option()),
        ("smoothing_reference_speed", float | None, _smoothing_reference_speed_option()),
        ("smoothing_time_scale", float | None, _smoothing_time_scale_option()),
        ("savgol", bool, _savgol_option()),
        ("trace_dir", Annotated[Path | None, _trace_dir_option()], None),
        ("trace_images", bool, _trace_images_option()),
        ("hud", bool, _hud_options()[0]),
        ("hud_job", str | None, _hud_options()[1]),
        ("inspect_robots", bool, typer.Option(
            False,
            "--inspect-robots",
            hidden=_LAUNCH_HIDDEN,
            help="Record an Inspect Robots eval log, graded after each task.",
        )),
        ("task", str | None, typer.Option(
            None, "--task", hidden=_LAUNCH_HIDDEN,
            help="Inspect Robots task (needs --inspect-robots).",
        )),
        ("epochs", int | None, typer.Option(
            None, "--epochs", min=1, hidden=_LAUNCH_HIDDEN,
            help="Trials per scene (needs --inspect-robots).",
        )),
        ("log_dir", Annotated[Path | None, typer.Option(
            "--log-dir", hidden=_LAUNCH_HIDDEN,
            help="Eval log directory (needs --inspect-robots; default ./logs).",
        )], None),
        ("verbose", bool, _verbose_option()),
        ("steady_send", bool, _steady_send_options()[0]),
        ("steady_send_ms", str | None, _steady_send_options()[1]),
    ]

    def command(**options) -> None:
        _run_robot(embodiment, **options)

    command.__signature__ = inspect.Signature([
        inspect.Parameter(name, inspect.Parameter.POSITIONAL_OR_KEYWORD, default=default,
                          annotation=annotation)
        for name, annotation, default in parameters
    ])
    command.__annotations__ = {name: annotation for name, annotation, _ in parameters}
    command.__name__ = f"run_{embodiment.name}_command"
    command.__doc__ = f"Run tasks on {embodiment.display_label}."
    return command


def _model_or_deployment(model, checkpoint):
    """`--model <account>/<slug>` (or a bare slug of yours) runs that deployment, as
    `--deployment` does: ``(model, deployment)``."""
    from dreamscale.checkpoints_cmd import is_own_deployment
    from dreamscale.model_names import is_account_ref

    if model is None:
        return model, checkpoint
    if is_account_ref(model):
        if checkpoint is not None and checkpoint != model:
            raise typer.BadParameter(
                f"{model} is a deployment; pass it as --model or --deployment, not both"
            )
        return None, model
    if checkpoint is None and is_own_deployment(model):
        return None, model
    return model, checkpoint


def _deployment_model(embodiment, model, checkpoint):
    """`--deployment ckpt_…`: the model its base runs it as on this robot (a π0.5 deployment
    built for this robot runs as pi0.5). A --model other than the default base's runs as
    given."""
    from dreamscale import errors
    from dreamscale.checkpoints_cmd import deployment_model_for_robot
    from dreamscale.policy.deployment import is_default_base

    if checkpoint in (None, "base") or (model is not None and not is_default_base(model)):
        return model
    try:
        return deployment_model_for_robot(embodiment, checkpoint, model)
    except errors.DreamscaleError as error:
        typer.echo(error.render())
        raise typer.Exit(code=1) from error


def _experimental_notice(embodiment) -> None:
    notice = embodiment.experimental_notice()
    if notice is not None:
        typer.secho(notice, err=True, fg="yellow")


def _run_robot(embodiment, *, ctx, model, instruction, effort, max_cost, config=None,
               **options) -> None:
    from dreamscale.model_names import resolve_llm_model

    region_fallback = options.pop("region_fallback", None)
    _note_engine_ignored(options.pop("engine", None))
    session_options = {"region_fallback": region_fallback} if region_fallback is not None else {}
    from dreamscale.policy.remote import _aconnect

    async def session_connect(*args, **kwargs):
        # _aconnect: the CLI notes a deprecated --provider on stderr once, where aconnect's
        # warning would name the runner's line and abort the run under -W error.
        return await _aconnect(*args, **session_options, **kwargs)
    model, options["checkpoint"] = _model_or_deployment(model, options.get("checkpoint"))
    model = _deployment_model(embodiment, model, options.get("checkpoint"))
    if model is None:
        from dreamscale import errors

        hint = (errors.SEE_MODELS if embodiment.policy_models
                else "See your deployments: dreamscale deployments list")
        raise click.MissingParameter(
            f"Choose what {embodiment.label} runs. {hint}",
            param_hint="'--model'",
            param_type="option",
        )
    model = resolve_llm_model(model)
    _experimental_notice(embodiment)
    inspect_robots, task, epochs, log_dir = (
        options.pop(key) for key in ("inspect_robots", "task", "epochs", "log_dir")
    )
    steady_send = _steady_send(options.pop("steady_send"), options.pop("steady_send_ms"))
    if not inspect_robots and (task is not None or epochs is not None or log_dir is not None):
        raise typer.BadParameter("--task, --epochs and --log-dir need --inspect-robots.")
    hud, hud_job = options["hud"], options["hud_job"]
    _check_hud_options(hud, hud_job)
    if inspect_robots and _is_llm(model):
        raise typer.BadParameter("--inspect-robots records cloud policies, not LLM models.")
    if inspect_robots and hud:
        raise typer.BadParameter("--inspect-robots and --hud each record the run; choose one.")
    extras = list(embodiment.load(embodiment.extras)())
    rig = {"config_path": config} if embodiment.rig_config else {}
    if _is_llm(model):
        if embodiment.run_llm is None:
            raise typer.BadParameter(f"LLM models don't drive {embodiment.label} yet.")
        _reject_policy_options(ctx)
        _ensure_extras(extras, label=embodiment.label, setup_command=embodiment.setup_command)
        from dreamscale.attended.output import ProgressPrinter

        # The same terminal as a policy run: milestones shown, details in the log.
        print_fn = ProgressPrinter(verbose=options["verbose"], robot=embodiment.name)
        try:
            _run_robot_command(
                embodiment.load(embodiment.run_llm),
                model=model,
                instruction=instruction,
                **rig,
                effort=effort or "medium",
                speed=options["speed"],
                max_cost=max_cost,
                max_joint_step=options["max_joint_step"],
                max_joint_velocity=options["max_joint_velocity"],
                print_fn=print_fn,
            )
        finally:
            print_fn.close()
        return
    if effort is not None or max_cost is not None:
        raise typer.BadParameter("--effort and --max-cost apply only to LLM models.")
    _note_provider_deprecated(options["provider"])
    _ensure_extras(
        [
            *extras, *(["trace"] if options["trace_dir"] else []), *(["hud"] if hud else []),
            *(["inspect-robots"] if inspect_robots else []),
        ],
        label=embodiment.label + (" and HUD" if hud else "")
        + (" and Inspect Robots" if inspect_robots else ""),
        setup_command=embodiment.setup_command,
    )
    if hud:
        _ensure_hud_setup()
    options["keep_warm"] = _keep_warm(model, options["keep_warm"], options["checkpoint"])
    from dreamscale.attended.output import ProgressPrinter

    verbose = options.pop("verbose")
    print_fn = ProgressPrinter(verbose=verbose, robot=embodiment.name)
    recorder = None
    try:
        if inspect_robots:
            instruction, recorder = _inspect_robots_recorder(
                embodiment, model=model, instruction=instruction, task=task, epochs=epochs,
                log_dir=log_dir, options=options, print_fn=print_fn,
            )
        _run_robot_command(
            embodiment.load(embodiment.run_policy),
            connect=session_connect,
            model=model,
            instruction=instruction,
            **({"config_path": config} if config is not None else {}),
            **options,
            **({"recorder": recorder} if recorder is not None else {}),
            **({"steady_send": steady_send} if steady_send is not None else {}),
            print_fn=print_fn,
        )
    finally:
        print_fn.close()


def _inspect_robots_recorder(embodiment, *, model, instruction, task, epochs, log_dir, options,
                             print_fn):
    """The tasks to run and the Inspect Robots eval log that records them."""
    from dreamscale.integrations.inspect_robots import plan_tasks
    from dreamscale.integrations.inspect_robots_recorder import InspectRobotsJob
    from dreamscale.policy.runtime.contract import runtime_contract_for_model

    try:
        plan = plan_tasks(
            instruction=instruction, task=task, epochs=epochs,
            max_actions=options["max_actions"],
            action_hz=runtime_contract_for_model(model).action_hz,
        )
    except ValueError as exc:
        raise typer.BadParameter(str(exc)) from exc
    options["max_actions"] = plan.max_actions
    job = InspectRobotsJob(
        model=model, embodiment=embodiment, log_dir=log_dir or "logs", task=plan.task,
        scenes=plan.scenes, max_steps=plan.max_actions, print_fn=print_fn,
    )
    job.announce()
    return plan.instructions, job


def _register_robot_commands() -> None:
    from dreamscale.embodiments import EMBODIMENTS
    from dreamscale.record_cmd import record_command, run_custom_command

    for name, embodiment in EMBODIMENTS.items():
        run_app.command(name, cls=SteadySendCommand, hidden=embodiment.hidden)(
            _robot_run_command(embodiment)
        )
    run_app.command("custom")(run_custom_command)
    app.command("record")(record_command)


_register_robot_commands()


if __name__ == "__main__":
    app()
