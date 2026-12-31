"""Each constructor argument's value, and a note for every one that may not be
the value the peer built the model with.

A live object's own record comes first, then :class:`Sources`, then the
constructor's default. A repo file replaces a default only when the code reads
that file, and never silently: a key is matched by its name alone, and the
output check builds the original with the same value, so it cannot tell.
"""

from __future__ import annotations

import ast
from collections.abc import Mapping
from dataclasses import dataclass, field

from tracebloc.convert.interfaces import Provenance, SourcedValue, ValueSource
from tracebloc.convert.owncode.arguments import Parameter, Sources, default_value


@dataclass
class ConstructorValues:
    values: dict[str, SourcedValue] = field(default_factory=dict[str, SourcedValue])
    defaults: dict[str, SourcedValue] = field(default_factory=dict[str, SourcedValue])
    notes: list[str] = field(default_factory=list[str])


def constructor_values(
    params: list[Parameter],
    sources: Sources,
    class_name: str,
    class_count: str | None,
    known: Mapping[str, SourcedValue] | None = None,
) -> ConstructorValues:
    """``known`` is a live object's own record, ``None`` for a repo.

    The class count is set by the use case and checked against the weights, so
    a config gives it whether or not the code reads that config.
    """
    found = ConstructorValues()
    for param in params:
        recorded = (known or {}).get(param.name)
        if recorded is not None:
            found.values[param.name] = recorded
            continue
        has_default, default = default_value(param)
        if param.default is None or param.name == class_count:
            value = sources.first([param.name])
        else:
            value, unread = sources.replacing(param.name)
            used = value.value if value is not None else default
            shown = ast.unparse(param.default)
            for passed in unread:
                if (value is None and not has_default) or passed.value != used:
                    found.notes.append(
                        f"{passed.provenance.detail} has `{param.name}: {passed.value!r}`, "
                        f"which is not used because no code reads that file: {class_name} "
                        + (f"keeps its default {shown}" if value is None else f"gets {used!r}")
                        + f"; to use it, put `{param.name}` in hparams.yaml"
                    )
            if (
                known is None  # a live object's are noted by :func:`unrecorded`
                and value is not None
                and value.provenance.source is not ValueSource.MODEL
                and not (has_default and value.value == default)
            ):
                found.notes.append(
                    f"{class_name}'s `{param.name}` is {value.value!r} from "
                    f"{value.provenance.detail}, not the constructor's default {shown}"
                )
        if value is not None:
            found.values[param.name] = value
        elif has_default:
            found.defaults[param.name] = SourcedValue(
                default, Provenance(ValueSource.DEFAULT, f"{class_name}.__init__")
            )
    return found


def unrecorded(
    params: list[Parameter],
    known: Mapping[str, SourcedValue],
    values: Mapping[str, SourcedValue],
    class_count: str | None,
) -> list[str]:
    """A note for each argument a live object does not store, so its value is not
    the object's own. The class count is the use case's, so it is never one."""
    notes: list[str] = []
    for param in params:
        if param.name in known or param.name == class_count:
            continue
        value = values.get(param.name)
        if value is not None:
            used = f"{value.value!r} from {value.provenance.detail}"
        elif param.default is not None:
            used = f"the default {ast.unparse(param.default)}"
        else:
            continue  # required and found nowhere: refused when the call is built
        notes.append(
            f"the object does not store `{param.name}`, so {used} is used: if you "
            f"built it with another value, set `self.{param.name} = {param.name}` in "
            "__init__ and upload it again"
        )
    return notes
