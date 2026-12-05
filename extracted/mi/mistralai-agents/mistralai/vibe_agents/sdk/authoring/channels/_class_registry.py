"""What inbounds and outbounds share as worker forms: a registry of their classes, their fields as JSON, default ids.

Private. A session stores each of its own inbounds and outbounds as a worker form, a class path and fields, and a
worker rebuilds it from its registry only, never by importing a path a request names. ``inbound.py`` and
``outbound.py`` each keep a ``ClassRegistry`` of their base class and give these helpers their own words.
"""

from __future__ import annotations

import hashlib
import inspect
import json
import types
from collections.abc import Callable, Mapping
from typing import Any, cast

from pydantic import BaseModel, ValidationError

from mistralai.vibe_agents.session_workflow.commands import JsonObject

from ..stateful import same_value

_registries: list[ClassRegistry[Any]] = []


class ClassRegistry[ModelT: BaseModel]:
    """The concrete classes of one base, by ``module:QualName`` or a built-in's public path, and the frozen copy a
    worker rebuilds from."""

    def __init__(self, noun: str) -> None:
        self.noun = noun
        """``"inbound"`` or ``"outbound"``, for messages."""
        self.classes: dict[str, type[ModelT]] = {}
        # Each registered class's own key: its public path for a built-in.
        self.paths: dict[type[ModelT], str] = {}
        # The copy lookups use: taken once the agent's code is imported, so every worker of a version answers the same.
        self.frozen: Mapping[str, type[ModelT]] | None = None
        _registries.append(self)

    def register(self, cls: type[ModelT]) -> None:
        # A class defined in a function, a parametrized generic, an abstract base or one without a type cannot be
        # rebuilt from a path on another worker.
        qualname = cls.__qualname__
        if inspect.isabstract(cls) or "[" in qualname or "<locals>" in qualname:
            return
        if not isinstance(getattr(cls, "type", None), str):
            return
        path = f"{cls.__module__}:{qualname}"
        # A class defined again under the same path, such as a module imported twice, replaces the first.
        self.classes[path] = cls
        self.paths[cls] = path

    def public_path[ClassT: type[BaseModel]](self, path: str) -> Callable[[ClassT], ClassT]:
        """Key a built-in by its public path instead of where it is defined."""

        def apply(cls: ClassT) -> ClassT:
            model_cls = cast("type[ModelT]", cls)
            own = self.paths.get(model_cls)
            if own is None:
                raise TypeError(f"{cls.__qualname__} is not a registered {self.noun} class")
            if self.classes.get(own) is model_cls:
                del self.classes[own]
            self.classes[path] = model_cls
            self.paths[model_cls] = path
            return cls

        return apply

    def freeze(self) -> None:
        self.frozen = types.MappingProxyType(dict(self.classes))

    def path_problem(self, cls: type[ModelT], *, frozen: bool = True) -> tuple[str | None, str | None]:
        """``(path, None)`` for a class ``rebuild`` builds again, else ``(None, what to do)``.

        With ``frozen=False``, against the classes imported by now only: what the next copy will hold.
        """
        path = self.paths.get(cls)
        if path is None or self.classes.get(path) is not cls:
            hint = (
                "it sets no type: give it a class attribute type = '...'"
                if not isinstance(getattr(cls, "type", None), str)
                else "define it at module level, in a module the agent's code imports"
            )
            return None, f"{self.noun.capitalize()} class {cls.__qualname__} cannot be a session's {self.noun}: {hint}."
        if frozen and self.frozen is not None and self.frozen.get(path) is not cls:
            return None, (
                f"{self.noun.capitalize()} class {cls.__qualname__} was imported or defined again after the agent's "
                "code was loaded: define it in a module the agent's code imports."
            )
        return path, None

    def lookup(self, path: str) -> type[ModelT] | None:
        """The class of ``path`` in the frozen copy, or None."""
        return None if self.frozen is None else self.frozen.get(path)


def freeze_all() -> None:
    """Freeze every registry: the inbound and the outbound classes imported so far."""
    for registry in _registries:
        registry.freeze()


def fields_json(model: BaseModel, noun: str) -> JsonObject:
    # Every field of the model as JSON: what a session stores, so that a later release changing a default leaves the
    # live inbounds and outbounds as they were added. A computed field is left out: it is not an argument of the class.
    if has_set(model.model_dump()):
        raise ValueError(
            f"{noun.capitalize()} {type(model).__qualname__} has a set in its fields, whose JSON order changes from "
            f"one process to the next, and with it the {noun}'s id: use a tuple or a list instead"
        )
    model_fields = type(model).model_fields
    return {name: value for name, value in model.model_dump(mode="json").items() if name in model_fields}


def hashed_fields(model: BaseModel, noun: str) -> JsonObject:
    # The fields a default id hashes: all but `id` and the top-level ones equal to their default, so that adding a
    # top-level field with a default keeps the ids. Nested values stay whole: a tagged union keeps its tag, and a field
    # added to a nested model changes the id.
    model_fields = type(model).model_fields
    return {
        name: value
        for name, value in fields_json(model, noun).items()
        if name != "id"
        and (
            (field := model_fields[name]).is_required()
            # `!=` first: a float field defaulting to the int `30` holds `30.0` once set, which `same_value` tells
            # apart.
            or (
                (current := getattr(model, name))
                != (default := field.get_default(call_default_factory=True, validated_data=dict(model)))
                and not same_value(current, default)
            )
        )
    }


def has_set(value: object) -> bool:
    if isinstance(value, set | frozenset):
        return True
    if isinstance(value, dict):
        return any(has_set(item) for item in value.values())
    if isinstance(value, list | tuple):
        return any(has_set(item) for item in value)
    return False


def hashed_id(type_: str, fields: JsonObject, max_length: int) -> str:
    """``type``, ``#`` and 8 hex characters of a SHA-256 of the type and ``fields``, as canonical JSON, the type cut so
    that the id is at most ``max_length`` characters."""
    canonical = json.dumps([type_, fields], sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    digest = hashlib.sha256(canonical.encode()).hexdigest()[:8]
    return f"{type_[: max_length - 9]}#{digest}"


def check_round_trip(model: BaseModel, stored_fields: JsonObject, noun: str) -> None:
    """Raise ``ValueError`` unless ``stored_fields``, read back from the JSON a session stores, build the same model
    again."""
    # Model by model: a model's `==` compares its private attributes too, such as a lock or a client, even one level
    # down, and a dump loses what the JSON form loses, such as a subclass in a field typed with its base. From the JSON
    # the session stores, which writes an infinite float as `null`.
    refused = ValueError(
        f"{noun.capitalize()} {type(model).__qualname__} does not build the same {noun} again from its fields as "
        f"JSON: give it fields whose JSON form validates back to the same value"
    )
    try:
        rebuilt = type(model).model_validate(stored_fields)
    except ValidationError as error:
        raise refused from error
    if not same_value(model, rebuilt):
        raise refused


__all__ = [
    "ClassRegistry",
    "check_round_trip",
    "fields_json",
    "freeze_all",
    "has_set",
    "hashed_fields",
    "hashed_id",
]
