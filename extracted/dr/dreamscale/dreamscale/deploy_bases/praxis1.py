"""Praxis-1 deployments in the SDK: its base as the CLI and the policy runtime know it
(``dreamscale.deploy_bases`` loads it by the family manifest's id).

Scaffolded by scripts/new_model.py --contract-from-checkpoint; listed (``listed_as``). No robot
is fixed, though `dreamscale run xarm7` drives its exports of bimanual xArm 7 recordings
(``robots``, ``runner``): each checkpoint's export declares its cameras, widths, rate and chunk,
and a create names the custom preset. So its create (the CLI's `deployments create` options,
then Detect the export and create with what the robot names), its robot line (from the
checkpoint row's embodiment) and Detect's lines are its own. See InternW0's CheckpointImport
declaration and internw0_robot_line, and Hy-VLA's hy_vla_found_lines for examples. Its sessions'
contract is dreamscale.policy.praxis1_deployment.

RTC (experimental) is the export's: trained where its training ran with committed prefixes (and
its build passed the RTC checks), else off; `deployments rtc` turns it off or caps the prefix in
whole 4-row action tokens.

It has no engine setting: Praxis-1 always runs its fast engine.
"""

from __future__ import annotations

import time
from functools import partial

from dreamscale_core.praxis1_deploy import RTC_TOKEN_ROWS

from dreamscale.control import ControlPlaneClient
from dreamscale.deploy_bases import (
    Adapter,
    Base,
    CheckpointImport,
    DeployBase,
    ExportedBase,
    Presentation,
    Session,
    cli,
    cmd,
    create_flags,
    deployment_command,
)
from dreamscale.deploy_bases.presentation import joint_camera_summary

NAME = "praxis-1-base"
SOURCE_FORMAT = "praxis1"
# The custom preset a create names, and its build's steps, as `deployments create --wait` shows
# them.
CLI = Base({"custom": "Custom"}, (
    ("Finding the export", ("building", "resolving", "checking")),
    ("Downloading", ("downloading",)),
    ("Saving", ("validating", "sealing", "built")),
    ("Testing on a server", ("qualifying", "ready", "failed")),
), None)


praxis1_robot_line = partial(joint_camera_summary, "Praxis-1")


def praxis1_found_lines(found: dict) -> list[str]:
    """What Detect read from a Praxis-1 export: its robot and its cameras."""
    detected = found.get("detected") or {}
    lines = ["Robot: " + praxis1_robot_line({"embodiment": detected})]
    cameras = detected.get("cameras") or []
    if cameras:
        lines.append("Cameras: " + ", ".join(f"{c.get('key')} ({c.get('role')})"
                                             for c in cameras))
    rtc = found.get("rtc") or {}
    trained = rtc.get("trained_max_delay") if rtc.get("method") == "trained" else None
    lines.append(f"RTC: trained, experimental (prefix up to {trained} actions)" if trained
                 else "RTC: off")
    lines += [f"Note: {warning}" for warning in found.get("warnings") or []]
    return lines


def praxis1_rtc(checkpoint: dict) -> str | None:
    """`trained, experimental (prefix up to 8 of 20 actions)` or `off` (``prefix_rtc``)."""
    return cmd.prefix_rtc(checkpoint, note="experimental")


def set_rtc(row, checkpoint_id, method, max_delay, client_factory, print_fn) -> dict:
    """`deployments rtc`: off, or trained with a prefix cap in whole 4-row action tokens within
    what the checkpoint trained (the server checks it too)."""
    trained = row.get("trained_rtc_max_delay") or 0
    if method == "trained" and max_delay is not None and trained and (
        not RTC_TOKEN_ROWS <= max_delay <= trained or max_delay % RTC_TOKEN_ROWS
    ):
        caps = ", ".join(str(rows) for rows in range(RTC_TOKEN_ROWS, trained + 1,
                                                     RTC_TOKEN_ROWS))
        raise cmd.invalid_deployment(
            f"the prefix cap is whole action tokens of {RTC_TOKEN_ROWS} actions, at most "
            f"{trained} (what the checkpoint was trained on)",
            f"pass --max-delay {caps}, or omit it for {trained}",
        )
    return cmd.set_prefix_rtc(row, checkpoint_id, method, max_delay, client_factory, print_fn,
                               label="Praxis-1", describe=praxis1_rtc,
                               untrained_fix="it runs RTC off; train with `dreamscale train "
                               "--rtc` to use it")


ROBOT_LABELS = {
    "yam": "bimanual YAM",
    "so101": "SO-101",
    "franka": "Franka",
    "xarm7": "bimanual xArm 7",
}


def praxis1_robot(declared) -> str | None:
    """The robot whose `dreamscale run` drives a Praxis-1 deployment (a row's ``embodiment``):
    yam, so101, franka, or xarm7 for joint-target exports matching those rigs, else None."""
    from dreamscale.policy.praxis1_deployment import (
        franka_camera_keys,
        so101_camera_keys,
        xarm7_camera_keys,
        yam_camera_keys,
    )

    for robot, keys in (
        ("so101", so101_camera_keys),
        ("franka", franka_camera_keys),
        ("yam", yam_camera_keys),
        ("xarm7", xarm7_camera_keys),
    ):
        if keys(declared) is not None:
            return robot
    return None


run_command = deployment_command(praxis1_robot)


def runner(embodiment, checkpoint_id, row, model):
    """`dreamscale run <robot> --deployment`: the base for a deployment of that robot's
    recordings (SO-101, Franka, bimanual YAM, or bimanual xArm 7); any other runs from Python,
    with the cameras and state its contract names."""
    declared = row.get("embodiment") or {}
    robot = praxis1_robot(declared)
    if robot == embodiment.name:
        return NAME
    if robot is not None:
        label = ROBOT_LABELS[robot]
        raise cmd.invalid_deployment(
            f"{checkpoint_id} is a Praxis-1 deployment for {label}, not {embodiment.label}",
            f"run it with `dreamscale run {robot} --deployment {checkpoint_id}`",
            cause=f"`dreamscale run {embodiment.name}` drives {embodiment.label} only",
        )
    cameras = ", ".join(f'"{c.get("key")}": frame' for c in declared.get("cameras") or [])
    raise cmd.invalid_deployment(
        f"{checkpoint_id} is a Praxis-1 deployment `dreamscale run` doesn't drive",
        f'drive it from Python: dreamscale.connect(deployment="{checkpoint_id}"), then '
        f"policy.next_action(dreamscale.robot.observation(cameras={{{cameras}}}, "
        f"state=[{declared.get('state_dim')} values]), ...)",
        cause="`dreamscale run` drives Praxis-1 deployments of SO-101, Franka, bimanual YAM, or "
        "bimanual xArm 7 joint targets",
    )


def run_add_praxis1(*, repo: str, revision=None, name=None, hf_token=None, path=None,
                    executed=None, joint_unit=None, cameras=None, region="auto", wait=True,
                    keep_warm=None, slug=None, region_fallback=None, rtc_method=None,
                    client_factory=ControlPlaneClient, print_fn=print, sleep=time.sleep):
    """Read a Praxis-1 fine-tune's export (a Hub repo or a local folder), pin the resolved
    commit, and deploy it. The export owns its robot (cameras by role, widths, joint names,
    grippers, normalization); a create may name the robot's camera keys, run fewer actions
    per chunk and name its joint unit. RTC is the export's unless ``rtc_method`` says "off".
    (A managed training run deploys from its own page.)"""
    region = cmd.check_region(client_factory, NAME, "Praxis-1", region, print_fn=print_fn)
    folder = cmd.local_checkpoint.scan(repo) if cmd.local_checkpoint.is_local_folder(repo) else None
    if folder and (revision is not None or hf_token is not None):
        raise cmd.invalid_deployment(
            "a local folder has no Hub revision or token", "omit --revision and --hf-token"
        )
    token = cmd.hugging_face.token(hf_token) if folder is None else None
    if folder:
        found = cmd.inspect_local(client_factory, folder, print_fn, path=path, base=NAME)
    else:
        _, found = cmd.inspect_with_status(
            client_factory, repo, revision, token, print_fn, base=NAME, path=path,
        )
    if found.get("source_format") != SOURCE_FORMAT:
        raise cmd.invalid_deployment("the server did not read a Praxis-1 export",
                           "update the SDK and retry")
    embodiment: dict = {"preset": "custom"}
    if executed is not None:
        embodiment["executed_actions"] = executed
    if joint_unit is not None:
        embodiment["joint_unit"] = joint_unit
    if cameras:
        embodiment["cameras"] = cameras
    source = found.get("request") or {}
    local = {}
    if folder:
        local = {
            "upload_id": cmd.upload_checkpoint(
                client_factory, folder, found, print_fn, base_model=NAME
            ),
            "source_format": SOURCE_FORMAT, "shown": str(folder.root),
        }
        repo, name = None, name or folder.label
    else:
        repo, revision = source["repo"], source["revision"]
    return cmd.run_add(
        repo=repo, model=NAME, revision=revision, name=name, hf_token=token,
        embodiment=embodiment, region=region, wait=wait,
        client_factory=client_factory, print_fn=print_fn, sleep=sleep,
        keep_warm=keep_warm, slug=slug, source_path=source.get("source_path", ""),
        # None: trained where the export trained with committed prefixes, else off.
        rtc_method=rtc_method, region_fallback=region_fallback, **local,
    )


def _create_options(*, given, preset, camera, hz, executed, steps, joint_unit, rtc,
                    rtc_prefix, region, keep_warm) -> dict:
    """`deployments create --base praxis-1-base`: the export owns the robot and its RTC; the CLI
    passes --path, --rtc off and the robot flags its create fields declare (create_flags)."""
    if (rtc_prefix is not None or rtc not in (None, "off")
            or given.get("rtc_max_delay") is not None):
        raise cli.typer.BadParameter("Praxis-1 reads its RTC from the export; omit --rtc-prefix "
                                     "and --rtc-max-delay, and pass --rtc off or no --rtc.")
    robot = create_flags.embodiment(BASE, given, preset=preset, camera=camera, hz=hz,
                                    executed=executed, steps=steps, joint_unit=joint_unit)
    return {
        "executed": robot.get("executed_actions"),
        "joint_unit": robot.get("joint_unit"),
        "cameras": robot.get("cameras"),
        "rtc_method": rtc,
    }


EXPORTED = ExportedBase(
    "Praxis-1",
    "dreamscale.policy.praxis1_deployment:Praxis1SessionDeployment",
    "dreamscale.policy.praxis1_deployment:runtime_contract",
)
BASE = DeployBase(
    family="praxis1",
    name=NAME,
    label="Praxis-1",
    cli=CLI,
    adapter=Adapter(
        presentation=Presentation(
            robot_line=praxis1_robot_line,
            describe_rtc=praxis1_rtc,
            found_lines=praxis1_found_lines,
            lists_rtc=False,
        ),
        runtime=Session(
            exported=EXPORTED, runner=runner, run_command=run_command,
            # Joint-target fine-tunes on SO-101, Franka, bimanual YAM, and bimanual xArm 7.
            robots=("xarm7", "yam", "so101", "franka"),
            robot_observe={
                "xarm7": "dreamscale.policy.praxis1_deployment:xarm7_deployment_observe",
                "yam": "dreamscale.policy.praxis1_deployment:yam_deployment_observe",
                "franka": "dreamscale.policy.praxis1_deployment:franka_deployment_observe",
            },
        ),
        checkpoint=CheckpointImport(f"{__name__}:run_add_praxis1", _create_options),
        rtc_setter=set_rtc,
    ),
)
