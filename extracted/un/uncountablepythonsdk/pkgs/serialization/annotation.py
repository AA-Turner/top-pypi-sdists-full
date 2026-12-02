import dataclasses
import typing
from types import UnionType

T = typing.TypeVar("T")

# Domain of "types we serialize over". PEP 695 ``type X[T] = ...`` aliases
# produce ``typing.TypeAliasType`` instances, which are not ``type`` instances,
# so the serialization helpers must accept either form. ``pkgs/`` targets
# Python 3.11, so this is declared as a legacy generic alias rather than with
# ``type Name[T] = ...`` syntax.
SerialType: typing.TypeAlias = type[T] | typing.TypeAliasType | UnionType


@dataclasses.dataclass(kw_only=True, frozen=True, eq=True)
class SerialBase:
    named_type_path: str | None = None
    # Indicates this type is allowed in dynamic lookups, such as via a named_type_path
    # This isn't meant to be limting, but to catalog all the types where we need it
    is_dynamic_allowed: bool = False
    # Tracks if this data was provided as a decorator to the type.
    # This is used to track "proper types" which are appropriate
    # for serialization and/or dynamic discovery
    from_decorator: bool = False


def _unwrap_type_alias(parsed_type: SerialType[T]) -> object:
    """
    PEP 695 ``type X[T] = ...`` produces a ``typing.TypeAliasType`` whose
    metadata lives on ``__value__``. A subscripted form ``X[Concrete]`` is a
    generic alias whose ``__origin__`` is the ``TypeAliasType``. Walk through
    both wrappers so callers see the underlying ``Annotated[...]`` directly.
    """
    if isinstance(parsed_type, typing.TypeAliasType):
        return parsed_type.__value__
    origin = typing.get_origin(parsed_type)
    if isinstance(origin, typing.TypeAliasType):
        return origin.__value__
    return parsed_type


def get_serial_annotation(parsed_type: SerialType[T]) -> SerialBase | None:
    unwrapped = _unwrap_type_alias(parsed_type)
    if not hasattr(unwrapped, "__metadata__"):
        return None
    metadata = unwrapped.__metadata__
    if not isinstance(metadata, tuple) or len(metadata) != 1:
        return None
    serial = metadata[0]
    if not isinstance(serial, SerialBase):
        return None
    return serial


class SerialInspector(typing.Generic[T]):
    def __init__(
        self,
        parsed_type: SerialType[T],
        serial_base: SerialBase,
    ) -> None:
        self._parsed_type = parsed_type
        self._serial_base = serial_base

    @property
    def named_type_path(self) -> str | None:
        return self._serial_base.named_type_path

    @property
    def from_decorator(self) -> bool:
        return self._serial_base.from_decorator

    @property
    def is_field_proper(self) -> bool:
        return (
            self._serial_base.from_decorator
            and self._serial_base.named_type_path is not None
        )

    @property
    def is_dynamic_allowed(self) -> bool:
        return self._serial_base.is_dynamic_allowed


def unwrap_annotated(parsed_type: SerialType[T]) -> type[T]:
    """
    If the type is an annotated type then return the origin of it.
    Otherwise return the original type.

    Also unwraps ``TypeAliasType`` (PEP 695 ``type X[T] = ...``) so callers
    see the underlying type body without inspecting ``__value__`` themselves.
    """
    candidate = _unwrap_type_alias(parsed_type)
    if typing.get_origin(candidate) is typing.Annotated:
        return candidate.__origin__  # type:ignore[attr-defined, no-any-return]
    return candidate  # type:ignore[return-value]
