"""LingBot-VA deployments in the SDK: a portable Hugging Face export or local folder, Bimanual YAM /
SO-101 / Franka DROID presets or custom robot, RTC off; `dreamscale run yam`, `dreamscale run so101`
and `dreamscale run franka` drive the YAM, SO-101, and Franka DROID presets."""

from __future__ import annotations

import time
from pathlib import Path

from dreamscale_core import lingbot_va_deploy as C
from dreamscale_core.create_fields import CreateRefused
from dreamscale_core.families import LINGBOT_VA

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
    option_flag,
)

NAME = C.LINGBOT_VA_BASE_MODEL
LABEL = C.LINGBOT_VA_PUBLIC_NAME
CLI = Base(
    dict(C.PRESET_LABELS),
    (
        ("Finding the export", ("building", "resolving", "checking")),
        ("Downloading", ("downloading",)),
        ("Converting to BF16", ("converting",)),
        ("Saving", ("validating", "sealing", "built")),
        ("Testing on a server", ("qualifying", "ready", "failed")),
    ),
    None,
)
RUNNERS = {C.YAM_PRESET: "yam", C.SO101_PRESET: "so101", C.DROID_PRESET: "franka"}


def _robot(spec: dict) -> str:
    preset = spec.get("preset")
    if preset in C.PRESET_LABELS and preset != C.CUSTOM_PRESET:
        return C.PRESET_LABELS[preset]
    if spec.get("action_dim") is None:
        return "Custom robot"
    unit = f" ({spec['joint_unit']})" if spec.get("joint_unit") else ""
    return f"Custom robot · {spec['action_dim']}D action{unit}"


def lingbot_va_robot_line(checkpoint: dict) -> str:
    spec = checkpoint.get("embodiment") or {}
    parts = [LABEL, _robot(spec)]
    horizon = spec.get("action_horizon")
    executed = spec.get("executed_actions")
    rate = spec.get("action_hz")
    if executed is not None and horizon is not None:
        parts.append(
            f"{executed} of {horizon} actions"
            + (f" at {cmd.hz_text(rate)} Hz" if rate is not None else "")
        )
    elif rate is not None:
        parts.append(f"{cmd.hz_text(rate)} Hz")
    return " · ".join(parts)


def lingbot_va_found_lines(found: dict) -> list[str]:
    checkpoint = found.get("checkpoint") or {}
    detected = found.get("detected") or {}
    step = checkpoint.get("step")
    where = checkpoint.get("path") or "the folder itself"
    gigabytes = (checkpoint.get("bf16_bytes") or 0) / 1e9
    facts = [f"step {step:,}"] if isinstance(step, int) else []
    facts += [f"{gigabytes:.1f} GB in bf16"] if gigabytes else []
    lines = [f"Export: {where}" + (f" ({', '.join(facts)})" if facts else "")]
    if detected:
        cams = ", ".join(
            camera["feature"]
            if camera["key"] == camera["feature"]
            else f"{camera['key']} → {camera['feature']}"
            for camera in detected.get("cameras") or []
        )
        lines.append(
            f"Robot: {_robot(detected)} (cameras {cams}; "
            f"{detected.get('action_horizon') or '?'}-action chunk, episode-stateful)"
        )
    lines.append("RTC: off")
    return lines + [f"Note: {warning}" for warning in found.get("warnings") or []]


def lingbot_va_embodiment(
    found: dict,
    *,
    preset=None,
    cameras=None,
    hz=None,
    joint_unit=None,
    executed=None,
) -> dict:
    detected = found.get("detected") or {}
    preset = preset or detected.get("preset") or C.CUSTOM_PRESET
    if preset not in C.PRESETS:
        raise cmd.invalid_deployment(
            f"{LABEL} runs {', '.join(C.PRESETS)}",
            f"use --preset {' or --preset '.join(C.PRESETS)}",
        )
    embodiment: dict = {"preset": preset}
    if preset in C.PRESET_SPECS:
        if cameras:
            raise cmd.invalid_deployment(
                f"--preset {preset} fixes its cameras",
                "omit --camera, or declare your robot with --preset custom",
            )
    else:
        if cameras:
            assert LINGBOT_VA.deploy is not None
            field = next(
                field
                for field in LINGBOT_VA.deploy.create_fields
                if field.key == "embodiment.cameras"
            )
            try:
                create_flags.validate_value(field, cameras)
            except CreateRefused as error:
                raise cmd.invalid_deployment(
                    str(error), "pass --camera key=feature for each checkpoint camera"
                ) from None
        else:
            cameras = [dict(camera) for camera in detected.get("cameras") or []]
        if not cameras:
            raise cmd.invalid_deployment(
                "a custom robot names its cameras",
                "pass --camera key=feature for each checkpoint camera",
            )
        embodiment["cameras"] = cameras
        if hz is None:
            hz = detected.get("action_hz")
        if hz is None:
            raise cmd.invalid_deployment(
                f"a custom {LABEL} deployment names its control rate",
                f"pass --hz ({C.MIN_HZ}-{C.MAX_HZ}), the rate its dataset was recorded at",
            )
    if hz is not None:
        embodiment["action_hz"] = hz
    if joint_unit is not None:
        embodiment.update(action_space="absolute_joint_position", joint_unit=joint_unit)
    if executed is not None:
        embodiment["executed_actions"] = executed
    return embodiment


def run_add_lingbot_va(
    *,
    repo: str,
    revision=None,
    name=None,
    hf_token=None,
    path=None,
    preset=None,
    cameras=None,
    hz=None,
    joint_unit=None,
    executed=None,
    rtc=None,
    rtc_prefix=None,
    region="auto",
    wait=True,
    keep_warm=None,
    slug=None,
    region_fallback=None,
    client_factory=None,
    print_fn=print,
    sleep=time.sleep,
):
    if client_factory is None:
        from dreamscale.control import ControlPlaneClient

        client_factory = ControlPlaneClient
    if rtc not in (None, "off") or rtc_prefix is not None:
        raise cmd.invalid_deployment(f"{LABEL} runs RTC off", "omit --rtc and --rtc-prefix")
    region = cmd.check_region(client_factory, NAME, LABEL, region, print_fn=print_fn)
    folder = cmd.local_source(repo, NAME)
    if folder and (revision is not None or hf_token is not None):
        raise cmd.invalid_deployment(
            "a local checkpoint has no Hub revision or token",
            "omit --revision and --hf-token",
        )
    token = cmd.hugging_face.token(hf_token) if folder is None else None
    if folder:
        found = cmd.inspect_local(client_factory, folder, print_fn, path=path, base=NAME)
    else:
        _, found = cmd.inspect_with_status(
            client_factory, repo, revision, token, print_fn, base=NAME, path=path
        )
    if found.get("source_format") != C.LINGBOT_VA_SOURCE_FORMAT:
        raise cmd.invalid_deployment(
            f"the server did not read a {LABEL} checkpoint",
            "update the SDK and retry",
        )
    for line in lingbot_va_found_lines(found):
        print_fn(line)
    embodiment = lingbot_va_embodiment(
        found, preset=preset, cameras=cameras, hz=hz, joint_unit=joint_unit, executed=executed
    )
    source = found.get("request") or {}
    local = {}
    if folder:
        local = {
            "upload_id": cmd.upload_checkpoint(
                client_factory, folder, found, print_fn, base_model=NAME
            ),
            "source_format": C.LINGBOT_VA_SOURCE_FORMAT,
            "shown": str(Path(repo).expanduser()),
        }
        repo, name = None, name or folder.label
    else:
        repo, revision = source["repo"], source["revision"]
    return cmd.run_add(
        repo=repo,
        model=NAME,
        revision=revision,
        name=name,
        hf_token=token,
        embodiment=embodiment,
        region=region,
        wait=wait,
        client_factory=client_factory,
        print_fn=print_fn,
        sleep=sleep,
        keep_warm=keep_warm,
        slug=slug,
        source_path=source.get("source_path") or (found.get("source") or {}).get("path", ""),
        rtc_method="off",
        rtc_max_delay=None,
        region_fallback=region_fallback,
        **local,
    )


def _create_options(
    *, given, preset, camera, hz, executed, steps, joint_unit, rtc, rtc_prefix, region, keep_warm
) -> dict:
    from dreamscale.checkpoints_cmd import parse_feature_cameras

    unsupported = [
        key
        for key, value in given.items()
        if value is not None and key not in ("path", "executed", "rtc")
    ]
    if steps is not None:
        unsupported.append("steps")
    if unsupported or rtc not in (None, "off") or rtc_prefix is not None:
        flag = option_flag(unsupported[0]) if unsupported else "--rtc"
        raise cli.typer.BadParameter(
            f"{flag} doesn't apply to {LABEL}: pass --preset, --hz, --joint-unit, "
            "--camera (a custom robot), --executed and --path; RTC is off."
        )
    if preset is not None and preset not in C.PRESETS:
        raise cli.typer.BadParameter(f"--preset is {', '.join(C.PRESETS)} for {LABEL}")
    try:
        cameras = parse_feature_cameras(camera)
    except ValueError as error:
        raise cli.typer.BadParameter(str(error)) from None
    create_flags.embodiment(BASE, {}, hz=hz, executed=executed)
    return {
        "preset": preset,
        "cameras": cameras,
        "hz": hz,
        "joint_unit": joint_unit,
        "executed": executed,
    }


def runner(embodiment, checkpoint_id, row, model):
    spec = row.get("embodiment") or {}
    robot = RUNNERS.get(spec.get("preset"))
    if robot == embodiment.name:
        return NAME
    if robot is not None:
        raise cmd.invalid_deployment(
            f"{checkpoint_id} is a {LABEL} deployment for {C.PRESET_LABELS[spec['preset']]}, "
            f"not {embodiment.label}",
            f"run it with `dreamscale run {robot} --deployment {checkpoint_id}`",
            cause=f"`dreamscale run {embodiment.name}` drives {embodiment.label} only",
        )
    raise cmd.invalid_deployment(
        f"{checkpoint_id} is a {LABEL} deployment for {_robot(spec)}, which `dreamscale run` "
        "doesn't drive",
        f'drive it from Python: dreamscale.connect("{NAME}", deployment="{checkpoint_id}"), '
        "then policy.next_action(dreamscale.robot.observation(cameras={...}), ...) "
        "with its cameras as `deployments show` lists them",
        cause=(
            f"`dreamscale run` drives {LABEL} deployments of the Bimanual YAM, SO-101, and "
            "Franka DROID presets"
        ),
    )


run_command = deployment_command(C.runner_for, python_model=NAME)

EXPORTED = ExportedBase(
    LABEL,
    "dreamscale.policy.lingbot_va_deployment:LingBotVaSessionDeployment",
    "dreamscale.policy.lingbot_va_deployment:runtime_contract",
)
BASE = DeployBase(
    family="lingbot_va",
    name=NAME,
    label=LABEL,
    cli=CLI,
    adapter=Adapter(
        presentation=Presentation(
            robot_line=lingbot_va_robot_line,
            found_lines=lingbot_va_found_lines,
        ),
        runtime=Session(exported=EXPORTED, runner=runner, run_command=run_command),
        checkpoint=CheckpointImport(f"{__name__}:run_add_lingbot_va", _create_options),
        recorded_runners=True,
    ),
)
