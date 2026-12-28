"""Read-only YAM readiness report: never constructs arms or creates sessions."""

from __future__ import annotations

import asyncio
import subprocess
import sys
from pathlib import Path

from dreamscale_core.rho import RHO_YAM_BOX_MODEL_ID

from dreamscale.constants import MODEL_BIMANUAL_YAM
from dreamscale.control import ControlPlaneClient
from dreamscale.doctor import (
    CheckResult,
    DoctorReporter,
    doctor_step,
    format_overall,
    record_check,
    record_checks,
)
from dreamscale.model_names import public_model

from .camera_sources import CameraReaders
from .rig_doctor import camera_checks, check_camera_imports
from .yam_can import discover_can_interfaces, locate_arms
from .yam_cli_setup import can_label
from .yam_config import DEFAULT_CONFIG_PATH, load_config
from .yam_native import check_native_pin, native_driver_detail


async def inspect_yam(
    *,
    model=MODEL_BIMANUAL_YAM,
    config_path=DEFAULT_CONFIG_PATH,
    readers_factory=CameraReaders,
    discover_can=discover_can_interfaces,
    native_check=check_native_pin,
    camera_import_check=check_camera_imports,
    control_factory=ControlPlaneClient,
    auth_config=None,
    camera_ready_timeout_s=5.0,
):
    from dreamscale.attended.model_check import local_checks
    from dreamscale.embodiments import YAM
    from dreamscale.model_names import resolve_llm_model

    model = resolve_llm_model(model)
    results: list[CheckResult] = []
    record_checks(results, local_checks(YAM, model))
    with doctor_step("Checking native YAM driver…"):
        try:
            native_check()
            detail = native_driver_detail() if native_check is check_native_pin else "checked"
            # Import in an isolated bounded interpreter catches binary/OS dependencies;
            # importing get_yam_robot does not construct it.
            if native_check is check_native_pin:
                result = await asyncio.to_thread(
                    subprocess.run,
                    [sys.executable, "-c", "from i2rt.robots.get_robot import get_yam_robot"],
                    capture_output=True,
                    text=True,
                    timeout=15,
                    check=False,
                )
                if result.returncode:
                    raise RuntimeError("Native import failed: " + result.stderr[-800:])
            native_result = CheckResult("native driver", "pass", f"qualified {detail}")
        except Exception as exc:
            native_result = CheckResult("native driver", "fail", str(exc))
    record_check(results, native_result)
    try:
        config = load_config(config_path).validate(complete=True)
        record_check(results, CheckResult("rig config", "pass", str(config_path)))
    except Exception as exc:
        record_check(
            results,
            CheckResult("rig config", "fail", f"{exc} Run dreamscale robots yam setup --cli"),
        )
        config = None
    if model == RHO_YAM_BOX_MODEL_ID and config is not None:
        with doctor_step("Checking end-effector calibration…"):
            try:
                from .yam_runner import load_end_effector_adapter

                calibration = load_end_effector_adapter(
                    model, Path(config_path).with_name("yam-ee.json"), config,
                    kinematics_factory=lambda _arm: None,
                )
                ee_result = CheckResult(
                    "end-effector calibration", "pass", calibration.calibration_id,
                )
            except Exception as exc:
                ee_result = CheckResult("end-effector calibration", "fail", str(exc))
        record_check(results, ee_result)
    with doctor_step("Scanning CAN interfaces…"):
        inventory = discover_can()
    record_check(
        results,
        CheckResult(
            "CAN inventory",
            "pass" if inventory.interfaces else "fail",
            inventory.hint or "Passive network configuration only.",
        ),
    )
    if config is not None:
        buses = {i.name: i for i in inventory.interfaces}
        located, problems = locate_arms(config, inventory)
        for side, arm in located.arms.items():
            if side in problems:
                record_check(results, CheckResult(f"{side} CAN", "fail", problems[side]))
                continue
            bus = buses.get(arm.can_interface)
            ready = (
                bus is not None
                and bus.up
                and bus.bitrate == 1000000
                and bus.state == "ERROR-ACTIVE"
            )
            if bus:
                detail = can_label(bus) + " · expected up / ERROR-ACTIVE / 1000000 bit/s"
                if not ready and not bus.up:
                    detail += (
                        f" · run: sudo ip link set {bus.name} up type can bitrate 1000000"
                    )
            else:
                detail = f"{arm.can_interface} unavailable; reconnect/configure adapter"
            record_check(
                results,
                CheckResult(
                    f"{side} CAN",
                    "pass" if ready else "fail",
                    detail,
                ),
            )
            if bus and arm.adapter_id is None:
                record_check(results, CheckResult(
                    f"{side} adapter", "fail",
                    f"Not pinned: {arm.can_interface} can name the other arm after a reboot. "
                    "Run dreamscale robots yam setup and save.",
                ))
        try:
            roles = YAM.roles_for(model, config.roles)
        except ValueError as exc:
            record_check(results, CheckResult("model cameras", "fail", str(exc)))
        else:
            cameras = await asyncio.to_thread(
                camera_checks, config, roles, model=model, readers_factory=readers_factory,
                import_check=camera_import_check, ready_timeout_s=camera_ready_timeout_s,
            )
            record_checks(results, cameras)
    from dreamscale.attended.model_check import cloud_checks

    with doctor_step(f"Checking cloud access ({public_model(model)})…"):
        cloud = await cloud_checks(
            YAM, model, auth_config=auth_config, control_factory=control_factory,
        )
    record_checks(results, cloud)
    record_check(
        results,
        CheckResult(
            "physical validation",
            "skip",
            "Arm sides, motor control, gripper calibration and task quality are unvalidated. "
            "Confirm cabling/views in attended setup before connecting.",
        ),
    )
    return results


def run_yam_doctor(*, config_path=DEFAULT_CONFIG_PATH, model=MODEL_BIMANUAL_YAM, print_fn=None):
    with DoctorReporter(print_fn=print_fn) as reporter:
        results = reporter.run_async(inspect_yam(config_path=config_path, model=model))
        reporter.flush(results)
        reporter.print_line("")
        reporter.print_line(format_overall(results, label="YAM", color=reporter.color))
    if any(r.status == "fail" for r in results):
        raise RuntimeError(
            "YAM checks need attention. Correct the reported items and rerun dreamscale doctor yam."
        )
