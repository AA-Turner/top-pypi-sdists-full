"""The settings of a converted model's modules, beside the original's.

The output check runs in eval mode, where ``Dropout.p`` or a batch norm's
``momentum`` does nothing. A setting that differs changes how the model trains,
so the report names it.
"""

from __future__ import annotations

from typing import Any, cast

from tracebloc.convert.interfaces import CheckFinding, ComparedOutput, GeneratedPackage

#: Differences named in one finding; the rest are counted.
SHOWN = 5

_MISSING = object()


def _plain(value: Any) -> bool:
    if isinstance(value, (tuple, list)):
        return all(_plain(item) for item in cast("tuple[Any, ...] | list[Any]", value))
    return value is None or isinstance(value, (bool, int, float, str))


def differences(model: Any, original: Any, package: GeneratedPackage) -> list[CheckFinding]:
    """One passed finding naming each plain setting that differs at the same
    module path; none when every one agrees. With a fresh head, a value that is
    the use case's class count is the change that was asked for."""
    fresh = package.compared_output is ComparedOutput.BACKBONE
    classes = package.header.get("output_classes") if fresh else None
    modules = dict(model.named_modules())
    found: list[str] = []
    for path, theirs in original.named_modules():
        ours = modules.get(path)
        if ours is None:
            continue
        held = cast("dict[str, Any]", vars(ours))
        for name, value in cast("dict[str, Any]", vars(theirs)).items():
            if name.startswith("_") or name == "training" or not _plain(value):
                continue
            other = held.get(name, _MISSING)
            if other is _MISSING or not _plain(other) or other == value:
                continue
            if classes is not None and other == classes.value:
                continue
            where = f"{path}.{name}" if path else name
            found.append(f"{where} is {other!r}, the original's is {value!r}")
    if not found:
        return []
    more = f"; and {len(found) - SHOWN} more" if len(found) > SHOWN else ""
    detail = (
        "the converted model trains with other settings than the original: "
        + "; ".join(found[:SHOWN])
        + more
    )
    return [CheckFinding("settings", True, detail)]
