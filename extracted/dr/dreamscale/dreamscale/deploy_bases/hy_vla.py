"""Hy-VLA deployments in the SDK: an upstream ``save_pretrained`` export, the bimanual xArm 7
preset or a custom robot, end-effector pose rows, RTC off or trained; `dreamscale run xarm7`
drives the preset."""

from __future__ import annotations

import time
from typing import Any

from dreamscale_core.families import HY_VLA
from dreamscale_core.hy_vla_deploy import MAX_HZ, MIN_HZ, normalize_rate, runner_for

from dreamscale.control import ControlPlaneClient
from dreamscale.deploy_bases import (
    Adapter,
    Base,
    CheckpointImport,
    DeployBase,
    ExportedBase,
    Fact,
    Presentation,
    Session,
    cli,
    cmd,
    create_flags,
)
from dreamscale.deploy_bases.presentation import prefix_part, preset_parts

NAME = "hy-vla"
# Its intake: read the export (as data), download it, seal it, then run it against upstream
# on a server. Its preset is detected from the export.
CLI = Base({"bimanual_xarm7": "Bimanual xArm 7", "custom": "Custom"}, (
    ("Finding the export", ("building", "resolving", "checking")),
    ("Downloading", ("downloading",)),
    ("Saving", ("validating", "sealing", "built")),
    ("Testing on a server", ("qualifying", "ready", "failed")),
), None)
# The rates a create may declare (`--hz`, sent as its robot's ``action_hz``), as
# ``PresetUnits.declared_rates`` reads: None, any of MIN_HZ-MAX_HZ (the export's recorded rate,
# where Detect read one: ``run_add_hy_vla`` refuses another before anything is uploaded).
DECLARED_RATES: tuple[float, ...] | None = None


def takes_rate(hz: Any) -> bool:
    """Whether a create may declare ``hz`` (``DECLARED_RATES``)."""
    return DECLARED_RATES is None or (
        isinstance(hz, int | float) and not isinstance(hz, bool) and float(hz) in DECLARED_RATES)


def hy_vla_robot_line(checkpoint: dict) -> str:
    """One line for a Hy-VLA deployment: robot, geometry, rate and RTC. Before its build reads
    the export, a row holds only what its create sent."""
    spec = checkpoint.get("embodiment") or {}
    parts = preset_parts("Hy-VLA", CLI.presets, spec, state_label="pose state")
    if spec.get("action_horizon") is not None:
        rate = spec.get("action_hz")
        rate_text = f"at {cmd.hz_text(rate)} Hz" if rate is not None else "(rate not recorded)"
        parts.append(f"{spec.get('executed_actions')} of {spec['action_horizon']} actions "
                     f"{rate_text}")
    parts.extend(prefix_part(checkpoint, show_training=True))
    return " · ".join(parts)


def _hy_vla_facts(checkpoint: dict) -> list[Fact]:
    spec = checkpoint.get("embodiment") or {}
    cameras = ", ".join(f"{c.get('key')} → {c.get('feature')}" for c in spec.get("cameras") or [])
    return [
        *([Fact("arms", "arms", ", ".join(spec["arms"]))] if spec.get("arms") else []),
        *([Fact("cameras", "cameras", cameras)] if cameras else []),
        Fact("actions", "actions", "end-effector poses (relative, then absolute, per arm)"),
    ]


def hy_vla_found_lines(found: dict) -> list[str]:
    """What Detect read from a Hy-VLA export: its robot and its RTC."""
    detected = found.get("detected") or {}
    trained = (found.get("rtc") or {}).get("trained_max_delay")
    if trained is None:
        trained = detected.get("trained_rtc_max_delay") or 0
    lines = [
        "Robot: " + hy_vla_robot_line({"embodiment": detected}),
        "RTC: " + (f"trained with prefixes up to {trained} actions (default: trained, "
                   f"prefix up to {trained})" if trained
                   else "not recorded in the export (off)"),
    ]
    lines += [f"Note: {warning}" for warning in found.get("warnings") or []]
    return lines


def run_add_hy_vla(*, repo: str, revision=None, name=None, hf_token=None, path=None,
                   rtc=None, rtc_prefix=None, region="auto", wait=True, keep_warm=None,
                   slug=None, region_fallback=None, client_factory=ControlPlaneClient,
                   print_fn=print, sleep=time.sleep, hz=None):
    """Read a Hy-VLA export (a Hub repo or a local folder), pin the resolved commit, and
    deploy it. The export owns its robot (the bimanual xArm 7 preset is detected), cameras,
    arms, widths and statistics; the create names its RTC (default: trained where the export
    trained it, with every prefix row it trained, else off) and, with ``hz``, the rate its
    training data ran at (sent as ``action_hz``: needed where the export records none). A rate
    outside MIN_HZ-MAX_HZ, or other than the one the export records, is refused here, before
    anything is uploaded."""
    if hz is not None:
        try:
            hz = normalize_rate(hz)
        except ValueError:
            raise cmd.invalid_deployment(
                f"--hz is the rate the checkpoint's training data ran at, {MIN_HZ}-{MAX_HZ} Hz",
                "pass --hz 20, say") from None
        if not takes_rate(hz):
            raise cmd.invalid_deployment(f"Hy-VLA doesn't take --hz {hz:g}", "omit the rate (--hz)")
    region = cmd.check_region(client_factory, NAME, "Hy-VLA", region, print_fn=print_fn)
    if rtc is not None and rtc not in HY_VLA.deploy.rtc.methods:
        raise cmd.invalid_deployment(
            "Hy-VLA runs RTC off or trained", "use --rtc off or --rtc trained"
        )
    if rtc_prefix is not None and rtc == "off":
        raise cmd.invalid_deployment(
            "--rtc-prefix goes with trained RTC", "omit --rtc-prefix, or --rtc off"
        )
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
    if found.get("source_format") != "hy_vla":
        raise cmd.invalid_deployment(
            "the server did not read a Hy-VLA export", "update the SDK and retry"
        )
    recorded = (found.get("detected") or {}).get("action_hz")
    if recorded is None and hz is None:
        raise cmd.invalid_deployment(
            "this export records no control rate, and Hy-VLA never assumes one",
            "pass --hz with the rate its training data ran at",
        )
    if recorded is not None and hz is not None and hz != recorded:
        raise cmd.invalid_deployment(
            f"this export records {cmd.hz_text(recorded)} Hz, and --hz {cmd.hz_text(hz)} "
            "contradicts it",
            f"omit --hz (the export's {cmd.hz_text(recorded)} Hz applies), or pass "
            f"--hz {cmd.hz_text(recorded)}",
        )
    for line in hy_vla_found_lines(found):
        if hz is not None and line.startswith("Robot: "):
            # Detect reads the export; the rate is the create's declaration.
            spec = {**(found.get("detected") or {}), "action_hz": hz}
            line = f"Robot: {hy_vla_robot_line({'embodiment': spec})} (rate declared)"
        print_fn(line)
    trained = (found.get("rtc") or {}).get("trained_max_delay")
    if trained is None:
        trained = (found.get("detected") or {}).get("trained_rtc_max_delay") or 0
    method = rtc or ("trained" if rtc_prefix is not None else None)
    if method == "trained" and not trained:
        raise cmd.invalid_deployment(
            "this export records no prefix training, so it can't run trained RTC",
            "omit --rtc (it runs RTC off)",
        )
    if rtc_prefix is not None and not 1 <= rtc_prefix <= trained:
        raise cmd.invalid_deployment(
            f"the RTC prefix is 1-{trained} actions (what the export was trained on)",
            f"pass --rtc-prefix 1-{trained}",
        )
    source = found.get("request") or {}
    local = {}
    if folder:
        local = {
            "upload_id": cmd.upload_checkpoint(
                client_factory, folder, found, print_fn, base_model=NAME
            ),
            "source_format": "hy_vla", "shown": str(folder.root),
        }
        repo, name = None, name or folder.label
    else:
        repo, revision = source["repo"], source["revision"]
    return cmd.run_add(
        repo=repo, model=NAME, revision=revision, name=name, hf_token=token,
        # The export owns the robot; the server detects its preset. A declared rate goes as
        # the server takes it (a whole one an integer, as the deployment records it).
        embodiment={} if hz is None else {"action_hz": hz},
        region=region, wait=wait,
        client_factory=client_factory, print_fn=print_fn, sleep=sleep,
        keep_warm=keep_warm, slug=slug, source_path=source.get("source_path", ""),
        rtc_method=method, rtc_max_delay=rtc_prefix, region_fallback=region_fallback, **local,
    )


def _hy_vla_runner_model(embodiment: Any, checkpoint_id: str, row: dict) -> str:
    """A Hy-VLA deployment `dreamscale run <robot>` drives: robots whose kinematics turn its
    pose rows into joint targets, the bimanual xArm 7 preset on `dreamscale run xarm7`
    (hardware.hy_vla_xarm7); every other robot runs it from Python."""
    spec = row.get("embodiment") or {}
    declared = runner_for(spec)
    if declared is not None and embodiment.name == declared.robot:
        return NAME
    built_for = (CLI.presets.get(spec.get("preset") or "", "a custom robot")
                 if spec.get("preset") != "custom" else "a custom robot")
    fix = (
        f"run it with `dreamscale run xarm7 --deployment {checkpoint_id}`"
        if spec.get("preset") == "bimanual_xarm7"
        else f'drive it from Python: dreamscale.connect("{NAME}", '
        f'deployment="{checkpoint_id}"), then policy.next_action(...) with a 20-value pose '
        "state; turn its pose rows into joint targets on your robot"
    )
    raise cmd.invalid_deployment(
        f"{checkpoint_id} is a Hy-VLA deployment for {built_for}, which `dreamscale run "
        f"{embodiment.name}` doesn't drive",
        fix,
        cause=f"`dreamscale run {embodiment.name}` drives {embodiment.label} only",
    )



def _create_options(*, given, preset, camera, hz, executed, steps, joint_unit, rtc,
                    rtc_prefix, region, keep_warm) -> dict:
    from dreamscale.checkpoints_cmd import parse_region

    unsupported = [key for key, value in given.items()
                   if value is not None and key not in ("path", "rtc")]
    unsupported += [key for key, value in (
        ("preset", preset), ("camera", camera or None), ("steps", steps),
        ("joint_unit", joint_unit),
    ) if value is not None]
    if unsupported:
        flag = "--" + unsupported[0].replace("_", "-")
        raise cli.typer.BadParameter(
            f"{flag} doesn't apply to Hy-VLA: the export records its robot, "
            "cameras and statistics. Pass only --rtc, --rtc-prefix and --hz (the rate its "
            "training data ran at, where the export records none)."
        )
    create_flags.validate_keep_warm(keep_warm)
    try:
        region = parse_region(region)
        if rtc is not None and rtc.strip().lower() not in HY_VLA.deploy.rtc.methods:
            raise ValueError(f"--rtc is off or trained for Hy-VLA, got {rtc!r}")
    except ValueError as error:
        raise cli.typer.BadParameter(str(error)) from None
    return {
        "rtc": None if rtc is None else rtc.strip().lower(),
        "rtc_prefix": rtc_prefix,
        "region": region,
        "hz": hz,
    }


def runner(embodiment, checkpoint_id, row, model):
    return _hy_vla_runner_model(embodiment, checkpoint_id, row)


EXPORTED = ExportedBase(
    "Hy-VLA",
    "dreamscale.policy.hy_vla_deployment:HyVlaSessionDeployment",
    # Pose rows from a 20-value pose state: a joint state is never the export's.
    state="refuse",
)
BASE = DeployBase(
    family="hy_vla",
    name=NAME,
    label="Hy-VLA",
    cli=CLI,
    adapter=Adapter(
        presentation=Presentation(
            robot_line=hy_vla_robot_line,
            facts=_hy_vla_facts,
            found_lines=hy_vla_found_lines,
        ),
        runtime=Session(
            exported=EXPORTED, runner=runner,
            # The bimanual xArm 7 preset's end-effector pose chunks, turned into joint targets.
            robot_adapters={"xarm7": "dreamscale.hardware.hy_vla_xarm7"},
        ),
        checkpoint=CheckpointImport(f"{__name__}:run_add_hy_vla", _create_options),
        recorded_runners=True,
    ),
)
