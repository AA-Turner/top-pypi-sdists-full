"""Bagel-Robotics-1 deployments in the SDK: its base as the CLI and the policy runtime know it
(``dreamscale.deploy_bases`` loads it by the family manifest's id), unlisted until Core releases
its family. No robot is fixed: each checkpoint declares its cameras, widths, rate and chunk. Its
weights enter only through the organization's own training runs, so `deployments create --base
bagel-robotics-1-base` refuses every source and points to `dreamscale train deploy`, which deploys
a run's checkpoint with the robot its dataset defined. Its robot line (from the checkpoint row's
embodiment) and Detect's lines are its own. Its sessions' contract is
dreamscale.policy.bagel_robotics_1_deployment.
"""

from __future__ import annotations

from dreamscale_core import bagel_robotics_1_deploy as C

from dreamscale.deploy_bases import (
    Base,
    Create,
    DeployBase,
    Detect,
    ExportedBase,
    Session,
    Show,
    cli,
    cmd,
)

NAME = C.BAGEL_ROBOTICS_1_BASE_MODEL
# The custom preset a create names, and its build's steps, as `deployments create --wait` shows
# them.
CLI = Base({C.PRESET: C.PRESET_LABEL}, (
    ("Finding the export", ("building", "resolving", "checking")),
    ("Downloading", ("downloading",)),
    ("Saving", ("validating", "sealing", "built")),
    ("Testing on a server", ("qualifying", "ready", "failed")),
), None)


def bagel_robotics_1_robot_line(checkpoint: dict) -> str:
    """`Bagel-Robotics-1 · 14 joints · 3 cameras · 16 of 32 actions at 25 Hz`, from the
    checkpoint row's embodiment (what its export declared; before its build, only what its
    create sent)."""
    spec = checkpoint.get("embodiment") or {}
    parts = ["Bagel-Robotics-1"]
    if spec.get("action_dim") is not None:
        parts.append(f"{spec['action_dim']} joints" if spec.get("action_space") ==
                     "absolute_joint_position" else f"{spec['action_dim']} values")
    if spec.get("cameras"):
        count = len(spec["cameras"])
        parts.append(f"{count} camera{'s' if count != 1 else ''}")
    if spec.get("action_horizon") is not None:
        parts.append(f"{spec.get('executed_actions')} of {spec['action_horizon']} actions at "
                     f"{cmd.hz_text(spec.get('action_hz'))} Hz")
    return " · ".join(parts)


def bagel_robotics_1_found_lines(found: dict) -> list[str]:
    """What Detect read from a Bagel-Robotics-1 export (its robot, its cameras by role; RTC is
    off), as `deployments inspect` prints it."""
    detected = found.get("detected") or {}
    lines = ["Robot: " + bagel_robotics_1_robot_line({"embodiment": detected})]
    cameras = detected.get("cameras") or []
    if cameras:
        lines.append("Cameras: " + ", ".join(f"{c.get('key')} ({c.get('role')})"
                                             for c in cameras))
    if detected.get("action_space") == "model_defined":
        lines.append("Actions: the robot's own targets (it waits for each chunk)")
    lines.append("RTC: off")
    lines += [f"Note: {warning}" for warning in found.get("warnings") or []]
    return lines


# Where its deployments come from, as every refusal of another source says it.
TRAIN_DEPLOY = "dreamscale train deploy tr_…"


def refuse_import(repo=None) -> None:
    """A Bagel-Robotics-1 deployment is one of the organization's own training runs: a Hub
    repo, a local folder or a downloaded run is refused, with the command that deploys a run."""
    raise cmd.invalid_deployment(
        "Bagel-Robotics-1 deploys only your own Bagel-Robotics-1 training runs",
        f"deploy one of your Bagel-Robotics-1 training runs: `{TRAIN_DEPLOY}` (`dreamscale "
        "train list` lists them)",
        cause="its weights enter and leave only through Dreamscale Training (no Hugging Face or "
        "folder import)",
    )


def _create_bagel_robotics_1(
    *, repo, given, preset, camera, hz, path, executed, steps, joint_unit, rtc, rtc_prefix,
    revision, name, hf_token, region, wait, keep_warm, slug, region_fallback=None,
) -> None:
    """`deployments create --base bagel-robotics-1-base`, every option the CLI passes (cli.py's
    `deployments create`): refused whatever it names, before any request, with the command
    that deploys a training run (``refuse_import``)."""
    cli.run_or_exit(refuse_import, repo=repo)


EXPORTED = ExportedBase(
    "Bagel-Robotics-1",
    "dreamscale.policy.bagel_robotics_1_deployment:BagelRobotics1SessionDeployment",
    "dreamscale.policy.bagel_robotics_1_deployment:runtime_contract",
)
BASE = DeployBase(
    family="bagel_robotics_1", name=NAME, label=C.BAGEL_ROBOTICS_1_PUBLIC_NAME, cli=CLI,
    create=Create(command=_create_bagel_robotics_1),
    show=Show(robot_line=bagel_robotics_1_robot_line),
    detect=Detect(as_itself=True, found_lines=bagel_robotics_1_found_lines),
    session=Session(exported=EXPORTED),
)
