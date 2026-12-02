"""A deployment's LM settings: the overrides a deploy asks for, and the settings serve resolves.

:class:`LMOverrides` is what a deploy asks for over the program's own LM. The deploy sends it
as ``lm_overrides``, and serve records it as the deployment's ``deploy`` overlay. The program's
own LM still travels as ``lm``, the settings the SDK reads from it, so the deployment keeps
both what the code states and what the caller asked for over it.

:class:`LMSettings` is the deployment GET's ``lm_settings``: what serve resolves for each LM
binding, per key, and the stored record of every layer that stated a value.

This module imports only the standard library.
"""

from __future__ import annotations

import dataclasses
import difflib
import math
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from typing import Any, ClassVar, Literal, TypeAlias, cast, get_args

#: A setting's value: a JSON scalar, as the provider takes it.
LMValue: TypeAlias = str | int | float | bool

#: Who wrote an overlay: a deploy's overrides, a redeploy, an optimization run's config, or a
#: continuation's model choice.
LMOrigin: TypeAlias = Literal["deploy", "derive", "optimization", "sweep"]

#: The layer a resolved value came from: a source reader (the SDK at deploy, or the kernel's
#: inspection of the bundle) or an overlay's origin.
LMLayer: TypeAlias = Literal["sdk", "kernel", "deploy", "derive", "optimization", "sweep"]

#: The binding name of the program's own LM.
DEFAULT_LM = "default-lm"

_ORIGINS: frozenset[str] = frozenset(get_args(LMOrigin))
_LAYERS: frozenset[str] = frozenset(get_args(LMLayer))


class LMSettingsError(ValueError):
    """A deployment's ``lm_settings`` answer does not have the shape the wire contract gives it."""


@dataclass(frozen=True)
class LMOverrides:
    """The LM settings a deploy asks for over the program's own LM.

    Each field is one setting, named as DSPy and the provider take it, and left as ``None``
    keeps the program's value. ``model`` replaces the program's model: the deployment's
    provider key is resolved for it, and its runs call it. The rest are the sampling
    parameters the platform applies::

        client.deploy_program(program, lm_overrides=cmpnd.LMOverrides(reasoning_effort="high", temperature=0.2))

    The deployment records the overrides as its ``deploy`` layer, and they win over the
    program's own values key by key. ``cmpnd deploy --lm-override KEY=VALUE`` builds the
    same value. A setting cannot be removed yet: leave it out to keep the program's value.
    """

    model: str | None = None
    temperature: float | None = None
    max_tokens: int | None = None
    max_completion_tokens: int | None = None
    top_p: float | None = None
    top_k: int | None = None
    n: int | None = None
    stop: str | None = None
    presence_penalty: float | None = None
    frequency_penalty: float | None = None
    seed: int | None = None
    logprobs: bool | None = None
    top_logprobs: int | None = None
    reasoning_effort: str | None = None
    parallel_tool_calls: bool | None = None

    #: The type each key's value takes. A float key also takes an int.
    KEY_TYPES: ClassVar[Mapping[str, type[LMValue]]] = {
        "model": str,
        "temperature": float,
        "max_tokens": int,
        "max_completion_tokens": int,
        "top_p": float,
        "top_k": int,
        "n": int,
        "stop": str,
        "presence_penalty": float,
        "frequency_penalty": float,
        "seed": int,
        "logprobs": bool,
        "top_logprobs": int,
        "reasoning_effort": str,
        "parallel_tool_calls": bool,
    }

    def __post_init__(self) -> None:
        for name, kind in self.KEY_TYPES.items():
            value: object = getattr(self, name)
            if value is not None:
                _check_value(name, kind, value)

    def to_wire(self) -> dict[str, LMValue]:
        """The deploy body's ``lm_overrides``: every key set, and no other."""
        return {
            f.name: value
            for f in dataclasses.fields(self)
            if (value := cast(LMValue | None, getattr(self, f.name))) is not None
        }

    def __bool__(self) -> bool:
        return bool(self.to_wire())

    @classmethod
    def from_assignments(cls, assignments: Iterable[str]) -> LMOverrides:
        """Build overrides from ``KEY=VALUE`` texts, as ``cmpnd deploy --lm-override`` takes them.

        Each value parses as its key's type: a number for ``temperature``, an integer for
        ``max_tokens``, ``true`` or ``false`` for ``logprobs``, and the text verbatim for a
        string key such as ``reasoning_effort``, ``stop`` or ``model``. A key that is not an
        LM setting is refused, naming the nearest one, and so is a key given twice.
        """
        values: dict[str, LMValue] = {}
        for text in assignments:
            key, sep, raw = text.partition("=")
            if not sep or not key:
                raise ValueError(f"{text!r} is not KEY=VALUE, as in reasoning_effort=high or temperature=0.2")
            kind = cls.KEY_TYPES.get(key)
            if kind is None:
                raise ValueError(_unknown_key_message(key))
            if key in values:
                raise ValueError(f"{key} is given more than once. Give each setting one value")
            values[key] = _parse_value(key, kind, raw)
        return cls(**cast(dict[str, Any], values))


def _unknown_key_message(key: str) -> str:
    known = sorted(LMOverrides.KEY_TYPES)
    nearest = difflib.get_close_matches(key, known, n=1)
    hint = f" Did you mean {nearest[0]}?" if nearest else ""
    return f"{key!r} is not an LM setting the platform applies.{hint} The settings are: {', '.join(known)}"


def _check_value(key: str, kind: type[LMValue], value: object) -> None:
    if kind is bool:
        if not isinstance(value, bool):
            raise TypeError(f"{key} must be true or false (got {value!r})")
    elif kind is int:
        if isinstance(value, bool) or not isinstance(value, int):
            raise TypeError(f"{key} must be an integer (got {value!r})")
    elif kind is float:
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise TypeError(f"{key} must be a number (got {value!r})")
        if not math.isfinite(value):
            raise ValueError(f"{key} must be a finite number (got {value!r})")
    else:
        if not isinstance(value, str):
            raise TypeError(f"{key} must be a string (got {value!r})")
        # A stop sequence may be whitespace, such as a newline. Every other string
        # setting names something, so a blank one is a mistake.
        blank = value == "" if key == "stop" else not value.strip()
        if blank:
            raise ValueError(f"{key} must not be empty. Leave it out to keep the program's value")


def _parse_value(key: str, kind: type[LMValue], raw: str) -> LMValue:
    if kind is bool:
        if raw in ("true", "false"):
            return raw == "true"
        raise ValueError(f"{key} takes true or false (got {raw!r})")
    if kind is int:
        try:
            return int(raw)
        except ValueError:
            raise ValueError(f"{key} takes an integer (got {raw!r})") from None
    if kind is float:
        try:
            number = float(raw)
        except ValueError:
            number = math.nan
        if not math.isfinite(number):
            raise ValueError(f"{key} takes a number (got {raw!r})")
        return int(raw) if raw.lstrip("+-").isdigit() else number
    return raw


# -- reading lm_settings ---------------------------------------------------------------


@dataclass(frozen=True)
class SetTo:
    """A layer set the key to ``value``."""

    value: LMValue
    #: The layer the value came from, the wire's ``from``.
    layer: LMLayer
    #: True when the value came from storage that never recorded who wrote it.
    unattributed: bool = False


@dataclass(frozen=True)
class Unset:
    """An overlay removed the key, so the provider's default applies."""

    layer: LMLayer
    unattributed: bool = False


@dataclass(frozen=True)
class Unknown:
    """Only the kernel's inspection spoke about the key, and it could not read the value.

    The program's live LM supplies the value when it runs.
    """

    layer: LMLayer


@dataclass(frozen=True)
class ProviderDefault:
    """No layer said anything about the key: the provider's default applies."""


#: One key's resolved setting.
LMSettingEntry: TypeAlias = SetTo | Unset | Unknown | ProviderDefault


@dataclass(frozen=True)
class EffectiveLMSettings:
    """One binding's settings as serve resolves and sends them.

    ``entries`` maps each setting key some layer mentioned to its entry. Indexing by any other
    key answers :class:`ProviderDefault`. A key this SDK does not know, which a newer platform
    applies, decodes like any other.
    """

    entries: Mapping[str, LMSettingEntry] = field(default_factory=dict)

    def __getitem__(self, key: str) -> LMSettingEntry:
        return self.entries.get(key, ProviderDefault())

    @property
    def model(self) -> str | None:
        """The model the binding runs, or None when no layer states one."""
        entry = self["model"]
        return entry.value if isinstance(entry, SetTo) and isinstance(entry.value, str) else None


@dataclass(frozen=True)
class SDKSource:
    """What the SDK read from the program's live LM at deploy."""

    values: Mapping[str, LMValue] = field(default_factory=dict)


@dataclass(frozen=True)
class KernelSource:
    """What the kernel's inspection read from the deployed bundle, and what it could not read."""

    values: Mapping[str, LMValue]
    unknown: tuple[str, ...]
    #: The digests of the program source and the kernel that inspected it.
    source_digest: str
    kernel_digest: str


@dataclass(frozen=True)
class Overlay:
    """What one API caller asked for over the program's source, in the order it applies."""

    origin: LMOrigin
    values: Mapping[str, LMValue] = field(default_factory=dict)
    unset: tuple[str, ...] = ()
    #: False only for values carried over from storage that never recorded who wrote them.
    attributed: bool = True


@dataclass(frozen=True)
class BindingRecord:
    """One binding's layers: its two source readers, each None until it reported, and its overlays."""

    sdk: SDKSource | None = None
    kernel: KernelSource | None = None
    overlays: tuple[Overlay, ...] = ()


@dataclass(frozen=True)
class LMSettingsRecord:
    """The deployment's stored LM settings record, version 1: each binding's layers by binding name."""

    bindings: Mapping[str, BindingRecord] = field(default_factory=dict)

    VERSION: ClassVar[int] = 1


@dataclass(frozen=True)
class LMSettings:
    """A deployment's LM settings, as ``GET /api/v1/deployments/{id}`` answers ``lm_settings``.

    ``effective`` maps each binding name to what serve resolves and sends for it. ``record``
    holds the layers it resolved from, or None when the answer's record has a version this SDK
    does not read.
    """

    effective: Mapping[str, EffectiveLMSettings]
    record: LMSettingsRecord | None

    def binding(self, name: str = DEFAULT_LM) -> EffectiveLMSettings:
        """The resolved settings of binding ``name``, the program's own LM by default.

        A binding the answer lacks resolves every key to the provider's default.
        """
        return self.effective.get(name, EffectiveLMSettings())

    @classmethod
    def from_wire(cls, value: object) -> LMSettings:
        """Decode the GET's ``lm_settings``. Fields a newer platform adds are ignored.

        Raises :class:`LMSettingsError` for an answer that breaks the wire contract.
        """
        answer = _object(value, "lm_settings")
        effective_wire = _object(answer.get("effective", {}), "lm_settings.effective")
        effective = {
            name: EffectiveLMSettings(
                entries={
                    key: _entry(entry, f"{name}.{key}")
                    for key, entry in _object(entries, f"lm_settings.effective.{name}").items()
                }
            )
            for name, entries in effective_wire.items()
        }
        return cls(effective=effective, record=_record(answer.get("record")))


def _object(value: object, path: str) -> dict[str, object]:
    if not isinstance(value, dict):
        raise LMSettingsError(f"{path} must be an object")
    return cast(dict[str, object], value)


def _scalar(value: object, path: str) -> LMValue:
    if isinstance(value, (str, bool, int, float)):
        return value
    raise LMSettingsError(f"{path} must be a number, a string or a boolean")


def _values(value: object, path: str) -> dict[str, LMValue]:
    return {key: _scalar(v, f"{path}.{key}") for key, v in _object(value if value is not None else {}, path).items()}


def _keys(value: object, path: str) -> tuple[str, ...]:
    if value is None:
        return ()
    if not isinstance(value, list) or not all(isinstance(key, str) for key in cast(list[object], value)):
        raise LMSettingsError(f"{path} must be a list of setting keys")
    return tuple(cast(list[str], value))


def _layer(value: object, path: str) -> LMLayer:
    if not isinstance(value, str) or value not in _LAYERS:
        raise LMSettingsError(f"{path}.from {value!r} is not a layer: one of {', '.join(sorted(_LAYERS))}")
    return cast(LMLayer, value)


def _entry(value: object, path: str) -> LMSettingEntry:
    wire = _object(value, f"lm_settings.effective.{path}")
    unattributed = wire.get("unattributed") is True
    if "value" in wire:
        return SetTo(
            value=_scalar(wire["value"], f"{path}.value"),
            layer=_layer(wire.get("from"), path),
            unattributed=unattributed,
        )
    if wire.get("unset") is True:
        return Unset(layer=_layer(wire.get("from"), path), unattributed=unattributed)
    if wire.get("unknown") is True:
        return Unknown(layer=_layer(wire.get("from"), path))
    if wire.get("provider_default") is True:
        return ProviderDefault()
    raise LMSettingsError(f"{path} must hold one of value, unset, unknown or provider_default")


def _record(value: object) -> LMSettingsRecord | None:
    if value is None:
        return None
    wire = _object(value, "lm_settings.record")
    if wire.get("version") != LMSettingsRecord.VERSION:
        return None
    bindings: dict[str, BindingRecord] = {}
    for name, binding in _object(wire.get("bindings", {}), "lm_settings.record.bindings").items():
        path = f"lm_settings.record.bindings.{name}"
        b = _object(binding, path)
        source = _object(b.get("source", {}), f"{path}.source")
        sdk = None
        if source.get("sdk") is not None:
            sdk = SDKSource(
                values=_values(_object(source["sdk"], f"{path}.source.sdk").get("set"), f"{path}.source.sdk.set")
            )
        kernel = None
        if source.get("kernel") is not None:
            k = _object(source["kernel"], f"{path}.source.kernel")
            inspected = _object(k.get("inspected"), f"{path}.source.kernel.inspected")
            kernel = KernelSource(
                values=_values(k.get("set"), f"{path}.source.kernel.set"),
                unknown=_keys(k.get("unknown"), f"{path}.source.kernel.unknown"),
                source_digest=str(inspected.get("source_digest", "")),
                kernel_digest=str(inspected.get("kernel_digest", "")),
            )
        overlays_wire = b.get("overlays") or []
        if not isinstance(overlays_wire, list):
            raise LMSettingsError(f"{path}.overlays must be a list")
        overlays: list[Overlay] = []
        for i, item in enumerate(cast(list[object], overlays_wire)):
            o = _object(item, f"{path}.overlays[{i}]")
            origin = o.get("origin")
            if not isinstance(origin, str) or origin not in _ORIGINS:
                raise LMSettingsError(f"{path}.overlays[{i}].origin {origin!r} is not an origin")
            overlays.append(
                Overlay(
                    origin=cast(LMOrigin, origin),
                    values=_values(o.get("set"), f"{path}.overlays[{i}].set"),
                    unset=_keys(o.get("unset"), f"{path}.overlays[{i}].unset"),
                    attributed=o.get("attributed") is not False,
                )
            )
        bindings[name] = BindingRecord(sdk=sdk, kernel=kernel, overlays=tuple(overlays))
    return LMSettingsRecord(bindings=bindings)
