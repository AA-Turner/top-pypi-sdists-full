"""A units base whose deployments run one robot preset (DSL-353 P20, docs/plans/
2026-10-30-family-registries.md §6.6): the export fixes its cameras, widths, chunk and rate, and
its RTC is off or trained with a prefix cap. The rate reaches the deployment record, and the
SDK reads it there: ``PresetUnits.action_hz`` is only what a row shows where the record names
none. A create declares `--hz` only where the family's server takes it (``declared_rates``). Its
CLI hooks (`deployments create`, the robot line, Detect's lines, `deployments rtc`) are this
module's, from the facts its transport module declares, and so are its sessions' deployment
block (``PresetSessionDeployment``) and contract (``preset_runtime_contract``).

A base declares one ``PresetUnits`` and passes ``sections()`` to its ``DeployBase``; what it does
beyond them (a `dreamscale run` runner, aliases, its own Detect lines) stays in its module.
"""

from __future__ import annotations

import math
import re
import time
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING, Any, ClassVar

# The fastest any units family's deployment runs (π0.5's, GR00T's and ABC-VLA's MAX_HZ too).
from dreamscale_core.deploy_errors import wrong_wire
from dreamscale_core.reference_limits import MAX_HZ

from dreamscale.deploy_bases import Create, Detect, Rtc, Show, cli, cmd, robot_presets
from dreamscale.deploy_bases.session import (
    build_runtime_contract,
    check_rtc,
    parse_deployment_core,
)

if TYPE_CHECKING:
    from dreamscale.policy.deployment import PresetLayout


@dataclass(frozen=True)
class PresetUnits:
    """One robot preset's units base, as its transport module declares it."""

    name: str  # its base: the model its deployments serve
    label: str  # what its refusals call it
    source_format: str
    preset: str
    preset_label: str  # how its rows and Detect name the robot ("Bimanual YAM")
    # Each camera: the key the robot sends it under, and the checkpoint camera it fills.
    cameras: tuple[tuple[str, str], ...]
    state_dim: int
    action_dim: int
    action_horizon: int
    # The family's usual rate: Detect's lines, and a row whose record names none. Never a limit
    # on the rate a deployment runs at (its record's: PresetSessionDeployment).
    action_hz: float
    action_space: str
    joint_unit: str | None
    gripper_unit: str | None
    gripper_indices: tuple[int, ...]
    # Trained RTC's contract, and the most prefix rows a request carries (None: RTC off).
    rtc_contract: str | None = None
    max_trained_rtc_delay: int = 0
    # Its robot line's name (default: label), how prose names its robot (default: its
    # preset's label), and what a user deploys.
    title: str | None = None
    robot: str | None = None
    noun: str = "export"
    # Detect's lines where the base prints its own (default: ``found_lines``).
    describe_found: Callable[[dict], list[str]] | None = None
    # The checkpoint camera slots `--camera key=slot` (and with it `--arm`) names: a custom
    # robot's (`--preset custom`), or the preset's, which its server keeps or makes custom.
    custom_cameras: tuple[str, ...] = ()
    # The rows a robot executes per chunk when the export doesn't say (default: the chunk).
    default_executed: int | None = None
    # The rates a create may declare (`--hz`, sent as its robot's ``action_hz``), as the
    # family's server takes them: () none (its server refuses the key, so `--hz` is refused
    # here, as it always was); some, only those (refused here otherwise); None, any (the
    # server's validation decides, its answer reaching the user as it says it). Each family's
    # package widens this, in its base's declaration, when its server takes a declared rate.
    declared_rates: tuple[float, ...] | None = ()
    # The robot a create runs from what Detect read (``found``), the robot the create named
    # (None: the preset's) and its declared rate: the embodiment sent (it may refuse, say a
    # rate the export doesn't record and the create didn't declare). None: the named robot, or
    # the preset's.
    robot_from_found: Callable[[dict, dict | None, float | None], dict] | None = None
    # `--preset custom` names the robot its export records (sent as the bare custom preset).
    custom_from_export: bool = False
    # Custom-robot CLI options accepted only by bases whose server schema declares them.
    supports_gripper_range: bool = False
    ee_frame_pattern: re.Pattern[str] | None = None

    @property
    def trained(self) -> bool:
        return self.rtc_contract is not None

    @property
    def joints(self) -> bool:
        return self.action_space == "absolute_joint_position"

    def takes_rate(self, hz: Any) -> bool:
        """Whether a create may declare ``hz`` (``declared_rates``)."""
        return self.declared_rates is None or (
            isinstance(hz, int | float) and not isinstance(hz, bool)
            and float(hz) in self.declared_rates)

    def _fixed(self) -> str:
        """What its robot fixes, as its refusals say it."""
        fixed = "cameras and widths are" if self.declared_rates is None else (
            "cameras, widths and rate are")
        return f"{self.label} runs the {self.robot or self.preset_label} (its {fixed} fixed)"

    def sections(self) -> dict[str, Any]:
        """Its ``DeployBase`` sections."""
        return {
            "create": Create(command=self.create,
                             official=self.create_official if self.custom_cameras else None),
            "show": Show(robot_line=self.robot_line, lists_rtc=self.trained),
            "detect": Detect(as_itself=True, found_lines=self.describe_found or self.found_lines),
            "rtc": Rtc(set=self.set_rtc if self.trained else None),
        }

    # --- rows ---------------------------------------------------------------------------------

    def robot_name(self, spec: dict) -> str:
        """The preset's label, or a custom robot's cameras (it isn't the preset's robot)."""
        if self.custom_cameras and spec.get("preset") == "custom":
            keys = ", ".join(c.get("key", "?") for c in spec.get("cameras") or ())
            return f"custom robot ({keys})" if keys else "custom robot"
        return self.preset_label

    def robot_line(self, checkpoint: dict) -> str:
        """`<title> · <robot> · 25 of 50 actions at 30 Hz · RTC trained (…)`: the rate the
        deployment record holds."""
        spec = checkpoint.get("embodiment") or {}
        executed = spec.get("executed_actions")
        parts = [self.title or self.label, self.robot_name(spec),
                 f"{executed or self.default_executed or self.action_horizon} of "
                 f"{self.action_horizon} actions at "
                 f"{cmd._hz(spec.get('action_hz') or self.action_hz)} Hz"]
        if self.trained and checkpoint.get("status") != "building" and (
                rtc := cmd.prefix_rtc(checkpoint)):
            parts.append(f"RTC {rtc}")
        return " · ".join(parts)

    def found_lines(self, found: dict) -> list[str]:
        """What Detect read: which export, its robot and its RTC."""
        checkpoint = found.get("checkpoint") or {}
        step = checkpoint.get("step")
        actions = (f"{self.action_dim} joint targets" if self.joints
                   else f"{self.action_dim}-value {self.action_space} actions")
        cameras = ", ".join(feature.replace("_", " ") for _, feature in self.cameras)
        lines = [
            f"{self.noun.capitalize()}: {checkpoint.get('path') or 'the repository root'}"
            + (f" (step {step:,})" if isinstance(step, int) else ""),
            f"Robot: {self.preset_label} ({actions}; cameras {cameras}; "
            f"{cmd._hz(self.action_hz)} Hz)",
        ]
        if self.trained:
            trained = (found.get("rtc") or {}).get("trained_max_delay") or 0
            lines.append(f"RTC: trained (prefix up to {trained})" if trained
                         else "RTC: off (not trained)")
        return lines

    # --- `deployments create` -----------------------------------------------------------------

    def run_add(self, *, repo: str, revision=None, name=None, hf_token=None, path=None,
                executed=None, rtc=None, rtc_prefix=None, region="auto", wait=True,
                keep_warm=None, slug=None, region_fallback=None, client_factory=None,
                print_fn=print, sleep=time.sleep, robot: dict | None = None, hz=None,
                ee_frame: str | None = None):
        """Read an export (a Hub repo or a local folder), pin the resolved commit, and deploy
        it on the preset's robot, or on ``robot``, the one the create names. ``hz``: the
        robot's declared control rate, sent as its ``action_hz`` where the family's server takes
        one (``declared_rates``), for the server to accept or refuse."""
        if hz is not None and not self.takes_rate(hz):
            raise cmd._invalid(self._fixed(), "omit the rate (hz)")
        if hz is not None and (isinstance(hz, bool) or not isinstance(hz, int | float)
                               or not math.isfinite(hz) or hz <= 0):
            raise cmd._invalid("--hz is the robot's control rate in Hz, a positive number",
                               "pass --hz 30, say")
        if client_factory is None:
            from dreamscale.control import ControlPlaneClient

            client_factory = ControlPlaneClient
        region = cmd._check_region(client_factory, self.name, self.label, region,
                                   print_fn=print_fn)
        if self.trained:
            if rtc not in (None, "off", "trained"):
                raise cmd._invalid(f"{self.label} runs RTC off or trained",
                                   "use --rtc off or --rtc trained")
            if rtc_prefix is not None and rtc == "off":
                raise cmd._invalid("--rtc-prefix goes with trained RTC",
                                   "omit --rtc-prefix, or --rtc off")
        elif rtc not in (None, "off") or rtc_prefix is not None:
            raise cmd._invalid(f"{self.label} runs RTC off", "omit --rtc and --rtc-prefix")
        folder = cmd._local_source(repo, self.name)
        if folder and (revision is not None or hf_token is not None):
            raise cmd._invalid(
                f"a local {self.noun} has no Hub revision or token",
                "omit --revision and --hf-token",
            )
        token = cmd.hugging_face.token(hf_token) if folder is None else None
        if folder:
            found = cmd._inspect_local(client_factory, folder, print_fn, path=path,
                                       base=self.name)
        else:
            _, found = cmd._inspect_with_status(
                client_factory, repo, revision, token, print_fn, base=self.name, path=path,
            )
        if found.get("source_format") != self.source_format:
            article = "an" if self.label[:1].lower() in "aeiou" else "a"
            raise cmd._invalid(f"the server did not read {article} {self.label} {self.noun}",
                               "update the SDK and retry")
        for line in (self.describe_found or self.found_lines)(found):
            if (robot or hz is not None) and line.startswith("Robot: "):
                # Detect reads the export; the robot (or its rate) is the create's declaration.
                rate = f" at {cmd._hz(hz)} Hz" if hz is not None else ""
                line = f"Robot: {self.robot_name(robot or {})}{rate} (declared)"
            print_fn(line)
        if self.trained:
            trained = (found.get("rtc") or {}).get("trained_max_delay") or 0
            method = rtc or ("trained" if rtc_prefix is not None else None)
            if method == "trained" and not trained:
                raise cmd._invalid(
                    f"this {self.noun} records no prefix training, so it can't run trained "
                    "RTC", "omit --rtc (it runs RTC off)",
                )
        else:
            method = "off"
        embodiment: dict = (self.robot_from_found(found, robot, hz) if self.robot_from_found
                            else dict(robot) if robot else {"preset": self.preset})
        if executed is not None:
            embodiment["executed_actions"] = executed
        if ee_frame is not None:
            embodiment["ee_frame"] = ee_frame
        if hz is not None:
            # The server's validation decides; its refusal reaches the user as it says it.
            embodiment["action_hz"] = float(hz)
        source = found.get("request") or {}
        local = {}
        if folder:
            local = {
                "upload_id": cmd._upload_checkpoint(
                    client_factory, folder, found, print_fn, base_model=self.name
                ),
                "source_format": self.source_format, "shown": str(Path(repo).expanduser()),
            }
            repo, name = None, name or folder.label
        else:
            repo, revision = source["repo"], source["revision"]
        return cmd.run_add(
            repo=repo, model=self.name, revision=revision, name=name, hf_token=token,
            embodiment=embodiment, region=region, wait=wait,
            client_factory=client_factory, print_fn=print_fn, sleep=sleep,
            keep_warm=keep_warm, slug=slug,
            source_path=source.get("source_path") or (found.get("source") or {}).get("path", ""),
            rtc_method=method, rtc_max_delay=rtc_prefix, region_fallback=region_fallback, **local,
        )

    def create(self, *, repo, given, preset, camera, hz, path, executed, steps, joint_unit, rtc,
               rtc_prefix, revision, name, hf_token, region, wait, keep_warm, slug,
               region_fallback=None) -> None:
        """`deployments create --base <its name>`: the options its robot leaves open. A declared
        `--hz` (the preset's robot's or a custom one's) goes to the server where the family's
        server takes it (``declared_rates``), and is refused here otherwise; the cameras (with
        their `--arm`) and joint unit a create names go to it where its preset takes them
        (``_preset_robot``). `--preset custom` is the robot the create names
        (``custom_cameras``) or the one its export records (``custom_from_export``)."""
        allowed = ("path", "executed", "rtc")
        allowed += ("arm",) if self.custom_cameras else ()
        allowed += ("gripper_range",) if self.supports_gripper_range else ()
        allowed += ("ee_frame",) if self.ee_frame_pattern is not None else ()
        unsupported = {key: value for key, value in given.items() if key not in allowed}
        ee_frame = (
            self._parse_ee_frame(given.get("ee_frame"))
            if self.ee_frame_pattern is not None
            else None
        )
        arm = self._arm_selector(given.get("arm")) if self.custom_cameras else None
        if arm is not None and preset != "custom" and not camera:
            raise cli.typer.BadParameter("--arm goes with --preset custom or --camera")
        robot = self._custom_robot(
            preset, camera, arm if preset == "custom" else None, given.get("gripper_range")
        )
        if robot is not None:
            preset, camera = None, None
        elif preset in (None, self.preset) and (camera or joint_unit is not None):
            robot = self._preset_robot(camera, joint_unit)
            if robot is not None:
                preset, camera, joint_unit = None, None, None
                if arm is not None:
                    robot["arms"] = self._arms(arm)
        elif preset == self.preset or (preset == "custom" and self.custom_from_export):
            robot, preset = {"preset": preset}, None
        if preset not in (None, self.preset) or camera or (
            hz is not None and not self.takes_rate(hz)) or (
            steps is not None or joint_unit is not None
            or (not self.trained and (rtc not in (None, "off") or rtc_prefix is not None))
            or any(value is not None for value in unsupported.values())
        ):
            flags = ["--path", "--executed"]
            flags += ["--hz"] if self.declared_rates is None else [
                f"--hz {cmd._hz(rate)}" for rate in self.declared_rates]
            flags += ["--rtc", "--rtc-prefix"] if self.trained else []
            options = f"{', '.join(flags[:-1])} and {flags[-1]}"
            raise cli.typer.BadParameter(f"{self._fixed()}; pass only {options}.")
        result = {}
        cli._run(
            lambda **kwargs: result.update(self.run_add(**kwargs)),
            repo=repo, revision=revision, name=name, hf_token=hf_token, path=path,
            executed=executed, rtc=rtc, rtc_prefix=rtc_prefix, region=region or cmd.AUTO_REGION,
            wait=wait, keep_warm=keep_warm, slug=slug, region_fallback=region_fallback,
            robot=robot, hz=hz, ee_frame=ee_frame,
        )
        if result.get("status") == "failed":
            raise cli.typer.Exit(code=1)

    def _preset_robot(self, camera, joint_unit) -> dict | None:
        """The preset with the cameras a create names (`--camera key=slot`, ``custom_cameras``),
        for its server to keep or make custom; None where its preset takes none of them, or a
        joint unit (refused)."""
        if not self.custom_cameras or joint_unit is not None:
            return None
        return {"preset": self.preset, "cameras": self._custom_cameras(camera)}

    def _parse_ee_frame(self, value: str | None) -> str | None:
        if value is None:
            return None
        if self.ee_frame_pattern is None or not isinstance(value, str) or (
            not self.ee_frame_pattern.fullmatch(value)
        ):
            raise cli.typer.BadParameter(
                f"--ee-frame is not a valid pose frame id (got {value!r})"
            )
        return value

    def _parse_gripper_ranges(
        self, raw: Sequence[str] | None, arms: list[str]
    ) -> list[list[float]] | None:
        if not raw:
            return None
        spans: list[list[float]] = []
        for item in raw:
            closed_s, sep, open_s = str(item).partition(":")
            if not sep:
                raise cli.typer.BadParameter(
                    f"--gripper-range takes closed:open (got {item!r})"
                )
            try:
                closed, opened = float(closed_s), float(open_s)
            except ValueError:
                raise cli.typer.BadParameter(
                    f"--gripper-range values must be numbers (got {item!r})"
                ) from None
            if not (math.isfinite(closed) and math.isfinite(opened)) or closed == opened:
                raise cli.typer.BadParameter(
                    "--gripper-range closed and open must be two distinct finite numbers "
                    f"(got {item!r})"
                )
            spans.append([closed, opened])
        if len(spans) != len(arms):
            raise cli.typer.BadParameter(
                f"--gripper-range needs {len(arms)} span(s) for arms {', '.join(arms)} "
                f"(got {len(spans)})"
            )
        return spans

    def _custom_robot(
        self, preset, camera, arm, gripper_range: Sequence[str] | None = None
    ) -> dict | None:
        """A custom robot (`--preset custom --camera key=slot`, `--arm right` for one arm,
        `--gripper-range closed:open`), or None for the preset's."""
        if arm is not None and (preset != "custom" or not self.custom_cameras):
            raise cli.typer.BadParameter("--arm goes with --preset custom")
        if gripper_range and (preset != "custom" or not self.supports_gripper_range):
            raise cli.typer.BadParameter("--gripper-range goes with --preset custom")
        if preset != "custom" or not self.custom_cameras:
            return None
        arms = self._arms(arm)
        out: dict[str, Any] = {
            "preset": "custom", "arms": arms, "cameras": self._custom_cameras(camera)
        }
        spans = self._parse_gripper_ranges(gripper_range, arms)
        if spans is not None:
            out["gripper_range"] = spans
        return out

    @staticmethod
    def _arm_selector(arm: str | list[str] | None) -> str | None:
        """Keep the last value, as a scalar CLI arm selector did."""
        if isinstance(arm, list):
            return arm[-1] if arm else None
        return arm

    @staticmethod
    def _arms(arm) -> list[str]:
        """`--arm`: right (one arm), or both (the default)."""
        if arm not in (None, "right", "both"):
            raise cli.typer.BadParameter(f"--arm is right (one arm) or both, not {arm!r}")
        return ["right"] if arm == "right" else ["left", "right"]

    def create_official(self, *, official, preset, camera, given, rtc, name, region, wait,
                        keep_warm, slug, region_fallback=None) -> None:
        """`deployments create --base <its name> --official <checkpoint>`: one of its family's
        own published checkpoints, from the server's copy (no download, no upload). A
        fine-tune runs the robot it was trained for; the base runs `--preset`, or a custom
        robot (`--preset custom --camera ... [--arm right]`)."""
        allowed_official = {"rtc", "arm"}
        if self.supports_gripper_range:
            allowed_official.add("gripper_range")
        if self.ee_frame_pattern is not None:
            allowed_official.add("ee_frame")
        unsupported = {key: value for key, value in given.items()
                       if value is not None and key not in allowed_official}
        if unsupported:
            raise cli.typer.BadParameter(
                f"an official checkpoint takes only --preset, --camera, --arm, --rtc, --slug, "
                f"--region and --keep-warm (not --{next(iter(unsupported)).replace('_', '-')})")
        ee_frame = (
            self._parse_ee_frame(given.get("ee_frame"))
            if self.ee_frame_pattern is not None
            else None
        )
        robot = self._custom_robot(
            preset, camera, self._arm_selector(given.get("arm")), given.get("gripper_range")
        )
        if robot is None and preset is not None:
            if preset not in (self.preset, "custom"):
                raise cli.typer.BadParameter(f"{self.label} runs the {self.preset_label} or "
                                             "--preset custom")
            robot = {"preset": self.preset}
        if ee_frame is not None:
            robot = {**(robot or {"preset": self.preset}), "ee_frame": ee_frame}
        if rtc not in (None, "off", "trained"):
            raise cli.typer.BadParameter(f"{self.label} runs RTC off or trained")
        result = {}
        cli._run(
            lambda **kwargs: result.update(cmd.run_add(**kwargs)),
            repo=None, model=self.name, official=official, embodiment=robot, name=name,
            rtc_method=rtc, region=region or cmd.AUTO_REGION, wait=wait, keep_warm=keep_warm,
            slug=slug, region_fallback=region_fallback, shown=f"the official {official}",
        )
        if result.get("status") == "failed":
            raise cli.typer.Exit(code=1)

    def _custom_cameras(self, camera) -> list[dict]:
        """`--camera key=slot`, one per camera the robot has (a slot it doesn't send is black)."""
        slots = ", ".join(self.custom_cameras)
        pairs = []
        for item in camera or ():
            key, sep, slot = str(item).partition("=")
            if not sep or not key or slot not in self.custom_cameras:
                raise cli.typer.BadParameter(
                    f"--camera takes key=slot, the slot one of {slots} (got {item!r})")
            pairs.append({"key": key, "feature": slot})
        if not pairs or len({p["key"] for p in pairs}) != len(pairs) or len(
                {p["feature"] for p in pairs}) != len(pairs):
            raise cli.typer.BadParameter(
                f"a custom {self.label} robot names each camera once: --camera key=slot for "
                f"each of {slots} it has")
        pairs.sort(key=lambda pair: self.custom_cameras.index(pair["feature"]))
        return pairs

    # --- `deployments rtc` --------------------------------------------------------------------

    def set_rtc(self, row, checkpoint_id, method, max_delay, client_factory, print_fn) -> dict:
        return cmd._set_prefix_rtc(row, checkpoint_id, method, max_delay, client_factory,
                                   print_fn, label=self.label)


# --- sessions ---------------------------------------------------------------------------------
# A base's ``dreamscale.policy.<family>_deployment`` module subclasses PresetSessionDeployment
# with its ``units`` and binds preset_runtime_contract to it; its ``ExportedBase`` names both.
# The session's deployment block must be the preset's robot exactly (its cameras, widths, units
# and chunk), and its RTC off or trained within the checkpoint's prefixes. Its rate is the
# block's own (the deployment record's, from the export or the create's declaration): the
# session paces at it, whatever the family's usual rate.


@dataclass(frozen=True)
class PresetCamera:
    key: str  # what the robot sends its frames under
    feature: str  # the checkpoint camera it fills

    @classmethod
    def from_json(cls, data: Any) -> PresetCamera:
        if not isinstance(data, dict) or set(data) != {"key", "feature"} or not all(
            isinstance(value, str) and value for value in data.values()
        ):
            raise ValueError("a camera is its key and the checkpoint camera it fills")
        return cls(data["key"], data["feature"])


@dataclass(frozen=True)
class PresetSessionDeployment:
    units: ClassVar[PresetUnits]

    id: str
    preset: str
    cameras: tuple[PresetCamera, ...]
    state_dim: int
    action_dim: int
    action_horizon: int
    executed_actions: int
    action_hz: float
    action_space: str
    joint_unit: str | None
    gripper_indices: tuple[int, ...]
    gripper_unit: str | None
    rtc_method: str
    rtc_max_delay: int | None

    @property
    def camera_keys(self) -> tuple[str, ...]:
        return tuple(camera.key for camera in self.cameras)

    @property
    def joints(self) -> bool:
        return self.action_space == "absolute_joint_position"

    @property
    def robot(self) -> str | None:
        """The SDK robot preset it drives, where a base declares that robot's layout."""
        return self.preset if self.layout is not None else None

    @property
    def layout(self) -> PresetLayout | None:
        """That robot's joint layout, units and observe helper (``robot_presets``)."""
        return robot_presets().get(self.preset)

    @property
    def normalized_gripper_indices(self) -> tuple[int, ...]:
        return self.gripper_indices if self.gripper_unit == "normalized_0_1" else ()

    @classmethod
    def unchecked(cls, data: Any) -> PresetSessionDeployment:
        """The block's fields as the server sends them, refused only where it isn't the base's
        or lacks one: its robot and RTC unchecked (``from_json`` checks them against the
        preset, a base's custom robot against its own bounds)."""
        return cls(**parse_deployment_core(
            data, base_model=cls.units.name, label=cls.units.label,
            keys=("preset", "action_horizon", "rtc_method"), camera=PresetCamera.from_json,
            extra=lambda data: {
                "joint_unit": data.get("joint_unit"),
                "gripper_unit": data.get("gripper_unit"),
                "gripper_indices": tuple(data.get("gripper_indices") or ()),
                "rtc_max_delay": data.get("rtc_max_delay"),
            },
        ))

    @classmethod
    def from_json(cls, data: Any) -> PresetSessionDeployment:
        units = cls.units
        result = cls.unchecked(data)
        robot = units.robot or units.preset_label
        if (
            result.preset != units.preset
            or tuple((camera.key, camera.feature) for camera in result.cameras) != units.cameras
            or any(type(value) is not int or value != expected for value, expected in (
                (result.state_dim, units.state_dim), (result.action_dim, units.action_dim),
                (result.action_horizon, units.action_horizon),
            ))
            or (result.action_space, result.joint_unit, result.gripper_unit) != (
                units.action_space, units.joint_unit, units.gripper_unit)
            or result.gripper_indices != units.gripper_indices
            or type(result.executed_actions) is not int
            or not 1 <= result.executed_actions <= units.action_horizon
            # The record's rate, any the server accepted from 1 Hz (slower would stall the loop
            # between rows) to MAX_HZ (faster would spin it).
            or isinstance(result.action_hz, bool)
            or not isinstance(result.action_hz, int | float)
            or not math.isfinite(result.action_hz)
            or not 1 <= result.action_hz <= MAX_HZ
        ):
            raise wrong_wire(units.label, robot)
        trained = data.get("trained_rtc_max_delay")
        check_rtc(units.label, result.rtc_method, result.rtc_max_delay, {
            "trained": min(trained, units.max_trained_rtc_delay),
        } if units.trained and type(trained) is int else {})
        return result


def preset_runtime_contract(cls: type[PresetSessionDeployment], resolved: Any,
                            deployment: Any) -> Any:
    """The session's contract: the deployment's sealed one, refused where the server's
    resolved runtime differs from it."""
    if not isinstance(deployment, cls):
        deployment = cls.from_json(deployment)
    layout = deployment.layout
    return build_runtime_contract(
        resolved, deployment, label=cls.units.label,
        rtc_contract=cls.units.rtc_contract if deployment.rtc_method == "trained" else None,
        hold_behavior="current_position" if deployment.joints else "wait",
        joint_unit=deployment.joint_unit,
        normalized_gripper_indices=deployment.normalized_gripper_indices,
        **({"joint_groups": layout.joint_groups, "gripper_indices": layout.gripper_indices,
            "startup_motion_delay_s": layout.startup_motion_delay_s}
           if layout is not None and deployment.joints else {}),
    )
