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

from functools import partial

from dreamscale_core import bagel_robotics_1_deploy as C

from dreamscale.deploy_bases import (
    Adapter,
    Base,
    DeployBase,
    ExportedBase,
    Presentation,
    Session,
    cmd,
)
from dreamscale.deploy_bases.presentation import joint_camera_summary

NAME = C.BAGEL_ROBOTICS_1_BASE_MODEL
# The custom preset a create names, and its build's steps, as `deployments create --wait` shows
# them.
CLI = Base({C.PRESET: C.PRESET_LABEL}, (
    ("Finding the export", ("building", "resolving", "checking")),
    ("Downloading", ("downloading",)),
    ("Saving", ("validating", "sealing", "built")),
    ("Testing on a server", ("qualifying", "ready", "failed")),
), None)


bagel_robotics_1_robot_line = partial(joint_camera_summary, C.BAGEL_ROBOTICS_1_PUBLIC_NAME)


def bagel_robotics_1_found_lines(found: dict) -> list[str]:
    """What Detect read from a Bagel-Robotics-1 export (its robot, its cameras by role, and
    whether it was trained for RTC), as `deployments inspect` prints it."""
    detected = found.get("detected") or {}
    lines = ["Robot: " + bagel_robotics_1_robot_line({"embodiment": detected})]
    cameras = detected.get("cameras") or []
    if cameras:
        lines.append("Cameras: " + ", ".join(f"{c.get('key')} ({c.get('role')})"
                                             for c in cameras))
    if detected.get("action_space") == "model_defined":
        lines.append("Actions: the robot's own targets (it waits for each chunk)")
    rtc = found.get("rtc") or {}
    delay = rtc.get("trained_max_delay") or detected.get("trained_rtc_max_delay") or 0
    if rtc.get("method") == "trained" or delay > 0:
        lines.append(f"RTC: trained (up to {int(delay)} steps)")
    else:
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


EXPORTED = ExportedBase(
    "Bagel-Robotics-1",
    "dreamscale.policy.bagel_robotics_1_deployment:BagelRobotics1SessionDeployment",
    "dreamscale.policy.bagel_robotics_1_deployment:runtime_contract",
    # Its server reads one state vector; a two-arm robot's state is flattened to it.
    state="convert",
)
BASE = DeployBase(
    family="bagel_robotics_1",
    name=NAME,
    label=C.BAGEL_ROBOTICS_1_PUBLIC_NAME,
    cli=CLI,
    adapter=Adapter(
        presentation=Presentation(
            robot_line=bagel_robotics_1_robot_line,
            found_lines=bagel_robotics_1_found_lines,
        ),
        runtime=Session(
            exported=EXPORTED,
            catalog_exports={C.BAGEL_ROBOTICS_1_YAM_CATALOG_MODEL: EXPORTED},
            records_rollouts=True,
        ),
        refuse_import=refuse_import,
    ),
)
