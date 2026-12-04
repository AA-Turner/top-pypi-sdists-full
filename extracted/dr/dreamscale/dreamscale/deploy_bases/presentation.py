"""Common deployment row text used alongside a base's own details."""

from collections.abc import Mapping

from dreamscale.deploy_bases import cmd


def preset_parts(
    label: str, presets: Mapping[str, str], spec: dict, *, state_label: str = "state",
) -> list[str]:
    parts = [label]
    if spec.get("preset"):
        parts.append(presets.get(spec["preset"], "Custom"))
    if spec.get("state_dim") is not None:
        parts.append(cmd.widths_text(spec) if state_label == "state"
                     else f"{state_label} {spec['state_dim']}")
    return parts


def prefix_part(row: dict, *, show_training: bool = False) -> list[str]:
    if row.get("status") != "building" and (rtc := cmd.prefix_rtc(row)):
        return [f"RTC {rtc}"]
    spec = row.get("embodiment") or {}
    if show_training and not row.get("rtc_method") and spec.get("trained_rtc_max_delay"):
        return [f"trained with RTC (up to {spec['trained_rtc_max_delay']} actions)"]
    return []


def joint_camera_summary(label: str, row: dict) -> str:
    spec = row.get("embodiment") or {}
    parts = [label]
    if spec.get("action_dim") is not None:
        kind = "joints" if spec.get("action_space") == "absolute_joint_position" else "values"
        parts.append(f"{spec['action_dim']} {kind}")
    if spec.get("cameras"):
        count = len(spec["cameras"])
        parts.append(f"{count} camera{'s' if count != 1 else ''}")
    if spec.get("action_horizon") is not None:
        parts.append(f"{spec.get('executed_actions')} of {spec['action_horizon']} actions at "
                     f"{cmd.hz_text(spec.get('action_hz'))} Hz")
    return " · ".join(parts)
