"""MolmoAct2 deployments in the SDK: a Hugging Face export or local folder, SO-101 / Bimanual
YAM / Franka DROID presets or custom robot, trained RTC through the late-bound prefix contract;
`dreamscale run so101`, `dreamscale run yam`, and `dreamscale run franka` drive the presets."""

from __future__ import annotations

import time
from pathlib import Path
from typing import Any

from dreamscale_core import molmoact2_ft_deploy as C

from dreamscale.control import ControlPlaneClient
from dreamscale.deploy_bases import (
    Base,
    Create,
    DeployBase,
    Detect,
    ExportedBase,
    Rtc,
    Session,
    Show,
    Upload,
    cli,
    cmd,
    create_flags,
)

NAME = C.MOLMOACT2_FT_BASE_MODEL
CLI = Base(
    dict(C.PRESET_LABELS),
    (
        ("Finding the export", ("building", "resolving", "checking")),
        ("Downloading", ("downloading",)),
        ("Saving", ("validating", "sealing", "built")),
        ("Testing on a server", ("qualifying", "ready", "failed")),
    ),
    None,
)


def _actions(spec: dict) -> str:
    executed = f"{spec.get('executed_actions')} of {spec['action_horizon']} actions"
    rate = spec.get("action_hz")
    return (
        f"{executed} at {cmd._hz(rate)} Hz"
        if rate is not None
        else f"{executed}, rate not recorded"
    )


def molmoact2_ft_robot_line(checkpoint: dict) -> str:
    """One line for a MolmoAct2 deployment: robot, widths, geometry, rate and RTC."""
    spec = checkpoint.get("embodiment") or {}
    parts = [C.MOLMOACT2_FT_PUBLIC_NAME]
    if spec.get("preset"):
        parts.append(CLI.presets.get(spec["preset"], "Custom"))
    if spec.get("state_dim") is not None:
        parts.append(cmd._widths(spec))
    if spec.get("action_horizon") is not None:
        parts.append(_actions(spec))
    if checkpoint.get("status") != "building" and (rtc := cmd.prefix_rtc(checkpoint)):
        parts.append(f"RTC {rtc}")
    return " · ".join(parts)


def molmoact2_ft_found_lines(found: dict) -> list[str]:
    """What Detect read from a MolmoAct2 export: path, tags, robot, and RTC."""
    chosen = found.get("checkpoint") or {}
    step = chosen.get("step")
    tags = [t.get("name") for t in found.get("tags") or [] if t.get("name")]
    detected = found.get("detected") or {}
    rtc = found.get("rtc") or {}
    trained = rtc.get("trained_max_delay") or 0
    lines = [
        f"Export: {chosen.get('path') or '.'}"
        + (f" · step {step:,}" if isinstance(step, int) else "")
        + (f" · tags: {', '.join(tags)}" if tags else ""),
        "Robot: " + molmoact2_ft_robot_line({"embodiment": detected}),
        "RTC: "
        + (
            f"trained with prefixes up to {trained} actions (default: trained, "
            f"prefix up to {min(C.DEFAULT_RTC_PREFIX, trained)})"
            if trained
            else "not recorded in the export (off)"
        ),
    ]
    lines += [f"Note: {warning}" for warning in found.get("warnings") or []]
    return lines


def run_add_molmoact2_ft(
    *,
    repo: str,
    revision=None,
    name=None,
    hf_token=None,
    path=None,
    preset=None,
    cameras=None,
    horizon=None,
    executed=None,
    hz=None,
    joint_unit=None,
    joint_frame=None,
    norm_tag=None,
    rtc=None,
    rtc_prefix=None,
    region="auto",
    wait=True,
    keep_warm=None,
    slug=None,
    region_fallback=None,
    client_factory=ControlPlaneClient,
    print_fn=print,
    sleep=time.sleep,
):
    """Inspect a MolmoAct2 HF export (Hub repo or local folder), pin the resolved commit, and
    deploy it."""
    region = cmd._check_region(
        client_factory, NAME, C.MOLMOACT2_FT_PUBLIC_NAME, region, print_fn=print_fn
    )
    if rtc not in (None, "off", "trained"):
        raise cmd._invalid(
            "MolmoAct2 runs RTC off or trained", "use --rtc off or --rtc trained"
        )
    if rtc_prefix is not None and rtc == "off":
        raise cmd._invalid(
            "--rtc-prefix goes with trained RTC", "omit --rtc-prefix, or --rtc off"
        )
    folder = cmd._local_source(repo, NAME)
    if folder and (revision is not None or hf_token is not None):
        raise cmd._invalid(
            "a local checkpoint has no Hub revision or token",
            "omit --revision and --hf-token",
        )
    token = cmd.hugging_face.token(hf_token) if folder is None else None
    if folder:
        found = cmd._inspect_local(client_factory, folder, print_fn, path=path, base=NAME)
    else:
        _, found = cmd._inspect_with_status(
            client_factory, repo, revision, token, print_fn, base=NAME, path=path
        )
    if found.get("source_format") != C.MOLMOACT2_FT_SOURCE_FORMAT:
        raise cmd._invalid(
            "the server did not read a MolmoAct2 export", "update the SDK and retry"
        )
    for line in molmoact2_ft_found_lines(found):
        print_fn(line)
    trained = (found.get("rtc") or {}).get("trained_max_delay") or 0
    method = rtc or ("trained" if rtc_prefix is not None else None)
    if method == "trained" and not trained:
        raise cmd._invalid(
            "this export records no prefix training, so it can't run trained RTC",
            "omit --rtc (it runs RTC off)",
        )
    detected = found.get("detected") or {}
    robot = preset or ("custom" if cameras is not None else detected.get("preset"))
    if robot == "custom" and hz is None and detected.get("action_hz") is None:
        raise cmd._invalid(
            "a custom MolmoAct2 robot names its control rate",
            "pass --hz, the rate its dataset was recorded at",
            cause="the export doesn't record it",
        )
    embodiment: dict[str, Any] = {}
    chosen_preset = preset or (detected.get("preset") if cameras is None else "custom")
    if chosen_preset is not None:
        embodiment["preset"] = chosen_preset
    if cameras is not None:
        embodiment.update(preset=preset or "custom", cameras=cameras)
    for key, value in (
        ("action_horizon", horizon),
        ("executed_actions", executed),
        ("action_hz", None if hz is None else float(hz)),
        ("norm_tag", norm_tag or detected.get("norm_tag")),
    ):
        if value is not None:
            embodiment[key] = value
    effective_frame = joint_frame or (
        detected.get("joint_frame") if chosen_preset == C.SO101_PRESET else None
    )
    if effective_frame is not None and chosen_preset in (None, C.SO101_PRESET):
        embodiment["joint_frame"] = effective_frame
    if joint_unit is not None:
        embodiment.update(action_space="absolute_joint_position", joint_unit=joint_unit)
    source = found.get("request") or {}
    local: dict[str, Any] = {}
    if folder:
        local = {
            "upload_id": cmd._upload_checkpoint(
                client_factory, folder, found, print_fn, base_model=NAME
            ),
            "source_format": C.MOLMOACT2_FT_SOURCE_FORMAT,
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
        rtc_method=method,
        rtc_max_delay=rtc_prefix,
        region_fallback=region_fallback,
        **local,
    )


def _create_molmoact2_ft(
    *,
    repo,
    given,
    preset,
    camera,
    hz,
    path,
    executed,
    steps,
    joint_unit,
    rtc,
    rtc_prefix,
    revision,
    name,
    hf_token,
    region,
    wait,
    keep_warm,
    slug,
    region_fallback=None,
) -> None:
    from dreamscale.checkpoints_cmd import KEEP_WARM_VALUES, parse_region

    if given.get("rtc_max_delay") is not None:
        raise cli.typer.BadParameter(
            "--rtc-max-delay doesn't apply to MolmoAct2 deployments, whose RTC flags are --rtc "
            "and --rtc-prefix.",
            param_hint="'--rtc-max-delay'",
        )
    if keep_warm is not None and keep_warm not in KEEP_WARM_VALUES:
        raise cli.typer.BadParameter(
            f"use one of {', '.join(KEEP_WARM_VALUES)}", param_hint="'--keep-warm'"
        )
    robot = create_flags.embodiment(
        BASE,
        given,
        preset=preset,
        camera=camera,
        hz=hz,
        executed=executed,
        steps=steps,
        joint_unit=joint_unit,
    )
    try:
        region = parse_region(region)
        if robot.get("preset") not in (None, *CLI.presets):
            raise ValueError(
                f"--preset is one of {', '.join(CLI.presets)} for MolmoAct2"
            )
        if rtc is not None and rtc.strip().lower() not in ("off", "trained"):
            raise ValueError(f"--rtc is off or trained for MolmoAct2, got {rtc!r}")
    except ValueError as error:
        raise cli.typer.BadParameter(str(error)) from None
    result: dict = {}
    cli._run(
        lambda **kwargs: result.update(run_add_molmoact2_ft(**kwargs)),
        repo=repo,
        revision=revision,
        name=name,
        hf_token=hf_token,
        path=path,
        preset=robot.get("preset"),
        cameras=robot.get("cameras"),
        horizon=robot.get("action_horizon"),
        executed=robot.get("executed_actions"),
        hz=robot.get("action_hz"),
        joint_unit=robot.get("joint_unit"),
        joint_frame=robot.get("joint_frame"),
        norm_tag=robot.get("norm_tag"),
        rtc=None if rtc is None else rtc.strip().lower(),
        rtc_prefix=rtc_prefix,
        region=region,
        wait=wait,
        keep_warm=keep_warm,
        slug=slug,
        region_fallback=region_fallback,
    )
    if result.get("status") == "failed":
        raise cli.typer.Exit(code=1)


def runner(embodiment: Any, checkpoint_id: str, row: dict, model: Any = None) -> str:
    """`dreamscale run <robot>` drives SO-101, Bimanual YAM, and Franka DROID presets."""
    spec = row.get("embodiment") or {}
    expected = C.runner_for(spec)
    if expected is not None and embodiment.name == expected.robot:
        return NAME
    preset = spec.get("preset")
    built_for = C.PRESET_LABELS.get(str(preset), "a custom robot")
    if expected is not None:
        fix = f"run it with `{expected.command(checkpoint_id)}`"
    else:
        fix = (
            f'drive it from Python: dreamscale.connect("{NAME}", '
            f'deployment="{checkpoint_id}"), then policy.next_action(...)'
        )
    raise cmd._invalid(
        f"{checkpoint_id} is a MolmoAct2 deployment for {built_for}, not {embodiment.label}",
        fix,
        cause=f"`dreamscale run {embodiment.name}` drives {embodiment.label} only",
    )


def run_command(deployment: dict) -> str | None:
    expected = C.runner_for(deployment.get("embodiment") or {})
    return None if expected is None else expected.command(deployment["id"])


def set_rtc(row, checkpoint_id, method, max_delay, client_factory, print_fn) -> dict:
    return cmd._set_prefix_rtc(
        row,
        checkpoint_id,
        method,
        max_delay,
        client_factory,
        print_fn,
        label=C.MOLMOACT2_FT_PUBLIC_NAME,
    )


EXPORTED = ExportedBase(
    C.MOLMOACT2_FT_PUBLIC_NAME,
    "dreamscale.policy.molmoact2_ft_deployment:Molmoact2FtSessionDeployment",
    "dreamscale.policy.molmoact2_ft_deployment:runtime_contract",
)
BASE = DeployBase(
    family="molmoact2_ft",
    name=NAME,
    label=C.MOLMOACT2_FT_PUBLIC_NAME,
    cli=CLI,
    create=Create(command=_create_molmoact2_ft),
    show=Show(robot_line=molmoact2_ft_robot_line, lists_rtc=True),
    detect=Detect(as_itself=True, found_lines=molmoact2_ft_found_lines),
    rtc=Rtc(set=set_rtc),
    session=Session(exported=EXPORTED, runner=runner, run_command=run_command),
    upload=Upload(local_archive=True),
)
