"""`deployments create`'s robot flags for a base whose family declares its create fields
(dreamscale_core.create_fields): which flags it takes, each parsed as its field's flag says and
checked as that field declares it, and the embodiment keys they write. How a value fits the rest
of the robot, and which preset a create names, stay the base's to check.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from typing import Any

from dreamscale_core.create_fields import CreateField, normalize_fields

from dreamscale.deploy_bases import DeployBase, cli, cmd, option_flag


def _choices(field: CreateField, item: str) -> tuple:
    return next(each for each in field.items if each.key == item).choices


def _camera_key_slot(field: CreateField, values: list[str]) -> list[dict]:
    slots = _choices(field, "slot")
    cameras = []
    for value in values:
        key, sep, slot = value.partition("=")
        key, slot = key.strip(), slot.strip()
        if not sep or not key or slot not in slots:
            raise ValueError(
                f"--camera takes key=slot with slot {', '.join(slots)} "
                f"(e.g. wrist_cam=left_wrist), got {value!r}"
            )
        cameras.append({"key": key, "slot": slot})
    return cameras


def _camera_key_role(field: CreateField, values: list[str]) -> list[dict]:
    roles = _choices(field, "role")
    cameras = []
    for value in values:
        key, sep, role = value.partition("=")
        if not sep or not key or role not in roles:
            raise ValueError(f"--camera takes KEY=ROLE, the role one of {', '.join(roles)}")
        cameras.append({"key": key, "role": role})
    return cameras


def _camera_key_view_crop(field: CreateField, values: list[str]) -> list[dict]:
    views = _choices(field, "view")
    cameras = []
    for value in values:
        key, sep, rest = value.partition("=")
        view, colon, crop = rest.partition(":")
        key, view = key.strip(), view.strip()
        box = [part.strip() for part in crop.split(",")] if colon else None
        if (not sep or not key or view not in views
                or (box is not None and (len(box) != 4 or not all(p.isdigit() for p in box)))):
            raise ValueError(
                f"--camera takes key=view or key=view:top,left,height,width (view one of "
                f"{', '.join(views)}; the crop in capture pixels), got {value!r}"
            )
        cameras.append({"key": key, "view": view,
                        "crop": None if box is None else [int(p) for p in box]})
    return cameras


def _arm_side_joints(field: CreateField, values: list[str]) -> list[dict]:
    arms = []
    for value in values:
        side, sep, joints = value.partition(":")
        side, joints = side.strip(), joints.strip()
        if not sep or not side or not joints.isdecimal():
            raise ValueError(f"--arm takes side:joints (e.g. left:6), got {value!r}")
        arms.append({"side": side, "joints": int(joints)})
    return arms


def _arm_right_or_both(field: CreateField, values: list[str]) -> tuple[str, ...]:
    last = None
    for value in values:
        choice = value.strip().lower()
        if choice not in ("right", "both"):
            raise ValueError(f"--arm is right or both, got {value!r}")
        last = choice
    return ("right",) if last == "right" else ("left", "right")


def _bool_csv_or_none(field: CreateField, value: str) -> list[bool] | None:
    mask = cmd.parse_delta_mask(value)
    return None if mask == cmd.CLEAR else mask


# Core's flag parsers (create_fields.PARSERS) that a family Core declares names, by name. Each
# only splits and converts what the CLI got.
PARSERS: dict[str, Callable[[CreateField, Any], Any]] = {
    "camera_key_view": lambda field, values: cmd.parse_cameras(values) or [],
    "camera_key_slot": _camera_key_slot,
    "camera_key_feature": lambda field, values: cmd.parse_feature_cameras(values),
    "camera_key_role": _camera_key_role,
    "camera_key_view_crop": _camera_key_view_crop,
    "arm_right_or_both": _arm_right_or_both,
    "arm_side_joints": _arm_side_joints,
    "bool_csv_or_none": _bool_csv_or_none,
    "store_false": lambda field, value: False,
}

def validate_keep_warm(keep_warm: str | None) -> None:
    if keep_warm is not None and keep_warm not in cmd.KEEP_WARM_VALUES:
        raise cli.typer.BadParameter(
            f"use one of {', '.join(cmd.KEEP_WARM_VALUES)}", param_hint="'--keep-warm'"
        )


def prefix_options(
    base: DeployBase, given: Mapping[str, Any], *, region: str | None,
    rtc: str | None, keep_warm: str | None, preset_error: str, **flags: Any,
) -> tuple[dict, str | None, str | None]:
    """Prepare the common create options for a deployment with trained prefix RTC."""
    if given.get("rtc_max_delay") is not None:
        raise cli.typer.BadParameter(
            f"--rtc-max-delay doesn't apply to {base.label} deployments, whose RTC flags "
            "are --rtc and --rtc-prefix.", param_hint="'--rtc-max-delay'",
        )
    validate_keep_warm(keep_warm)
    robot = embodiment(base, given, **flags)
    try:
        region = cmd.parse_region(region)
        if robot.get("preset") not in (None, *base.cli.presets):
            raise ValueError(preset_error)
        method = None if rtc is None else rtc.strip().lower()
        if method is not None and method not in base.descriptor.rtc.methods:
            raise ValueError(f"--rtc is off or trained for {base.label}, got {rtc!r}")
    except ValueError as error:
        raise cli.typer.BadParameter(str(error)) from None
    return robot, region, method


def fields(base: DeployBase) -> tuple[CreateField, ...] | None:
    """The base's create fields, as its family's descriptor declares them (None: none)."""
    return base.descriptor.create_fields


def validate_value(field: CreateField, parsed: Any) -> None:
    """Check a supplied flag's parsed value against its field alone without changing it.

    The base fills in the rest of the robot from Detect or its preset, so the field must
    accept the value with no other key given. The preset itself is the base's to resolve.
    """
    if parsed is None or field.key == "embodiment.preset":
        return
    key = field.key.removeprefix("embodiment.")
    normalize_fields((field,), (), {"embodiment": {key: parsed}})


def embodiment(base: DeployBase, given: Mapping[str, Any], **named: Any) -> dict:
    """The embodiment a create's robot flags write, by its fields' keys (``embodiment.`` left
    off): each flag the CLI got (``given``, and the ones a base's create takes by name), parsed
    as its field's flag says. A robot flag no field declares is refused by name before any value
    is read, unless the base's create reads it itself (``Create.own_flags``). A value its field
    refuses (Core's ``normalize_fields``) is refused by its flag in that reader's words, before
    the base reads or uploads the checkpoint."""
    declared = {spelling: field for field in fields(base) or () if field.flag is not None
                for spelling in (field.flag.name, *field.flag.aliases)}
    # A flag the CLI didn't get is None, False (a switch) or [] (a repeatable option), so a
    # value a base names wins over ``given``'s only where it was given.
    got = {option_flag(name): value for name, value in (*given.items(), *named.items())
           if name not in cli._CREATE_OPTIONS and value is not None
           and (value is not False or name == "clip_state")
           and value != []}
    refused = [flag for flag in got if flag not in declared and flag not in base.create.own_flags]
    if refused:
        takes = [*base.create.own_flags, *(
            each.flag.name for each in fields(base) or ()
            if each.flag is not None and not each.flag.hidden)]
        listed = (", which take no robot flags" if not takes
                  else f", whose only robot flag is {takes[0]}" if len(takes) == 1
                  else f", whose robot flags are {', '.join(takes[:-1])} and {takes[-1]}")
        raise cli.typer.BadParameter(
            f"{refused[0]} doesn't apply to {base.label} deployments{listed}.",
            param_hint=f"'{refused[0]}'")
    out: dict = {}
    for flag, value in got.items():
        field = declared.get(flag)
        if field is None:
            continue
        try:
            parsed = value if field.flag.parse is None else PARSERS[field.flag.parse](field, value)
            validate_value(field, parsed)
        except ValueError as error:
            raise cli.typer.BadParameter(str(error), param_hint=f"'{flag}'") from None
        out[field.key.removeprefix("embodiment.")] = parsed
    return out
