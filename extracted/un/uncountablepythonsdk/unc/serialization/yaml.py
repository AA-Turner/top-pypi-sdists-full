from collections.abc import Callable, Hashable, Iterable, Iterator, Mapping, Sequence
from decimal import Decimal
from enum import StrEnum
from typing import IO, TYPE_CHECKING, Any, override

import yaml

from .yaml_tag_resolution import ImplicitTagResolver, resolved_tag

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

_YAML_MERGE_TAG = "tag:yaml.org,2002:merge"
_YAML_SEQUENCE_TAG = "tag:yaml.org,2002:seq"
_YAML_NULL_TAG = "tag:yaml.org,2002:null"
_YAML_BOOL_TAG = "tag:yaml.org,2002:bool"
_YAML_INT_TAG = "tag:yaml.org,2002:int"


class _UniqueKeyLoader(yaml.CSafeLoader):
    @override
    def construct_mapping(
        self, node: yaml.nodes.MappingNode, deep: bool = False
    ) -> dict[object, object]:
        seen_keys: set[Hashable] = set()
        for key_node, _ in node.value:
            key = (
                key_node.value
                if key_node.tag == _YAML_MERGE_TAG
                else self.construct_object(key_node, deep=deep)
            )
            if isinstance(key, Hashable):
                if key in seen_keys:
                    raise yaml.constructor.ConstructorError(
                        "while constructing a mapping",
                        node.start_mark,
                        f"found duplicate key ({key!r})",
                        key_node.start_mark,
                    )
                seen_keys.add(key)
        return super().construct_mapping(node, deep=deep)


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


def safe_load_unique_keys(*, src: str | bytes | SupportsRead) -> object:
    loader = _UniqueKeyLoader(src)
    try:
        return loader.get_single_data()
    except yaml.YAMLError as e:
        raise YAMLError(str(e)) from e
    finally:
        loader.dispose()


def safe_load_all_unique_keys(*, src: str | bytes | SupportsRead) -> list[object]:
    return list(yaml.load_all(src, Loader=_UniqueKeyLoader))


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


def _represent_uncached(
    *, dumper: _StorageFormatLibyamlSafeDumper, data: object
) -> yaml.Node:
    node = dumper.represent_data(data)
    dumper.represented_objects = {}
    dumper.object_keeper = []
    dumper.alias_key = None
    return node


def _mapping_start_event(
    *, dumper: _StorageFormatLibyamlSafeDumper, node: yaml.MappingNode
) -> yaml.MappingStartEvent:
    return yaml.MappingStartEvent(
        None,
        node.tag,
        node.tag
        == resolved_tag(
            resolver=dumper, kind=yaml.MappingNode, value=node.value, implicit=True
        ),
        flow_style=node.flow_style,
    )


def _node_events(
    *, dumper: _StorageFormatLibyamlSafeDumper, node: yaml.Node
) -> Iterator[yaml.Event]:
    match node:
        case yaml.ScalarNode():
            yield yaml.ScalarEvent(
                None,
                node.tag,
                (
                    node.tag
                    == resolved_tag(
                        resolver=dumper,
                        kind=yaml.ScalarNode,
                        value=node.value,
                        implicit=(True, False),
                    ),
                    node.tag
                    == resolved_tag(
                        resolver=dumper,
                        kind=yaml.ScalarNode,
                        value=node.value,
                        implicit=(False, True),
                    ),
                ),
                node.value,
                style=node.style,
            )
        case yaml.SequenceNode():
            yield yaml.SequenceStartEvent(
                None,
                node.tag,
                node.tag
                == resolved_tag(
                    resolver=dumper,
                    kind=yaml.SequenceNode,
                    value=node.value,
                    implicit=True,
                ),
                flow_style=node.flow_style,
            )
            for item in node.value:
                yield from _node_events(dumper=dumper, node=item)
            yield yaml.SequenceEndEvent()
        case yaml.MappingNode():
            yield _mapping_start_event(dumper=dumper, node=node)
            for key_node, value_node in node.value:
                yield from _node_events(dumper=dumper, node=key_node)
                yield from _node_events(dumper=dumper, node=value_node)
            yield yaml.MappingEndEvent()
        case _:
            raise TypeError(f"Unsupported YAML node type: {type(node).__name__}")


class _StorageValueEmitter:
    def __init__(self, *, dumper: _StorageFormatLibyamlSafeDumper) -> None:
        self._dumper = dumper
        resolver: ImplicitTagResolver = dumper
        self._resolve = resolver.resolve
        self._string_tag = self._resolve(yaml.ScalarNode, "", (False, True))
        self._mapping_tag = self._resolve(yaml.MappingNode, [], True)

    def _emit_scalar(self, *, value: str, tag: str) -> None:
        resolved = self._resolve(yaml.ScalarNode, value, (True, False))
        self._dumper.emit(
            yaml.ScalarEvent(
                None, tag, (tag == resolved, tag == self._string_tag), value
            )
        )

    def _emit_mapping(self, *, mapping: dict[str, object]) -> None:
        self._dumper.emit(
            yaml.MappingStartEvent(None, self._mapping_tag, True, flow_style=False)
        )
        entries = sorted(mapping.items()) if self._dumper.sort_keys else mapping.items()
        for key, item in entries:
            self._emit_scalar(value=key, tag=self._string_tag)
            self.emit_value(value=item)
        self._dumper.emit(yaml.MappingEndEvent())

    def emit_sequence(self, *, items: Iterable[object]) -> None:
        self._dumper.emit(
            yaml.SequenceStartEvent(None, _YAML_SEQUENCE_TAG, True, flow_style=False)
        )
        for item in items:
            self.emit_value(value=item)
        self._dumper.emit(yaml.SequenceEndEvent())

    def emit_value(self, *, value: object) -> None:
        if type(value) is str:
            self._emit_scalar(value=value, tag=self._string_tag)
        elif type(value) is dict and all(type(key) is str for key in value):
            self._emit_mapping(mapping=value)
        elif type(value) is list:
            self.emit_sequence(items=value)
        elif value is None:
            self._emit_scalar(value="null", tag=_YAML_NULL_TAG)
        elif type(value) is bool:
            self._emit_scalar(value="true" if value else "false", tag=_YAML_BOOL_TAG)
        elif type(value) is int:
            self._emit_scalar(value=str(value), tag=_YAML_INT_TAG)
        elif type(value) is Decimal:
            self._emit_scalar(value=str(value), tag=self._string_tag)
        elif isinstance(value, StrEnum):
            self._emit_scalar(value=value.value, tag=self._string_tag)
        else:
            for event in _node_events(
                dumper=self._dumper,
                node=_represent_uncached(dumper=self._dumper, data=value),
            ):
                self._dumper.emit(event)


def _emit_envelope(
    *,
    dumper: _StorageFormatLibyamlSafeDumper,
    emitter: _StorageValueEmitter,
    node: yaml.Node,
    key_path: tuple[str, ...],
    remaining_key_path: Sequence[str],
    items: Iterable[object],
    deferred_values: Mapping[tuple[str, ...], Callable[[], object]],
    resolved_deferred_paths: set[tuple[str, ...]],
) -> None:
    if len(remaining_key_path) == 0:
        if not (isinstance(node, yaml.SequenceNode) and len(node.value) == 0):
            raise ValueError("The streamed sequence key must hold an empty list")
        emitter.emit_sequence(items=items)
        return
    if not isinstance(node, yaml.MappingNode):
        raise ValueError(f"No mapping holds the key '{remaining_key_path[0]}'")
    matching_keys = [
        key_node
        for key_node, _ in node.value
        if key_node.value == remaining_key_path[0]
    ]
    if len(matching_keys) != 1:
        raise ValueError(f"No mapping holds the key '{remaining_key_path[0]}'")
    dumper.emit(_mapping_start_event(dumper=dumper, node=node))
    for key_node, value_node in node.value:
        for event in _node_events(dumper=dumper, node=key_node):
            dumper.emit(event)
        value_key_path = (*key_path, key_node.value)
        if key_node is matching_keys[0]:
            _emit_envelope(
                dumper=dumper,
                emitter=emitter,
                node=value_node,
                key_path=value_key_path,
                remaining_key_path=remaining_key_path[1:],
                items=items,
                deferred_values=deferred_values,
                resolved_deferred_paths=resolved_deferred_paths,
            )
        elif value_key_path in deferred_values:
            resolved_deferred_paths.add(value_key_path)
            emitter.emit_value(value=deferred_values[value_key_path]())
        else:
            for event in _node_events(dumper=dumper, node=value_node):
                dumper.emit(event)
    dumper.emit(yaml.MappingEndEvent())


def libyaml_safe_dump_with_streamed_sequence(
    *,
    envelope: Mapping[str, object],
    sequence_key_path: Sequence[str],
    items: Iterable[object],
    deferred_values: Mapping[tuple[str, ...], Callable[[], object]],
    stream: IO[str],
    sort_keys: bool,
    indent: int,
) -> None:
    dumper = _StorageFormatLibyamlSafeDumper(stream, sort_keys=sort_keys, indent=indent)
    resolved_deferred_paths: set[tuple[str, ...]] = set()
    try:
        dumper.open()
        dumper.emit(yaml.DocumentStartEvent(explicit=False))
        _emit_envelope(
            dumper=dumper,
            emitter=_StorageValueEmitter(dumper=dumper),
            node=_represent_uncached(dumper=dumper, data=envelope),
            key_path=(),
            remaining_key_path=sequence_key_path,
            items=items,
            deferred_values=deferred_values,
            resolved_deferred_paths=resolved_deferred_paths,
        )
        if resolved_deferred_paths != deferred_values.keys():
            raise ValueError("A deferred value key is missing from the envelope")
        dumper.emit(yaml.DocumentEndEvent(explicit=False))
        dumper.close()
    finally:
        dumper.dispose()
