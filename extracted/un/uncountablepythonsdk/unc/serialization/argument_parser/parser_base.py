from __future__ import annotations

import typing
from abc import ABC, abstractmethod
from decimal import Decimal
from importlib import resources

import msgspec.json
import msgspec.yaml

from .parser_error import ParserPayloadTooLargeError
from .parser_options import SourceEncoding

T = typing.TypeVar("T")

_JSON_DECODER: msgspec.json.Decoder[object] = msgspec.json.Decoder(
    float_hook=Decimal, strict=False
)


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

    def parse_api_json_noio(self, data: str | bytes, *, max_bytes: int) -> T:
        if len(data) > max_bytes:
            raise ParserPayloadTooLargeError(max_bytes=max_bytes)
        encoded = data.encode() if isinstance(data, str) else data
        if len(encoded) > max_bytes:
            raise ParserPayloadTooLargeError(max_bytes=max_bytes)
        return self.parse_api(_JSON_DECODER.decode(encoded))

    def parse_yaml_file(self, path: str) -> T:
        with open(path, encoding="utf-8") as data_in:
            return self.parse_storage(msgspec.yaml.decode(data_in.read()))

    def parse_yaml_resource(self, package: resources.Package, resource: str) -> T:
        with resources.open_text(package, resource) as fp:
            return self.parse_storage(msgspec.yaml.decode(fp.read()))
