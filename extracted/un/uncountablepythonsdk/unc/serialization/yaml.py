from collections.abc import Iterable
from decimal import Decimal
from enum import StrEnum
from typing import TYPE_CHECKING, Any

import yaml

if TYPE_CHECKING:
    from _typeshed import SupportsRead as SupportsReadT, SupportsWrite as SupportsWriteT

    SupportsRead = SupportsReadT[Any]
    SupportsWrite = SupportsWriteT[Any]
else:
    SupportsRead = object
    SupportsWrite = object


def _decimal_constructor(loader, node):  # type: ignore[no-untyped-def]
    value = loader.construct_scalar(node)
    return Decimal(value)


# A semi-acceptable patch to force a number to be parsed as a decimal, since pyyaml
# parses them as lossy floats otherwise. Though a bit ugly, at least this way we have
# support for decimal constants
yaml.SafeLoader.add_constructor("!decimal", _decimal_constructor)
yaml.CSafeLoader.add_constructor("!decimal", _decimal_constructor)


class YAMLError(Exception):
    pass


def _represent_str_enum(
    dumper: yaml.representer.SafeRepresenter, value: StrEnum
) -> yaml.ScalarNode:
    return dumper.represent_str(value.value)


def _represent_decimal(
    dumper: yaml.representer.SafeRepresenter, value: Decimal
) -> yaml.ScalarNode:
    return dumper.represent_str(str(value))


class _StorageFormatDumper(yaml.Dumper):
    pass


class _StorageFormatSafeDumper(yaml.SafeDumper):
    pass


class _StorageFormatLibyamlSafeDumper(yaml.CSafeDumper):
    pass


def _add_storage_safe_representers(
    *, dumper: type[yaml.representer.SafeRepresenter]
) -> None:
    dumper.add_multi_representer(StrEnum, _represent_str_enum)
    dumper.add_representer(Decimal, _represent_decimal)


_StorageFormatDumper.add_multi_representer(StrEnum, _represent_str_enum)
_add_storage_safe_representers(dumper=_StorageFormatSafeDumper)
_add_storage_safe_representers(dumper=_StorageFormatLibyamlSafeDumper)


def dumps(obj: Any, sort_keys: bool = False) -> str:
    return yaml.dump(obj, Dumper=_StorageFormatDumper, sort_keys=sort_keys)


def dump(
    obj: Any, f: SupportsWrite, sort_keys: bool = False, *, allow_unicode: bool = False
) -> None:
    yaml.dump(
        obj,
        f,
        Dumper=_StorageFormatDumper,
        sort_keys=sort_keys,
        allow_unicode=allow_unicode,
    )


def safe_load(src: str | bytes | SupportsRead) -> Any:
    try:
        return yaml.load(src, Loader=yaml.CSafeLoader)
    except yaml.YAMLError as e:
        raise YAMLError(str(e)) from e


def safe_load_all(src: str | bytes | SupportsRead) -> list[object]:
    return list(yaml.load_all(src, Loader=yaml.CSafeLoader))


def safe_dump_all(documents: Iterable[object], sort_keys: bool = False) -> str:
    return yaml.dump_all(
        documents, Dumper=_StorageFormatSafeDumper, sort_keys=sort_keys
    )


def safe_dump(
    obj: Any,
    sort_keys: bool = False,
    indent: int | None = None,
    width: int | None = None,
    *,
    allow_unicode: bool = False,
) -> str:
    return yaml.dump(
        obj,
        Dumper=_StorageFormatSafeDumper,
        sort_keys=sort_keys,
        indent=indent,
        width=width,
        allow_unicode=allow_unicode,
    )


def libyaml_safe_dump(
    *,
    obj: Any,
    sort_keys: bool = False,
    indent: int | None = None,
    width: int | None = None,
) -> str:
    return yaml.dump(
        obj,
        Dumper=_StorageFormatLibyamlSafeDumper,
        sort_keys=sort_keys,
        indent=indent,
        width=width,
    )
