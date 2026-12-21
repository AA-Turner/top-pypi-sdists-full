from collections.abc import Generator, Iterator, Sequence
from contextlib import contextmanager
from typing import IO

import msgspec
import yaml

from .yaml import YAMLError
from .yaml_tag_resolution import resolved_tag

type _YamlSource = IO[bytes] | IO[str] | bytes | str


class _SequenceNotFoundError(Exception):
    pass


class SequenceNotFoundYAMLError(YAMLError):
    pass


class _EventNodeBuilder:
    def __init__(self, *, loader: yaml.CSafeLoader) -> None:
        self._loader = loader
        self._anchors: dict[str, yaml.Node] = {}
        self.omitted_sequence_count = 0

    def next_event(self) -> yaml.Event:
        event = self._loader.get_event()
        assert event is not None
        return event

    def _build_anchored_node(self, *, event: yaml.Event) -> bool:
        if (
            isinstance(event, yaml.ScalarEvent | yaml.CollectionStartEvent)
            and event.anchor is not None
        ):
            self.build_node(first_event=event, path=(), omitted_sequence_path=None)
            return True
        return False

    def skip_node(self, *, first_event: yaml.Event | None = None) -> None:
        event = first_event if first_event is not None else self.next_event()
        if self._build_anchored_node(event=event):
            return
        if isinstance(event, yaml.CollectionStartEvent):
            self._skip_open_collection()

    def build_node(
        self,
        *,
        first_event: yaml.Event,
        path: tuple[str, ...],
        omitted_sequence_path: tuple[str, ...] | None,
    ) -> yaml.Node:
        match first_event:
            case yaml.AliasEvent():
                if first_event.anchor not in self._anchors:
                    raise yaml.constructor.ConstructorError(
                        None, None, f"found undefined alias {first_event.anchor!r}"
                    )
                return self._anchors[first_event.anchor]
            case yaml.ScalarEvent():
                node: yaml.Node = yaml.ScalarNode(
                    first_event.tag
                    or resolved_tag(
                        resolver=self._loader,
                        kind=yaml.ScalarNode,
                        value=first_event.value,
                        implicit=first_event.implicit,
                    ),
                    first_event.value,
                    style=first_event.style,
                )
            case yaml.SequenceStartEvent():
                node = self._build_sequence(
                    first_event=first_event,
                    path=path,
                    omitted_sequence_path=omitted_sequence_path,
                )
            case yaml.MappingStartEvent():
                node = self._build_mapping(
                    first_event=first_event,
                    path=path,
                    omitted_sequence_path=omitted_sequence_path,
                )
            case _:
                raise yaml.parser.ParserError(None, None, "unexpected YAML event")
        if first_event.anchor is not None:
            self._anchors[first_event.anchor] = node
        return node

    def _build_sequence(
        self,
        *,
        first_event: yaml.SequenceStartEvent,
        path: tuple[str, ...],
        omitted_sequence_path: tuple[str, ...] | None,
    ) -> yaml.SequenceNode:
        tag = first_event.tag or resolved_tag(
            resolver=self._loader,
            kind=yaml.SequenceNode,
            value=None,
            implicit=first_event.implicit,
        )
        items: list[yaml.Node] = []
        if path == omitted_sequence_path:
            self.omitted_sequence_count += 1
            self._skip_open_collection()
        else:
            while not isinstance(event := self.next_event(), yaml.SequenceEndEvent):
                items.append(
                    self.build_node(
                        first_event=event,
                        path=path,
                        omitted_sequence_path=omitted_sequence_path,
                    )
                )
        return yaml.SequenceNode(tag, items, flow_style=first_event.flow_style)

    def _skip_open_collection(self) -> None:
        depth = 1
        while depth > 0:
            event = self.next_event()
            if self._build_anchored_node(event=event):
                continue
            if isinstance(event, yaml.CollectionStartEvent):
                depth += 1
            elif isinstance(event, yaml.CollectionEndEvent):
                depth -= 1

    def _build_mapping(
        self,
        *,
        first_event: yaml.MappingStartEvent,
        path: tuple[str, ...],
        omitted_sequence_path: tuple[str, ...] | None,
    ) -> yaml.MappingNode:
        tag = first_event.tag or resolved_tag(
            resolver=self._loader,
            kind=yaml.MappingNode,
            value=None,
            implicit=first_event.implicit,
        )
        pairs: list[tuple[yaml.Node, yaml.Node]] = []
        path_key = (
            omitted_sequence_path[len(path)]
            if omitted_sequence_path is not None
            and len(path) < len(omitted_sequence_path)
            and path == omitted_sequence_path[: len(path)]
            else None
        )
        path_key_seen = False
        while not isinstance(event := self.next_event(), yaml.MappingEndEvent):
            key_node = self.build_node(
                first_event=event, path=path, omitted_sequence_path=None
            )
            key = key_node.value if isinstance(key_node, yaml.ScalarNode) else None
            if path_key is not None and key == path_key:
                if path_key_seen:
                    raise YAMLError(
                        f"The key '{path_key}' repeats on the sequence path"
                    )
                path_key_seen = True
            value_path = (*path, key) if isinstance(key, str) else (*path, "")
            value_node = self.build_node(
                first_event=self.next_event(),
                path=value_path,
                omitted_sequence_path=omitted_sequence_path,
            )
            pairs.append((key_node, value_node))
        return yaml.MappingNode(tag, pairs, flow_style=first_event.flow_style)

    def expect_stream_end(self) -> None:
        if not isinstance(self.next_event(), yaml.DocumentEndEvent) or not isinstance(
            self.next_event(), yaml.StreamEndEvent
        ):
            raise YAMLError("The stream holds more than one YAML document")

    def finish_document(self, *, sequence_key_path: Sequence[str]) -> None:
        for path_key in reversed(sequence_key_path):
            while not isinstance(event := self.next_event(), yaml.MappingEndEvent):
                if isinstance(event, yaml.ScalarEvent) and event.value == path_key:
                    raise YAMLError(
                        f"The key '{path_key}' repeats on the sequence path"
                    )
                self.skip_node(first_event=event)
                self.skip_node()
        self.expect_stream_end()

    def descend_to_sequence(self, *, sequence_key_path: Sequence[str]) -> None:
        for key in sequence_key_path:
            if not isinstance(self.next_event(), yaml.MappingStartEvent):
                raise _SequenceNotFoundError(key)
            while True:
                event = self.next_event()
                if isinstance(event, yaml.MappingEndEvent):
                    raise _SequenceNotFoundError(key)
                self.skip_node(first_event=event)
                if isinstance(event, yaml.ScalarEvent) and event.value == key:
                    break
                self.skip_node()
        if not isinstance(self.next_event(), yaml.SequenceStartEvent):
            raise _SequenceNotFoundError(
                sequence_key_path[-1] if len(sequence_key_path) > 0 else ""
            )


@contextmanager
def _opened_loader(*, stream: _YamlSource) -> Generator[yaml.CSafeLoader, None, None]:
    loader = yaml.CSafeLoader(stream)
    try:
        if not isinstance(loader.get_event(), yaml.StreamStartEvent) or not isinstance(
            loader.get_event(), yaml.DocumentStartEvent
        ):
            raise YAMLError("The stream holds no YAML document")
        yield loader
    finally:
        loader.dispose()


def _sequence_items(
    *, stream: _YamlSource, sequence_key_path: Sequence[str]
) -> Iterator[object]:
    with _opened_loader(stream=stream) as loader:
        builder = _EventNodeBuilder(loader=loader)
        builder.descend_to_sequence(sequence_key_path=sequence_key_path)
        while not isinstance(event := builder.next_event(), yaml.SequenceEndEvent):
            node = builder.build_node(
                first_event=event, path=(), omitted_sequence_path=None
            )
            item = loader.construct_object(node, deep=True)
            loader.constructed_objects.clear()
            yield item
        builder.finish_document(sequence_key_path=sequence_key_path)


# Known differences from yaml.safe_load:
# - A "!" tag raises YAMLError where yaml.safe_load resolves the tag from the
#   value. This holds outside the sequence (libyaml_safe_load_without_sequence)
#   and inside it (libyaml_safe_load_sequence_items).
# - A repeated key on the sequence path raises YAMLError where yaml.safe_load
#   keeps the last value.
# - A repeated anchor is accepted and the later definition wins, where
#   yaml.safe_load raises "found duplicate anchor". This case is not rejected
#   anywhere.
# The YAMLError cases let a caller report an unreadable document.
def libyaml_safe_load_sequence_items(
    *, stream: _YamlSource, sequence_key_path: Sequence[str]
) -> Iterator[object]:
    try:
        yield from _sequence_items(stream=stream, sequence_key_path=sequence_key_path)
    except SequenceNotFoundYAMLError:
        raise
    except yaml.YAMLError as error:
        raise YAMLError(str(error)) from error
    except _SequenceNotFoundError as error:
        raise SequenceNotFoundYAMLError(f"No sequence at the key '{error}'") from error


class _OmittedSequenceLoad(msgspec.Struct, kw_only=True, frozen=True):
    document: object
    omitted_sequence_count: int


def _load_omitting_sequence(
    *, stream: _YamlSource, sequence_key_path: Sequence[str]
) -> _OmittedSequenceLoad:
    try:
        with _opened_loader(stream=stream) as loader:
            builder = _EventNodeBuilder(loader=loader)
            node = builder.build_node(
                first_event=builder.next_event(),
                path=(),
                omitted_sequence_path=tuple(sequence_key_path),
            )
            builder.expect_stream_end()
            return _OmittedSequenceLoad(
                document=loader.construct_object(node, deep=True),
                omitted_sequence_count=builder.omitted_sequence_count,
            )
    except yaml.YAMLError as error:
        raise YAMLError(str(error)) from error


def libyaml_safe_load_without_sequence(
    *, stream: _YamlSource, sequence_key_path: Sequence[str]
) -> object:
    load = _load_omitting_sequence(stream=stream, sequence_key_path=sequence_key_path)
    if load.omitted_sequence_count != 1:
        raise SequenceNotFoundYAMLError("No sequence at the key path")
    return load.document


def libyaml_safe_load_without_optional_sequence(
    *, stream: _YamlSource, sequence_key_path: Sequence[str]
) -> object:
    load = _load_omitting_sequence(stream=stream, sequence_key_path=sequence_key_path)
    if load.omitted_sequence_count > 1:
        raise YAMLError("The sequence path matches more than one sequence")
    return load.document
