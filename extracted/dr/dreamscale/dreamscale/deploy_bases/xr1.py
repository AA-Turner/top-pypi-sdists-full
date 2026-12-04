"""Xiaomi-Robotics-1 deployments in the SDK: a run folder upstream's ``xr1/`` trainer wrote (or a
Dreamscale training export), on the bimanual YAM preset or a custom robot, absolute end-effector
rows, RTC off or trained (dreamscale_core.xr1_deploy is the contract).

Its checkpoints don't record their robot, so a create declares it: ``--preset bimanual_yam``
(the default), or a custom robot's arms, cameras (by view, with the crop each trained with),
waist, mobile base, end-effector frame and units. Its sessions' contract is
dreamscale.policy.xr1_deployment. `dreamscale run yam --deployment` drives a deployment of the
bimanual YAM preset (``robots``, ``robot_adapters``: dreamscale.hardware.xr1_yam turns the rig's
joints into its end-effector state and its pose rows into joint targets); a custom robot's runs
from Python: ``dreamscale.connect("xiaomi-robotics-1", deployment=...)``.

``run_add_xr1`` is `deployments create --base xiaomi-robotics-1` without the CLI.
"""

from __future__ import annotations

import time
from pathlib import Path

from dreamscale_core import xr1_deploy as C
from dreamscale_core.create_fields import CreateRefused, normalize_fields
from dreamscale_core.families import XR1

from dreamscale.deploy_bases import (
    Adapter,
    Base,
    CheckpointImport,
    DeployBase,
    ExportedBase,
    Fact,
    Presentation,
    Session,
    cmd,
    create_flags,
    deployment_command,
)
from dreamscale.deploy_bases.presentation import prefix_part, preset_parts

NAME = C.XR1_BASE_MODEL
LABEL = C.XR1_PUBLIC_NAME
# Its presets and its build's steps, as `deployments create --wait` shows them.
CLI = Base({C.PRESET: C.PRESET_LABEL, "custom": "Custom"}, (
    ("Finding the export", ("building", "resolving", "checking")),
    ("Downloading", ("downloading",)),
    ("Saving", ("validating", "sealing", "built")),
    ("Testing on a server", ("qualifying", "ready", "failed")),
), None)
_ROBOT_FLAGS = "--arm, --camera, --ee-frame, --joint-unit, --gripper-unit"


# --- rows ---------------------------------------------------------------------------------------


def xr1_robot_line(checkpoint: dict) -> str:
    """One line for a Xiaomi-Robotics-1 deployment: robot, widths, geometry, rate and RTC.
    Before its build reads the checkpoint, a row holds only what its create sent."""
    spec = checkpoint.get("embodiment") or {}
    parts = preset_parts(LABEL, CLI.presets, spec)
    if spec.get("action_horizon") is not None:
        parts.append(f"{spec.get('executed_actions')} of {spec['action_horizon']} actions at "
                     f"{cmd.hz_text(spec.get('action_hz'))} Hz"
                     + (f" (each answer returns all {spec['action_horizon']})"
                        if spec.get("full_chunk") else ""))
    parts.extend(prefix_part(checkpoint, show_training=True))
    return " · ".join(parts)


def _arms_line(spec: dict) -> str | None:
    arms = [f"{arm.get('side')} ({arm.get('joints')} joints)" for arm in spec.get("arms") or []]
    if not arms:
        return None
    return ", ".join(arms + ["waist"] * bool(spec.get("waist"))
                     + ["mobile base"] * bool(spec.get("base") or spec.get("base_components")))


def _base_components(spec: dict) -> list[str]:
    return [str(c) for c in spec.get("base_components") or []]


def _camera(camera: dict) -> str:
    crop = camera.get("crop")
    return f"{camera.get('key')} → {camera.get('view')}" + (
        f" (crop {', '.join(map(str, crop))})" if crop else "")


def _xr1_facts(checkpoint: dict) -> list[Fact]:
    spec = checkpoint.get("embodiment") or {}
    arms = _arms_line(spec)
    cameras = ", ".join(_camera(camera) for camera in spec.get("cameras") or [])
    base = _base_components(spec)
    frame = ([Fact("frame", "frame", f"{spec['ee_frame']} · joints {spec.get('joint_unit')} · "
                                     f"gripper {spec.get('gripper_unit')}")]
             if spec.get("ee_frame") and spec.get("arms") else [])
    actions = ("absolute end-effector poses (xyz, 6D rotation, gripper per arm); the robot "
               "holds its measured pose between chunks")
    vector = spec.get("vector") or {}
    if vector:
        hold = ("holds its measured values" if vector.get("hold", "measured") == "measured"
                else "holds zeros")
        actions = (f"{vector.get('action')} values, absolute, in your data's order and units "
                   f"(from a state of {vector.get('state')}); between chunks the robot {hold}")
    elif base and not spec.get("arms"):
        actions = (f"the mobile base's {', '.join(base)}, absolute, in your data's units; "
                   "between chunks the base holds still (zero velocity)")
    elif base:
        actions += f"; then the mobile base's {', '.join(base)} (still between chunks)"
    return [
        *([Fact("arms", "arms", arms)] if arms else []),
        *([Fact("base", "base", f"mobile base ({', '.join(base)})")] if base else []),
        *([Fact("cameras", "cameras", cameras)] if cameras else []),
        *frame,
        Fact("actions", "actions", actions),
    ]


def _trained(found: dict) -> int:
    trained = (found.get("rtc") or {}).get("trained_max_delay")
    if trained is None:
        trained = (found.get("detected") or {}).get("trained_rtc_max_delay") or 0
    return trained


def xr1_found_lines(found: dict) -> list[str]:
    """What Detect read from a run folder: its checkpoint, its robot (the declared one, which
    the checkpoint doesn't record) and its RTC."""
    checkpoint = found.get("checkpoint") or {}
    step = checkpoint.get("step")
    detected = found.get("detected") or {}
    trained = _trained(found)
    lines = []
    if checkpoint.get("path"):
        lines.append(f"Checkpoint: {checkpoint['path']}"
                     + (f" (step {step:,})" if isinstance(step, int) else ""))
    lines += [
        "Robot: " + (xr1_robot_line({"embodiment": detected}) if detected.get("preset") else
                     f"declared at create (--preset {C.PRESET}, or --preset custom with "
                     f"{_ROBOT_FLAGS}); the checkpoint doesn't record it"),
        "RTC: " + (f"trained with prefixes up to {trained} actions (default: trained, prefix "
                   f"up to {trained})" if trained else "trained without prefixes (off)"),
    ]
    lines += [f"Note: {warning}" for warning in found.get("warnings") or []]
    return lines


# --- `deployments create` -----------------------------------------------------------------------


def xr1_embodiment(*, preset=None, cameras=None, arms=None, waist=None, base=None,
                   ee_frame=None, joint_unit=None, gripper_unit=None, executed=None,
                   hz=None) -> dict:
    """The embodiment a create sends: the preset or a complete custom robot, plus any rate or
    executed rows per chunk. Core's create fields resolve the preset; the robot's arm order,
    camera order and crop are checked before the checkpoint is read."""
    if preset not in (None, *C.PRESETS):
        raise cmd.invalid_deployment(f"{LABEL} runs preset {C.PRESET} or a custom robot",
                                     f"use --preset {C.PRESET} or --preset custom")
    try:
        parsed_arms = None if arms is None else [C.Xr1Arm.model_validate(arm) for arm in arms]
        parsed_cameras = None if cameras is None else [C.Xr1Camera.model_validate(
            {**camera, "crop": None if camera.get("crop") is None else tuple(camera["crop"])}
        ) for camera in cameras]
    except (AttributeError, TypeError, ValueError) as error:
        raise cmd.invalid_deployment(f"invalid {LABEL} robot: {_message(error)}",
                                     f"fix {_ROBOT_FLAGS}") from None
    if parsed_arms is not None:
        sides = [arm.side for arm in parsed_arms]
        if not sides or sides != [s for s in C.SIDES if s in sides]:
            raise cmd.invalid_deployment(
                "arms are 1-2 distinct sides, left before right",
                "pass --arm side:joints for each arm, for example --arm left:6 --arm right:6",
            )
    if parsed_cameras is not None:
        views = [camera.view for camera in parsed_cameras]
        if (len(set(views)) != len(views) or views != [v for v in C.VIEWS if v in views]
                or len({camera.key for camera in parsed_cameras}) != len(views)):
            raise cmd.invalid_deployment(
                "cameras are 1-3 distinct robot keys, each filling a distinct view",
                f"pass --camera in the order {', '.join(C.VIEWS)}",
            )
    robot = {
        "preset": preset,
        "cameras": (None if parsed_cameras is None
                    else [camera.model_dump(mode="json") for camera in parsed_cameras]),
        "arms": (None if parsed_arms is None
                 else [arm.model_dump(mode="json") for arm in parsed_arms]),
        "waist": bool(waist), "base": bool(base), "ee_frame": ee_frame,
        "joint_unit": joint_unit, "gripper_unit": gripper_unit,
    }
    try:
        embodiment = normalize_fields(
            XR1.deploy.create_fields, XR1.deploy.presets, {"embodiment": robot},
        )["embodiment"]
    except CreateRefused as error:
        raise cmd.invalid_deployment(
            str(error), f"pass {_ROBOT_FLAGS} with --preset custom, or omit robot overrides "
            f"and use --preset {C.PRESET}",
        ) from None
    if embodiment["preset"] == C.PRESET:
        embodiment = {"preset": C.PRESET}
    if executed is not None:
        # The checkpoint's chunk bounds it (30 rows, or its run's): the server checks that.
        if type(executed) is not int or not 1 <= executed <= C.MAX_ACTION_HORIZON:
            raise cmd.invalid_deployment(
                f"--executed is 1-{C.MAX_ACTION_HORIZON} actions per chunk, "
                "within the checkpoint's chunk",
                f"pass --executed 1-{C.ACTION_HORIZON} (a 30-row checkpoint)",
            )
        embodiment["executed_actions"] = executed
    if hz is not None:
        if isinstance(hz, bool) or not isinstance(hz, int | float) or not 0 < hz <= 100:
            raise cmd.invalid_deployment("--hz is the rate the data was recorded at (0-100)",
                                         "pass --hz 30, say")
        embodiment["action_hz"] = float(hz)
    return embodiment


def run_add_xr1(*, repo: str, revision=None, name=None, hf_token=None, path=None,
                preset=None, cameras=None, arms=None, waist=None, base=None, ee_frame=None,
                joint_unit=None, gripper_unit=None, executed=None, hz=None, rtc=None,
                rtc_prefix=None, region="auto", wait=True, keep_warm=None, slug=None,
                region_fallback=None, client_factory=None, print_fn=print, sleep=time.sleep):
    """Read a run folder (a Hub repo or a local folder), pin the resolved commit, and deploy it
    on the robot the create declares (``xr1_embodiment``). RTC: trained where the checkpoint
    trained with prefixes (with every prefix row it trained, or ``rtc_prefix``), else off."""
    if client_factory is None:
        from dreamscale.control import ControlPlaneClient

        client_factory = ControlPlaneClient
    embodiment = xr1_embodiment(
        preset=preset, cameras=cameras, arms=arms, waist=waist, base=base, ee_frame=ee_frame,
        joint_unit=joint_unit, gripper_unit=gripper_unit, executed=executed, hz=hz,
    )
    if rtc not in (None, *C.RTC_METHODS):
        raise cmd.invalid_deployment(
            f"{LABEL} runs RTC off or trained", "use --rtc off or --rtc trained"
        )
    if rtc_prefix is not None and rtc == "off":
        raise cmd.invalid_deployment(
            "--rtc-prefix goes with trained RTC", "omit --rtc-prefix, or --rtc off"
        )
    region = cmd.check_region(client_factory, NAME, LABEL, region, print_fn=print_fn)
    folder = cmd.local_source(repo, NAME)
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
    if found.get("source_format") != C.XR1_SOURCE_FORMAT:
        raise cmd.invalid_deployment(f"the server did not read a {LABEL} run folder",
                                     "update the SDK and retry")
    for line in xr1_found_lines(found):
        print_fn(line)
    trained = _trained(found)
    method = rtc or ("trained" if rtc_prefix is not None else None)
    if method == "trained" and not trained:
        raise cmd.invalid_deployment(
            "this checkpoint trained without prefixes, so it can't run trained RTC",
            "omit --rtc (it runs RTC off)",
        )
    if rtc_prefix is not None and not 1 <= rtc_prefix <= trained:
        raise cmd.invalid_deployment(
            f"the RTC prefix is 1-{trained} actions (what the checkpoint was trained on)",
            f"pass --rtc-prefix 1-{trained}",
        )
    source = found.get("request") or {}
    local = {}
    if folder:
        local = {
            "upload_id": cmd.upload_checkpoint(
                client_factory, folder, found, print_fn, base_model=NAME
            ),
            "source_format": C.XR1_SOURCE_FORMAT, "shown": str(Path(repo).expanduser()),
        }
        repo, name = None, name or folder.label
    else:
        repo, revision = source["repo"], source["revision"]
    return cmd.run_add(
        repo=repo, model=NAME, revision=revision, name=name, hf_token=token,
        embodiment=embodiment, region=region, wait=wait,
        client_factory=client_factory, print_fn=print_fn, sleep=sleep,
        keep_warm=keep_warm, slug=slug,
        source_path=source.get("source_path") or (found.get("source") or {}).get("path", ""),
        rtc_method=method, rtc_max_delay=rtc_prefix, region_fallback=region_fallback, **local,
    )


def _create_options(*, given, preset, camera, hz, executed, steps, joint_unit, rtc,
                    rtc_prefix, region, keep_warm) -> dict:
    robot, region, method = create_flags.prefix_options(
        BASE, given, region=region, rtc=rtc, keep_warm=keep_warm,
        preset_error=f"--preset is {C.PRESET} or custom for {LABEL}",
        preset=preset, camera=camera, hz=hz, executed=executed, steps=steps,
        joint_unit=joint_unit,
    )
    return {
        "preset": robot.get("preset"),
        "cameras": robot.get("cameras"),
        "arms": robot.get("arms"),
        "waist": robot.get("waist"),
        "base": robot.get("base"),
        "ee_frame": robot.get("ee_frame"),
        "joint_unit": robot.get("joint_unit"),
        "gripper_unit": robot.get("gripper_unit"),
        "executed": robot.get("executed_actions"),
        "hz": robot.get("action_hz"),
        "rtc": method,
        "rtc_prefix": rtc_prefix,
        "region": region,
    }


def _message(error: ValueError) -> str:
    errors = getattr(error, "errors", None)
    if callable(errors):
        return str(errors()[0].get("msg"))
    return str(error)


# --- `dreamscale run` ----------------------------------------------------------------------------

# The rig `dreamscale run` drives the YAM preset on (dreamscale.embodiments.YAM).
_YAM = "yam"


def _runs_on_yam(spec: dict) -> bool:
    """A deployment of the bimanual YAM preset, its poses in YAM's end-effector frame."""
    return spec.get("preset") == C.PRESET and spec.get("ee_frame", C.YAM_EE_FRAME) == C.YAM_EE_FRAME


def runner(embodiment, checkpoint_id, row, model):
    """The model `dreamscale run <robot> --deployment` runs: the base on `dreamscale run yam`
    for the YAM preset (dreamscale.hardware.xr1_yam); a clear error, naming how to run it,
    otherwise: a custom robot has no runner and runs from Python."""
    spec = row.get("embodiment") or {}
    if _runs_on_yam(spec) and embodiment.name == _YAM:
        return NAME
    if _runs_on_yam(spec):
        raise cmd.invalid_deployment(
            f"{checkpoint_id} is a {LABEL} deployment for {C.PRESET_LABEL}, which `dreamscale "
            f"run {embodiment.name}` doesn't drive",
            f"run it with `dreamscale run {_YAM} --deployment {checkpoint_id}`",
            cause=f"`dreamscale run {embodiment.name}` drives {embodiment.label} only",
        )
    raise cmd.invalid_deployment(
        f"{checkpoint_id} is a {LABEL} deployment for a custom robot, which `dreamscale run` "
        "doesn't drive",
        f'drive it from Python: dreamscale.connect("{NAME}", deployment="{checkpoint_id}"), '
        "then policy.next_action(...) with your robot's state "
        "(dreamscale.policy.xr1_deployment.robot_state); turn its end-effector targets into "
        "joint targets on your robot",
        cause=f"`dreamscale run` drives {LABEL} deployments of the {C.PRESET} preset only",
    )


run_command = deployment_command(C.runner_for, python_model=NAME)


# --- `deployments rtc` --------------------------------------------------------------------------


EXPORTED = ExportedBase(
    LABEL,
    "dreamscale.policy.xr1_deployment:Xr1SessionDeployment",
    "dreamscale.policy.xr1_deployment:runtime_contract",
    # One plain vector of joints and end-effector poses: a helper's joint-only state isn't it.
    state="refuse",
)
BASE = DeployBase(
    family="xr1",
    name=NAME,
    label=LABEL,
    cli=CLI,
    aliases=("xr1",),
    adapter=Adapter(
        presentation=Presentation(
            robot_line=xr1_robot_line,
            facts=_xr1_facts,
            found_lines=xr1_found_lines,
        ),
        runtime=Session(
            exported=EXPORTED, runner=runner, run_command=run_command,
            # The bimanual YAM preset's absolute end-effector rows, turned into joint targets.
            robot_adapters={_YAM: "dreamscale.hardware.xr1_yam"},
        ),
        checkpoint=CheckpointImport(f"{__name__}:run_add_xr1", _create_options),
        bound_prefix=True,
        recorded_runners=True,
        local_archive=True,
    ),
)
