"""dreamscale doctor — setup checks (spec §8): Python, API key, calibration format
(lerobot v2.1↔v3.0), camera presence + static camera coach, dependency pins."""

from __future__ import annotations

import asyncio
import importlib.util
import json
import os
import subprocess
import sys
import threading
import time
from collections.abc import Callable, Sequence
from contextlib import contextmanager, suppress
from contextvars import ContextVar, Token
from dataclasses import dataclass
from importlib import metadata, resources
from pathlib import Path
from typing import Any

import numpy as np
import typer
from rich.console import Console
from rich.status import Status
from rich.text import Text

from dreamscale import errors
from dreamscale.config import (
    DEFAULT_HOME,
    HOME_ENV,
    LEGACY_HOME,
    LEGACY_HOME_ENV,
    dreamscale_home,
    legacy_home_in_use,
    load_config,
)
from dreamscale.hardware.cameras import OpenCVCameraProber
from dreamscale.hardware.ports import probe_serial_port
from dreamscale.model_names import public_model

LEROBOT_PIN = "0.6.1"
GOLDEN_PATH_URL = "https://docs.dreamscalelabs.com/robots/so101"


@dataclass
class CheckResult:
    name: str
    status: str  # "pass" | "warn" | "fail" | "skip"
    detail: str = ""
    error: errors.DreamscaleError | None = None


def calibration_format(path: Path) -> str:
    """Classify a calibration file: missing | v2_legacy | v3 | invalid."""
    if not path.exists():
        return "missing"
    try:
        data = json.loads(path.read_text())
    except (json.JSONDecodeError, OSError):
        return "invalid"
    if not isinstance(data, dict) or not data:
        return "invalid"
    if "motor_names" in data or "calib_mode" in data:
        return "v2_legacy"
    required = {"id", "drive_mode", "homing_offset", "range_min", "range_max"}
    if all(isinstance(value, dict) and required <= set(value) for value in data.values()):
        return "v3"
    if all(isinstance(value, list) for value in data.values()):
        return "v2_legacy"
    return "invalid"


def compose_coach_preview(frame: np.ndarray) -> Path:
    """Side-by-side: reference framing (left) vs the user's capture (right)."""
    from PIL import Image

    with resources.as_file(
        resources.files("dreamscale.assets") / "camera_reference.jpg"
    ) as ref_path:
        reference = Image.open(ref_path).convert("RGB")
    captured = Image.fromarray(frame[..., ::-1])  # OpenCV BGR → RGB
    height = 480

    def fit(image: Image.Image) -> Image.Image:
        return image.resize((max(1, int(image.width * height / image.height)), height))

    reference, captured = fit(reference), fit(captured)
    canvas = Image.new("RGB", (reference.width + captured.width, height), "white")
    canvas.paste(reference, (0, 0))
    canvas.paste(captured, (reference.width, 0))
    out = dreamscale_home() / "doctor_preview.jpg"
    out.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out, quality=85)
    return out


def _open_viewer(path: Path) -> None:
    try:
        if sys.platform == "darwin":
            subprocess.Popen(["open", str(path)])
        elif sys.platform.startswith("linux"):
            subprocess.Popen(["xdg-open", str(path)])
    except OSError:
        pass  # headless box — the path is printed either way


def _check_python() -> CheckResult:
    version = f"{sys.version_info.major}.{sys.version_info.minor}"
    if (3, 11) <= sys.version_info[:2] < (3, 15):
        return CheckResult("python", "pass", version)
    return CheckResult(
        "python",
        "fail",
        f"{version} — dreamscale requires Python >=3.11,<3.15",
        error=errors.catalog(
            "python_version_unsupported",
            python_version=version,
        ),
    )


def _check_lerobot_pin() -> CheckResult:
    try:
        version = metadata.version("lerobot")
    except metadata.PackageNotFoundError:
        return CheckResult("lerobot pin", "fail", "lerobot not installed",
                           error=errors.catalog("so101_not_installed"))
    if version == LEROBOT_PIN:
        return CheckResult("lerobot pin", "pass", version)
    return CheckResult(
        "lerobot pin", "fail", f"{version} != {LEROBOT_PIN}",
        error=errors.catalog("dependency_pin_mismatch",
                             detail=f"lerobot {version} installed; dreamscale is tested "
                                    f"against {LEROBOT_PIN}"))


def _check_api_key(config) -> CheckResult:
    if config.api_key:
        source = getattr(config, "api_key_source", None)
        where = {"DREAMSCALE_API_KEY": " (from DREAMSCALE_API_KEY)", "login": " (from login)"}
        return CheckResult("api key", "pass", "configured" + where.get(source, ""))
    return CheckResult("api key", "fail", "missing", error=errors.catalog("not_configured"))


def _check_camera_codec(config) -> CheckResult:
    from dreamscale.camera_codec import check_device

    status, detail, fix = check_device(config.camera_codec)
    error = None
    if status == "fail":
        error = errors.DreamscaleError(errors.ErrorInfo(
            code="camera_codec_device", problem=f"camera codec device: {detail}",
            cause="the [camera_codec] device in config.toml is not ready", fix=fix or "",
        ))
    return CheckResult("camera codec", status, detail, error=error)


def _check_sim_extra() -> CheckResult:
    missing = [
        name for name in ("mujoco", "robosuite")
        if importlib.util.find_spec(name) is None
    ]
    if not missing:
        return CheckResult("sim dependencies", "pass", "MuJoCo + robosuite installed")
    return CheckResult(
        "sim dependencies",
        "fail",
        ", ".join(missing),
        error=errors.catalog("sim_not_installed"),
    )


def _check_robot_port(config, port_probe: Callable[[str], str]) -> CheckResult:
    if config.robot_port is None:
        return CheckResult("robot port", "fail", "not configured",
                           error=errors.catalog("robot_port_not_found",
                                                port="(none configured)"))
    outcome = port_probe(config.robot_port)
    if outcome == "ok":
        return CheckResult("robot port", "pass", config.robot_port)
    if outcome == "permission_denied":
        return CheckResult("robot port", "fail", config.robot_port,
                           error=errors.catalog("serial_permission_denied",
                                                port=config.robot_port))
    return CheckResult("robot port", "fail", config.robot_port,
                       error=errors.catalog("robot_port_not_found", port=config.robot_port))


def _check_calibration(config) -> CheckResult:
    path = Path(config.calibration_path).expanduser()
    fmt = calibration_format(path)
    if fmt == "v3":
        return CheckResult("calibration", "pass", str(path))
    details = {
        "missing": f"no calibration file at {path}",
        "v2_legacy": "v2.1-format calibration found — lerobot 0.6.1 needs the v3.0 format",
        "invalid": f"unreadable calibration file at {path}",
    }
    return CheckResult("calibration", "fail", fmt,
                       error=errors.catalog("calibration_mismatch", detail=details[fmt]))


def _camera_capture_failure(role: str, index: int, prober) -> CheckResult:
    if index in prober.list_cameras():
        return CheckResult("camera", "fail", f"{role} index {index}",
                           error=errors.catalog("camera_busy", index=index))
    return CheckResult("camera", "fail", f"{role} index {index}",
                       error=errors.catalog("camera_missing", index=index))


def _check_cameras(config, prober, interactive: bool, input_fn, print_fn,
                   open_viewer) -> CheckResult:
    if config.camera_index is None or config.wrist_camera_index is None:
        return CheckResult(
            "camera", "fail", "side and wrist not configured",
            error=errors.catalog("camera_pair_not_configured"),
        )
    side_index = int(config.camera_index)
    wrist_index = int(config.wrist_camera_index)
    if side_index == wrist_index:
        return CheckResult(
            "camera", "fail", f"side and wrist both index {side_index}",
            error=errors.catalog("camera_pair_not_configured"),
        )
    with doctor_step("Checking cameras…"):
        frame = prober.capture_preview(side_index)
        if frame is None:
            return _camera_capture_failure("side", side_index, prober)
        wrist_frame = prober.capture_preview(wrist_index)
        if wrist_frame is None:
            return _camera_capture_failure("wrist", wrist_index, prober)
        preview = compose_coach_preview(frame)
    detail = f"side index {side_index}; wrist index {wrist_index}; coach preview: {preview}"
    if interactive:
        print_fn(f"Coach preview saved to {preview} (left: reference, right: yours)")
        open_viewer(preview)
        answer = input_fn("Does your framing roughly match the reference "
                          "(side angle, whole arm in frame)? [y/N] ")
        if answer.strip().lower() != "y":
            return CheckResult(
                "camera", "fail",
                f"framing mismatch — placement guide: {GOLDEN_PATH_URL}",
                error=errors.catalog("camera_missing", index=side_index))
    return CheckResult("camera", "pass", detail)


def _hardware_checks(*, config, interactive, port_probe, prober, calibrate_runner,
                     input_fn, print_fn, open_viewer, model=None) -> list[CheckResult]:
    results: list[CheckResult] = []
    with doctor_step("Checking robot port…"):
        port_result = _check_robot_port(config, port_probe)
    record_check(results, port_result)

    cal_result = _check_calibration(config)
    if cal_result.status == "fail" and interactive:
        if input_fn(
            "Run dreamscale robots so101 calibrate now? [y/N] "
        ).strip().lower() == "y":
            runner = calibrate_runner if calibrate_runner is not None else _run_calibrate
            runner()
            cal_result = _check_calibration(config)
    record_check(results, cal_result)

    from dreamscale.hardware.rig_file import rig_file_path

    if rig_file_path("so101").exists():
        results += _check_rig_cameras(model, interactive, input_fn, print_fn, open_viewer)
    else:
        camera = _check_cameras(config, prober, interactive, input_fn, print_fn, open_viewer)
        if camera.status == "pass":
            camera = CheckResult(camera.name, "warn", camera.detail + "; cameras are saved "
                                 "by index, which can change: rerun dreamscale robots so101 "
                                 "setup to save them by identity")
        record_check(results, camera)
    return results


def _check_rig_cameras(model, interactive, input_fn, print_fn, open_viewer,
                       *, prober=None) -> list[CheckResult]:
    """The rig file's side and wrist cameras through the shared per-role checks, then
    the framing coach on the side view."""
    from dreamscale.embodiments import SO101
    from dreamscale.hardware.cameras import RigCameraProber
    from dreamscale.hardware.rig_doctor import camera_checks
    from dreamscale.hardware.so101_config import load_config as load_rig

    rig = load_rig()
    results: list[CheckResult] = []
    try:
        roles = SO101.roles_for(model or SO101.policy_models[0], rig.roles)
    except ValueError:
        record_check(results, CheckResult(
            "camera", "fail", "side and wrist not configured",
            error=errors.catalog("camera_pair_not_configured"),
        ))
        return results
    record_checks(results, camera_checks(rig, roles, model=model))
    if not interactive or any(r.status == "fail" for r in results):
        return results
    with doctor_step("Capturing side camera preview…"):
        frame = (prober or RigCameraProber()).capture_preview(rig.camera("side"))
        preview = compose_coach_preview(frame) if frame is not None else None
    if preview is None:
        return results
    print_fn(f"Coach preview saved to {preview} (left: reference, right: yours)")
    open_viewer(preview)
    answer = input_fn("Does your framing roughly match the reference "
                      "(side angle, whole arm in frame)? [y/N] ")
    if answer.strip().lower() != "y":
        record_check(results, CheckResult(
            "camera framing", "fail", f"framing mismatch — placement guide: {GOLDEN_PATH_URL}",
        ))
    return results


_STATUS_MARKS = {
    "pass": ("✓", "green"), "warn": ("!", "yellow"), "fail": ("✗", "red"),
    "skip": ("·", "bright_black"),
}


def format_check(result: CheckResult, *, color: bool = False) -> str:
    icon, fg = _STATUS_MARKS[result.status]
    suffix = f": {result.detail}" if result.detail else ""
    if color:
        icon = typer.style(icon, fg=fg, bold=True)
        if result.status == "skip":
            return f"{icon} {typer.style(result.name + suffix, fg=fg)}"
    return f"{icon} {result.name}{suffix}"


def format_overall(results: list[CheckResult], *, label: str = "",
                   color: bool = False) -> str:
    """One-line verdict, e.g. '✗ Core checks failed (1 failed, 1 passed, 1 skipped)'."""
    counts = {status: sum(r.status == status for r in results) for status in _STATUS_MARKS}
    status = "fail" if counts["fail"] else "pass"
    tally = ", ".join(
        f"{counts[key]} {word}"
        for key, word in (
            ("fail", "failed"), ("warn", "warned"), ("pass", "passed"), ("skip", "skipped"),
        )
        if counts[key]
    )
    noun = f"{label} checks" if label else "checks"
    icon, fg = _STATUS_MARKS[status]
    # Capitalize a lowercase mode ("core"), never a product's own spelling ("xArm 7").
    noun = f"{noun[0].upper()}{noun[1:]}" if noun.islower() else noun
    line = f"{icon} {noun} {status}ed ({tally})"
    return typer.style(line, fg=fg, bold=True) if color else line


_ACTIVE_REPORTER: ContextVar[DoctorReporter | None] = ContextVar(
    "dreamscale_doctor_reporter", default=None,
)


class _StepStatus:
    """Rich renderable for an active doctor check; shows elapsed seconds after 2 s."""

    def __init__(self, label: str, *, clock: Callable[[], float] = time.monotonic) -> None:
        self.label = label
        self._clock = clock
        self._started_at = clock()

    def text(self) -> Text:
        elapsed = int(max(0.0, self._clock() - self._started_at))
        if elapsed >= 2:
            return Text(f"{self.label} ({elapsed}s)")
        return Text(self.label)

    def __rich_console__(self, _console: Console, _options: Any) -> Any:
        yield self.text()

    def __str__(self) -> str:
        return self.text().plain


class DoctorReporter:
    """Streams doctor check results as they complete, with a live spinner on interactive
    terminals and plain streamed lines when piped or given a custom ``print_fn``."""

    def __init__(
        self,
        *,
        print_fn: Callable[[str], None] | None = None,
        console: Console | None = None,
        clock: Callable[[], float] = time.monotonic,
        show_errors: bool = False,
    ) -> None:
        self._custom_console = console is not None
        self._print_fn = print_fn
        # Color only the default terminal output; typer.echo drops it when piped.
        self.color = print_fn is None
        self._clock = clock
        self._show_errors = show_errors
        self._console = (
            console if console is not None
            else (
                Console(highlight=False, soft_wrap=True, force_terminal=sys.stdout.isatty())
                if print_fn is None else None
            )
        )
        self._lock = threading.RLock()
        self._status: Status | None = None
        self._steps: list[_StepStatus] = []
        self._emitted_ids: set[int] = set()
        self._emitted_refs: list[CheckResult] = []
        self._closed = False
        self._token: Token[DoctorReporter | None] | None = None

    def __enter__(self) -> DoctorReporter:
        self._token = _ACTIVE_REPORTER.set(self)
        return self

    def __exit__(self, *_exc: object) -> None:
        try:
            self.close()
        finally:
            if self._token is not None:
                _ACTIVE_REPORTER.reset(self._token)
                self._token = None

    def _is_terminal(self) -> bool:
        return self._console is not None and bool(self._console.is_terminal)

    def _write_line(self, line: str) -> None:
        if self._print_fn is not None:
            self._print_fn(line)
        elif self._custom_console and self._console is not None:
            self._console.print(Text.from_ansi(line))
        else:
            typer.echo(line)

    def _stop_status_locked(self) -> None:
        if self._status is None:
            return
        with suppress(Exception):
            self._status.stop()
        self._status = None

    def _sync_status_locked(self) -> None:
        if self._closed or not self._is_terminal() or self._console is None:
            return
        if not self._steps:
            self._stop_status_locked()
            return
        current = self._steps[-1]
        if self._status is None:
            self._status = self._console.status(
                current,
                spinner="line",
                spinner_style="bold cyan",
                refresh_per_second=12.5,
            )
            self._status.start()
        else:
            self._status.update(current)

    def print_line(self, line: str) -> None:
        with self._lock:
            if self._closed:
                return
            self._stop_status_locked()
            self._write_line(line)
            self._sync_status_locked()

    def emit(self, result: CheckResult) -> None:
        with self._lock:
            if self._closed:
                return
            result_id = id(result)
            if result_id in self._emitted_ids:
                return
            self._emitted_ids.add(result_id)
            self._emitted_refs.append(result)
            self._stop_status_locked()
            self._write_line(format_check(result, color=self.color))
            if self._show_errors and result.error is not None:
                self._write_line(result.error.render())
            self._sync_status_locked()

    def emit_many(self, results: Sequence[CheckResult]) -> None:
        for result in results:
            self.emit(result)

    def flush(self, results: Sequence[CheckResult]) -> None:
        """Emit any checks not already streamed (for example from a test stub)."""
        self.emit_many(results)

    @contextmanager
    def step(self, label: str):
        entry = _StepStatus(label, clock=self._clock)
        with self._lock:
            if self._closed:
                yield
                return
            self._steps.append(entry)
            self._sync_status_locked()
        try:
            yield
        finally:
            with self._lock:
                for idx in range(len(self._steps) - 1, -1, -1):
                    if self._steps[idx] is entry:
                        del self._steps[idx]
                        break
                self._sync_status_locked()

    def run_async(self, coro):
        """Run an async doctor coroutine, closing and disabling progress immediately on
        cancellation or error before ``asyncio.run`` waits for any ``to_thread`` worker."""
        async def _guarded():
            try:
                return await coro
            except BaseException:
                self.close()
                raise

        return asyncio.run(_guarded())

    def close(self) -> None:
        with self._lock:
            self._closed = True
            self._steps.clear()
            self._stop_status_locked()


@contextmanager
def doctor_step(label: str):
    """Show live terminal status while a slow doctor check runs; no-op without a reporter."""
    reporter = _ACTIVE_REPORTER.get()
    if reporter is None:
        yield
        return
    with reporter.step(label):
        yield


def record_check(results: list[CheckResult], result: CheckResult) -> CheckResult:
    """Append a check result and stream it to the active doctor reporter, if any."""
    results.append(result)
    reporter = _ACTIVE_REPORTER.get()
    if reporter is not None:
        reporter.emit(result)
    return result


def record_checks(
    results: list[CheckResult], items: Sequence[CheckResult],
) -> list[CheckResult]:
    """Append check results and stream each to the active doctor reporter, if any."""
    items_list = list(items)
    results.extend(items_list)
    reporter = _ACTIVE_REPORTER.get()
    if reporter is not None:
        reporter.emit_many(items_list)
    return items_list


def run_doctor(*, mode: str = "core",
               interactive: bool = True,
               port_probe: Callable[[str], str] = probe_serial_port,
               prober: Any = None,
               calibrate_runner: Callable[[], None] | None = None,
               input_fn: Callable[[str], str] = input,
               print_fn: Callable[[str], None] | None = None,
               open_viewer: Callable[[Path], None] = _open_viewer,
               model: str | None = None) -> list[CheckResult]:
    mode = mode.lower()
    if mode == "hardware":
        mode = "so101"
    if mode not in {"core", "so101", "sim", "all"}:
        raise errors.DreamscaleError(errors.ErrorInfo(
            code="unknown_doctor_mode",
            problem=f"unknown doctor mode {mode!r}",
            cause="doctor expects one of: core, so101, sim, all",
            fix="choose the check set that matches what you are trying to run",
        ))
    config = load_config()
    prober = prober if prober is not None else OpenCVCameraProber()
    results: list[CheckResult] = []
    with DoctorReporter(print_fn=print_fn, show_errors=True) as reporter:
        emit_line = reporter.print_line
        if mode in {"so101", "all"}:
            emit_line("Dreamscale doctor (SO-101 hardware)")
        elif mode == "sim":
            emit_line("Dreamscale doctor (LIBERO sim)")

        record_check(results, _check_python())
        record_check(results, _check_api_key(config))
        if config.camera_codec.get("device"):  # only robots with a camera codec device
            with doctor_step("Checking camera codec…"):
                codec = _check_camera_codec(config)
            record_check(results, codec)

        if mode in {"so101", "all"}:
            record_check(results, _check_lerobot_pin())
            results += _hardware_checks(
                config=config,
                model=model,
                interactive=interactive,
                port_probe=port_probe,
                prober=prober,
                calibrate_runner=calibrate_runner,
                input_fn=input_fn,
                print_fn=emit_line,
                open_viewer=open_viewer,
            )

        if model is not None:
            from dreamscale.attended.model_check import cloud_checks, local_checks
            from dreamscale.embodiments import SO101
            from dreamscale.model_names import resolve_llm_model

            model = resolve_llm_model(model)
            record_checks(results, local_checks(SO101, model))
            with doctor_step(f"Checking cloud access ({public_model(model)})…"):
                cloud = reporter.run_async(cloud_checks(SO101, model, auth_config=config))
            record_checks(results, cloud)

        if mode in {"sim", "all"}:
            if mode == "all":
                emit_line("")
                emit_line("Dreamscale doctor (LIBERO sim)")
            with doctor_step("Checking sim dependencies…"):
                sim = _check_sim_extra()
            record_check(results, sim)

        if (
            not (os.environ.get(HOME_ENV) or os.environ.get(LEGACY_HOME_ENV))
            and legacy_home_in_use()
        ):
            emit_line(
                f"Using {LEGACY_HOME} from before the rename; new installs use {DEFAULT_HOME}."
            )

        all_passed = all(result.status != "fail" for result in results)
        label = {"so101": "hardware", "all": ""}.get(mode, mode)
        emit_line("")
        emit_line(format_overall(results, label=label, color=reporter.color))
        if not all_passed:
            rerun = (
                f"dreamscale doctor {mode}"
                + (f" --model {public_model(model)}" if model else "")
            )
            emit_line(f"Fix the failures above, then re-run: {rerun}")
    return results


def run_so101_doctor(*, model: str | None = None, **options) -> list[CheckResult]:
    """`dreamscale doctor so101 [--model M]`: hardware, then the model's cloud access."""
    return run_doctor(mode="so101", model=model, **options)


def _run_calibrate() -> None:
    from dreamscale.calibrate import run_calibrate

    run_calibrate()
