from __future__ import annotations

import typing
from abc import ABC, abstractmethod
from importlib import resources

import msgspec.yaml

from .parser_options import SourceEncoding

T = typing.TypeVar("T")


class ParserBase(ABC, typing.Generic[T]):
    def parse_from_encoding(
        self,
        args: typing.Any,
        *,
        source_encoding: SourceEncoding,
    ) -> T:
        match source_encoding:
            case SourceEncoding.API:
                return self.parse_api(args)
            case SourceEncoding.STORAGE:
                return self.parse_storage(args)
            case _:
                typing.assert_never(source_encoding)

    # IMPROVE: Args would be better typed as "object"
    @abstractmethod
    def parse_storage(self, args: typing.Any) -> T: ...

    @abstractmethod
    def parse_api(self, args: typing.Any) -> T: ...

    def parse_yaml_file(self, path: str) -> T:
        with open(path, encoding="utf-8") as data_in:
            return self.parse_storage(msgspec.yaml.decode(data_in.read()))

    def parse_yaml_resource(self, package: resources.Package, resource: str) -> T:
        with resources.open_text(package, resource) as fp:
            return self.parse_storage(msgspec.yaml.decode(fp.read()))
