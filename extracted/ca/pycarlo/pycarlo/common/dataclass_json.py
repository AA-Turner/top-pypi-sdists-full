"""
JSON (de)serialization for dataclasses, without third-party dependencies.

This replaces the ``dataclasses-json`` package: every ``dataclasses-json`` release
requires ``marshmallow<4``, while Airflow 3.3+ constraints pin marshmallow 4, so depending on it
made pycarlo (and airflow-mcd) uninstallable there. The encode/decode logic is ported from
``dataclasses-json`` 0.6.7 (``core.py``, ``utils.py``, ``cfg.py`` and ``api.py``) so that
``to_dict``/``to_json``/``from_dict``/``from_json`` behave exactly as before, including:

- ``to_dict()`` keeps Enum (and other non-JSON) values; ``to_dict(encode_json=True)`` and
  ``to_json()`` encode them (Enum -> value, datetime -> timestamp, UUID/Decimal -> str).
- Per-field ``exclude``, ``encoder``, ``decoder`` and ``field_name`` options, stored in field
  metadata under the ``"dataclasses_json"`` key exactly like ``dataclasses_json.config``. Field
  metadata written by the real ``dataclasses_json.config`` is understood too, so downstream
  ``dataclasses-json`` classes that subclass or nest pycarlo classes keep working.
- ``from_dict`` ignores unknown keys, raises ``KeyError`` for a missing required key, falls back
  to field defaults, supports ``infer_missing``, coerces primitives, and decodes nested
  dataclasses, collections, ``Optional``/unions, Enums, ``datetime``, ``Decimal`` and ``UUID``.

Not supported (no pycarlo class or known downstream subclass uses them):

- ``schema()`` and anything else that needs marshmallow.
- Class-level configuration (``@dataclass_json(letter_case=..., undefined=...)``, i.e. the
  ``dataclass_json_config`` class attribute) is ignored; unknown keys are always ignored.
- ``dataclasses_json.cfg.global_config`` encoders/decoders.

Portions of this module are derived from dataclasses-json
(https://github.com/lidatong/dataclasses-json):

    MIT License

    Copyright (c) 2019 Charles Li and contributors

    Permission is hereby granted, free of charge, to any person obtaining a copy
    of this software and associated documentation files (the "Software"), to deal
    in the Software without restriction, including without limitation the rights
    to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
    copies of the Software, and to permit persons to whom the Software is
    furnished to do so, subject to the following conditions:

    The above copyright notice and this permission notice shall be included in all
    copies or substantial portions of the Software.

    THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
    IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
    FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
    AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
    LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
    OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
    SOFTWARE.
"""

import copy
import inspect
import json
import sys
import types
import warnings
from collections import Counter, namedtuple
from collections.abc import Collection as ABCCollection
from collections.abc import Mapping as ABCMapping
from collections.abc import MutableMapping, MutableSequence, MutableSet, Sequence, Set
from dataclasses import MISSING, fields, is_dataclass
from datetime import datetime, timezone
from decimal import Decimal
from enum import Enum
from types import MappingProxyType
from typing import (
    Any,
    Callable,
    Collection,
    Dict,
    Mapping,
    Optional,
    Tuple,
    Type,
    TypeVar,
    Union,
    cast,
    get_type_hints,
)
from uuid import UUID

__all__ = ["DataClassJsonMixin", "Json", "config"]

Json = Union[dict, list, str, int, float, bool, None]

A = TypeVar("A", bound="DataClassJsonMixin")
T = TypeVar("T")

# Field metadata key, shared with dataclasses-json so either library can read the other's options.
_METADATA_KEY = "dataclasses_json"

_FieldOverride = namedtuple("_FieldOverride", ["encoder", "decoder", "letter_case", "exclude"])

_COLLECTIONS_ABC_TYPE_TO_IMPLEMENTATION_TYPE: Mapping[Any, Any] = MappingProxyType(
    {
        ABCCollection: tuple,
        ABCMapping: dict,
        MutableMapping: dict,
        MutableSequence: list,
        MutableSet: set,
        Sequence: tuple,
        Set: frozenset,
    }
)


def config(
    metadata: Optional[dict] = None,
    *,
    encoder: Optional[Callable] = None,
    decoder: Optional[Callable] = None,
    letter_case: Optional[Callable[[str], str]] = None,
    field_name: Optional[str] = None,
    exclude: Optional[Callable[[Any], bool]] = None,
) -> Dict[str, dict]:
    """
    Builds ``dataclasses.field(metadata=...)`` for a field, in the same format as
    ``dataclasses_json.config``.

    :param encoder: converts the field value when serializing (runs in ``to_dict`` too).
    :param decoder: converts the raw value when deserializing.
    :param letter_case: function renaming the field's key.
    :param field_name: key to use instead of the field name.
    :param exclude: predicate on the value; when it returns True the key is omitted.
    """
    if metadata is None:
        metadata = {}

    lib_metadata = metadata.setdefault(_METADATA_KEY, {})

    if encoder is not None:
        lib_metadata["encoder"] = encoder

    if decoder is not None:
        lib_metadata["decoder"] = decoder

    if field_name is not None:
        if letter_case is not None:
            _letter_case = letter_case

            def override(_: str, _field_name: str = field_name) -> str:
                return _letter_case(_field_name)

        else:

            def override(_: str, _field_name: str = field_name) -> str:
                return _field_name

        letter_case = override

    if letter_case is not None:
        lib_metadata["letter_case"] = letter_case

    if exclude is not None:
        lib_metadata["exclude"] = exclude

    return metadata


class DataClassJsonMixin:
    """
    Adds ``to_dict``, ``to_json``, ``from_dict`` and ``from_json`` to a dataclass. Drop-in
    replacement for ``dataclasses_json.DataClassJsonMixin`` (without ``schema()``).

    Deliberately defines no other attributes: models use names such as ``schema``, ``fields``
    and ``type`` for their own fields.
    """

    def to_json(
        self,
        *,
        skipkeys: bool = False,
        ensure_ascii: bool = True,
        check_circular: bool = True,
        allow_nan: bool = True,
        indent: Optional[Union[int, str]] = None,
        separators: Optional[Tuple[str, str]] = None,
        default: Optional[Callable] = None,
        sort_keys: bool = False,
        **kw: Any,
    ) -> str:
        return json.dumps(
            self.to_dict(encode_json=False),
            cls=_ExtendedEncoder,
            skipkeys=skipkeys,
            ensure_ascii=ensure_ascii,
            check_circular=check_circular,
            allow_nan=allow_nan,
            indent=indent,
            separators=separators,
            default=default,
            sort_keys=sort_keys,
            **kw,
        )

    @classmethod
    def from_json(
        cls: Type[A],
        s: Union[str, bytes, bytearray],
        *,
        parse_float: Optional[Callable[[str], Any]] = None,
        parse_int: Optional[Callable[[str], Any]] = None,
        parse_constant: Optional[Callable[[str], Any]] = None,
        infer_missing: bool = False,
        **kw: Any,
    ) -> A:
        kvs = json.loads(
            s,
            parse_float=parse_float,
            parse_int=parse_int,
            parse_constant=parse_constant,
            **kw,
        )
        return cls.from_dict(kvs, infer_missing=infer_missing)

    @classmethod
    def from_dict(cls: Type[A], kvs: Json, *, infer_missing: bool = False) -> A:
        return _decode_dataclass(cls, kvs, infer_missing)

    def to_dict(self, encode_json: bool = False) -> Dict[str, Json]:
        return _asdict(self, encode_json=encode_json)


# --- encoding ----------------------------------------------------------------------------------


class _ExtendedEncoder(json.JSONEncoder):
    def default(self, o: Any) -> Json:
        result: Json
        if _isinstance_safe(o, Collection):
            if _isinstance_safe(o, Mapping):
                result = dict(o)
            else:
                result = list(o)
        elif _isinstance_safe(o, datetime):
            result = o.timestamp()
        elif _isinstance_safe(o, UUID):
            result = str(o)
        elif _isinstance_safe(o, Enum):
            result = o.value
        elif _isinstance_safe(o, Decimal):
            result = str(o)
        else:
            result = json.JSONEncoder.default(self, o)
        return result


def _user_overrides(cls: Any) -> Dict[str, _FieldOverride]:
    overrides = {}
    for field in fields(cls):
        field_config = field.metadata.get(_METADATA_KEY, {})
        overrides[field.name] = _FieldOverride(*map(field_config.get, _FieldOverride._fields))
    return overrides


def _encode_json_type(value: Any, default: Callable = _ExtendedEncoder().default) -> Any:
    if isinstance(value, Json.__args__):  # type: ignore
        if isinstance(value, list):
            return [_encode_json_type(i) for i in value]
        elif isinstance(value, dict):
            return {k: _encode_json_type(v) for k, v in value.items()}
        else:
            return value
    return default(value)


def _encode_overrides(
    kvs: Dict[str, Any], overrides: Dict[str, _FieldOverride], encode_json: bool = False
) -> Dict[str, Any]:
    override_kvs = {}
    for k, v in kvs.items():
        if k in overrides:
            exclude = overrides[k].exclude
            # If the exclude predicate returns true, the key should be excluded from encoding.
            if exclude and exclude(v):
                continue
            letter_case = overrides[k].letter_case
            original_key = k
            k = letter_case(k) if letter_case is not None else k
            if k in override_kvs:
                raise ValueError(
                    f"Multiple fields map to the same JSON key after letter case encoding: {k}"
                )

            encoder = overrides[original_key].encoder
            v = encoder(v) if encoder is not None else v

        if encode_json:
            v = _encode_json_type(v)
        override_kvs[k] = v
    return override_kvs


def _asdict(obj: Any, encode_json: bool = False) -> Any:
    """
    A re-implementation of ``asdict`` (based on the original in the ``dataclasses`` source) to
    support arbitrary Collection and Mapping types.
    """
    if is_dataclass(obj):
        result = []
        overrides = _user_overrides(obj)
        for field in fields(obj):
            if overrides[field.name].encoder:
                value = getattr(obj, field.name)
            else:
                value = _asdict(getattr(obj, field.name), encode_json=encode_json)
            result.append((field.name, value))

        return _encode_overrides(dict(result), overrides, encode_json=encode_json)
    elif isinstance(obj, Mapping):
        return dict(
            (_asdict(k, encode_json=encode_json), _asdict(v, encode_json=encode_json))
            for k, v in obj.items()
        )
    # enum.IntFlag and enum.Flag are collections in Python 3.11, thus the check against Enum.
    elif isinstance(obj, Collection) and not isinstance(obj, (str, bytes, Enum)):
        return list(_asdict(v, encode_json=encode_json) for v in obj)
    else:
        return copy.deepcopy(obj)


# --- decoding ----------------------------------------------------------------------------------


def _decode_letter_case_overrides(
    field_names: list, overrides: Dict[str, _FieldOverride]
) -> Dict[str, str]:
    """Maps renamed keys back to field names."""
    names = {}
    for field_name in field_names:
        field_override = overrides.get(field_name)
        if field_override is not None:
            letter_case = field_override.letter_case
            if letter_case is not None:
                names[letter_case(field_name)] = field_name
    return names


def _decode_dataclass(cls: Any, kvs: Any, infer_missing: bool) -> Any:
    if _isinstance_safe(kvs, cls):
        return kvs
    overrides = _user_overrides(cls)
    kvs = {} if kvs is None and infer_missing else kvs
    field_names = [field.name for field in fields(cls)]
    decode_names = _decode_letter_case_overrides(field_names, overrides)
    kvs = {decode_names.get(k, k): v for k, v in kvs.items()}
    missing_fields = {field for field in fields(cls) if field.name not in kvs}

    for field in missing_fields:
        if field.default is not MISSING:
            kvs[field.name] = field.default
        elif field.default_factory is not MISSING:
            kvs[field.name] = field.default_factory()
        elif infer_missing:
            kvs[field.name] = None

    init_kwargs = {}
    types_ = get_type_hints(cls)
    for field in fields(cls):
        # Fields with init=False are not constructor arguments.
        if not field.init:
            continue

        field_value = kvs[field.name]
        field_type = types_[field.name]
        if field_value is None:
            if not _is_optional(field_type):
                warning = (
                    f"value of non-optional type {field.name} detected when decoding {cls.__name__}"
                )
                if infer_missing:
                    warnings.warn(
                        f"Missing {warning} and was defaulted to None by infer_missing=True. "
                        f"Set infer_missing=False (the default) to prevent this behavior.",
                        RuntimeWarning,
                    )
                else:
                    warnings.warn(f"'NoneType' object {warning}.", RuntimeWarning)
            init_kwargs[field.name] = field_value
            continue

        while True:
            if not _is_new_type(field_type):
                break

            field_type = field_type.__supertype__

        if field.name in overrides and overrides[field.name].decoder is not None:
            if field_type is type(field_value):
                init_kwargs[field.name] = field_value
            else:
                init_kwargs[field.name] = overrides[field.name].decoder(field_value)
        elif is_dataclass(field_type):
            if is_dataclass(field_value):
                value = field_value
            else:
                value = _decode_dataclass(field_type, field_value, infer_missing)
            init_kwargs[field.name] = value
        elif _is_supported_generic(field_type) and field_type is not str:
            init_kwargs[field.name] = _decode_generic(field_type, field_value, infer_missing)
        else:
            init_kwargs[field.name] = _support_extended_types(field_type, field_value)

    return cls(**init_kwargs)


def _decode_type(type_: Any, value: Any, infer_missing: bool) -> Any:
    if _is_supported_generic(type_):
        return _decode_generic(type_, value, infer_missing)
    if is_dataclass(type_) or is_dataclass(value):
        return _decode_dataclass(type_, value, infer_missing)
    return _support_extended_types(type_, value)


def _support_extended_types(field_type: Any, field_value: Any) -> Any:
    if _issubclass_safe(field_type, datetime):
        if isinstance(field_value, datetime):
            res = field_value
        else:
            tz = datetime.now(timezone.utc).astimezone().tzinfo
            res = datetime.fromtimestamp(field_value, tz=tz)
    elif _issubclass_safe(field_type, Decimal):
        res = field_value if isinstance(field_value, Decimal) else Decimal(field_value)
    elif _issubclass_safe(field_type, UUID):
        res = field_value if isinstance(field_value, UUID) else UUID(field_value)
    elif _issubclass_safe(field_type, (int, float, str, bool)):
        res = field_value if isinstance(field_value, field_type) else field_type(field_value)
    else:
        res = field_value
    return res


def _is_supported_generic(type_: Any) -> bool:
    if type_ is _NO_ARGS:
        return False
    not_str = not _issubclass_safe(type_, str)
    is_enum = _issubclass_safe(type_, Enum)
    is_generic_dataclass = _is_generic_dataclass(type_)
    return (
        (not_str and _is_collection(type_))
        or _is_optional(type_)
        or _is_union_type(type_)
        or is_enum
        or is_generic_dataclass
    )


def _decode_generic(type_: Any, value: Any, infer_missing: bool) -> Any:
    if value is None:
        res = value
    elif _issubclass_safe(type_, Enum):
        # Convert to an Enum using the type as a constructor. Assumes a direct match is found.
        res = type_(value)
    elif _is_collection(type_):
        if _is_mapping(type_) and not _is_counter(type_):
            k_type, v_type = _get_type_args(type_, (Any, Any))
            # a mapping type has `.keys()` and `.values()` (see collections.abc)
            ks = _decode_dict_keys(k_type, value.keys(), infer_missing)
            vs = _decode_items(v_type, value.values(), infer_missing)
            xs = zip(ks, vs)
        elif _is_tuple(type_):
            types__ = _get_type_args(type_)
            if Ellipsis in types__:
                xs = _decode_items(types__[0], value, infer_missing)
            else:
                xs = _decode_items(_get_type_args(type_) or _NO_ARGS, value, infer_missing)
        elif _is_counter(type_):
            xs = dict(
                zip(
                    _decode_items(_get_type_arg_param(type_, 0), value.keys(), infer_missing),
                    value.values(),
                )
            )
        else:
            xs = _decode_items(_get_type_arg_param(type_, 0), value, infer_missing)

        collection_type = _resolve_collection_type_to_decode_to(type_)
        res = collection_type(xs)
    elif _is_generic_dataclass(type_):
        origin = _get_type_origin(type_)
        res = _decode_dataclass(origin, value, infer_missing)
    else:  # Optional or Union
        _args = _get_type_args(type_)
        if _args is _NO_ARGS:
            # Any, just accept
            res = value
        elif _is_optional(type_) and len(_args) == 2:  # Optional
            type_arg = _get_type_arg_param(type_, 0)
            res = _decode_type(type_arg, value, infer_missing)
        else:  # Union (already decoded or try to decode a dataclass)
            type_options = _get_type_args(type_)
            res = value  # assume already decoded
            if type(value) is dict and dict not in type_options:
                for type_option in type_options:
                    if is_dataclass(type_option):
                        try:
                            res = _decode_dataclass(type_option, value, infer_missing)
                            break
                        except (KeyError, ValueError, AttributeError):
                            continue
                if res == value:
                    warnings.warn(
                        f"Failed to decode {value} Union dataclasses."
                        f"Expected Union to include a matching dataclass and it didn't."
                    )
    return res


def _decode_dict_keys(key_type: Any, xs: Any, infer_missing: bool) -> Any:
    """
    JSON object keys are strs, so they need decoding back into the annotated key type.
    """
    decode_function = key_type
    # Unbound dicts can report a TypeVar ('KT') as their key type.
    if key_type is None or key_type == Any or isinstance(key_type, TypeVar):
        decode_function = key_type = lambda x: x  # noqa: E731
    # A dict with tuple keys, e.g. Dict[Tuple[int], int]: decode keys with tuple().
    elif _get_type_origin(key_type) in {tuple, Tuple}:
        decode_function = tuple

    return map(decode_function, _decode_items(key_type, xs, infer_missing))


def _decode_items(type_args: Any, xs: Any, infer_missing: bool) -> Any:
    """
    Decodes the items of a collection. The annotated type is used when it is a generic; when it
    is a TypeVar, the value's own type decides (hence the ``is_dataclass(value)`` check in
    ``_decode_type``).
    """

    def handle_pep0673(pre_0673_hint: str) -> Any:
        for module in sys.modules.values():
            if hasattr(module, type_args):
                maybe_resolved = getattr(module, type_args)
                warnings.warn(
                    f"Assuming hint {pre_0673_hint} resolves to {maybe_resolved} "
                    "This is not necessarily the value that is in-scope."
                )
                return maybe_resolved

        warnings.warn(
            f"Could not resolve self-reference for type {pre_0673_hint}, "
            f"decoded type might be incorrect or decode might fail altogether."
        )
        return pre_0673_hint

    # Before https://peps.python.org/pep-0673 (3.11+) self-type hints are simply strings
    if sys.version_info.minor < 11 and type_args is not type and type(type_args) is str:
        type_args = handle_pep0673(type_args)
    type_args = cast(Any, type_args)  # pyright narrows the `is not type` check above too far

    if _isinstance_safe(type_args, Collection) and not _issubclass_safe(type_args, Enum):
        if len(type_args) == len(xs):
            return list(
                _decode_type(type_arg, x, infer_missing) for type_arg, x in zip(type_args, xs)
            )
        else:
            raise TypeError(
                f"Number of types specified in the collection type {str(type_args)} "
                f"does not match number of elements in the collection. In case you are working "
                f"with tuples take a look at this document "
                f"docs.python.org/3/library/typing.html#annotating-tuples."
            )
    return list(_decode_type(type_args, x, infer_missing) for x in xs)


def _resolve_collection_type_to_decode_to(type_: Any) -> Any:
    # Get the constructor if using the corresponding generic type in `typing`, otherwise fall
    # back to constructing using type_ itself.
    try:
        collection_type = type_.__origin__
    except (TypeError, AttributeError):
        collection_type = type_

    # Map an abstract collection to a concrete implementation.
    return _COLLECTIONS_ABC_TYPE_TO_IMPLEMENTATION_TYPE.get(collection_type, collection_type)


# --- typing helpers ----------------------------------------------------------------------------


class _NoArgs:
    def __bool__(self) -> bool:
        return False

    def __len__(self) -> int:
        return 0

    def __iter__(self) -> "_NoArgs":
        return self

    def __next__(self) -> Any:
        raise StopIteration


_NO_ARGS = _NoArgs()
_NO_TYPE_ORIGIN = object()


def _get_type_origin(type_: Any) -> Any:
    try:
        origin = type_.__origin__
    except AttributeError:
        # For some types, __origin__ exists but is set to None.
        origin = _NO_TYPE_ORIGIN

    if origin is _NO_TYPE_ORIGIN:
        origin = type_
    return origin


def _hasargs(type_: Any, *args: Any) -> bool:
    try:
        res = all(arg in type_.__args__ for arg in args)
    except AttributeError:
        return False
    except TypeError:
        if type_.__args__ is None:
            return False
        else:
            raise
    else:
        return res


def _get_type_args(tp: Any, default: Any = _NO_ARGS) -> Any:
    if hasattr(tp, "__args__"):
        if tp.__args__ is not None:
            return tp.__args__
    return default


def _get_type_arg_param(tp: Any, index: int) -> Any:
    _args = _get_type_args(tp)
    if _args is not _NO_ARGS:
        try:
            return cast(Tuple[Type, ...], _args)[index]
        except (TypeError, IndexError, NotImplementedError):
            pass

    return _NO_ARGS


def _isinstance_safe(o: Any, t: Any) -> bool:
    try:
        result = isinstance(o, t)
    except Exception:
        return False
    else:
        return result


def _issubclass_safe(cls: Any, classinfo: Any) -> bool:
    try:
        return issubclass(cls, classinfo)
    except Exception:
        return _is_new_type_subclass_safe(cls, classinfo) if _is_new_type(cls) else False


def _is_new_type_subclass_safe(cls: Any, classinfo: Any) -> bool:
    super_type = getattr(cls, "__supertype__", None)

    if super_type:
        return _is_new_type_subclass_safe(super_type, classinfo)

    try:
        return issubclass(cls, classinfo)
    except Exception:
        return False


def _is_new_type(type_: Any) -> bool:
    # Kept exactly as in dataclasses-json 0.6.7: since Python 3.10 typing.NewType returns an
    # object rather than a function, so NewType fields are not unwrapped there either.
    return inspect.isfunction(type_) and hasattr(type_, "__supertype__")


# `X | Y` annotations (Python 3.10+, which is pycarlo's minimum). Looked up dynamically because
# pyright here may assume an older Python version.
_UNION_TYPE: Any = getattr(types, "UnionType")


def _is_union_type(type_: Any) -> bool:
    # Replaces typing_inspect.is_union_type (a dataclasses-json dependency).
    return (
        type_ is Union
        or getattr(type_, "__origin__", None) is Union
        or isinstance(type_, _UNION_TYPE)
    )


def _is_optional(type_: Any) -> bool:
    return _issubclass_safe(type_, Optional) or _hasargs(type_, type(None)) or type_ is Any


def _is_counter(type_: Any) -> bool:
    return _issubclass_safe(_get_type_origin(type_), Counter)


def _is_mapping(type_: Any) -> bool:
    return _issubclass_safe(_get_type_origin(type_), Mapping)


def _is_collection(type_: Any) -> bool:
    return _issubclass_safe(_get_type_origin(type_), Collection)


def _is_tuple(type_: Any) -> bool:
    return _issubclass_safe(_get_type_origin(type_), Tuple)


def _is_generic_dataclass(type_: Any) -> bool:
    return is_dataclass(_get_type_origin(type_))
