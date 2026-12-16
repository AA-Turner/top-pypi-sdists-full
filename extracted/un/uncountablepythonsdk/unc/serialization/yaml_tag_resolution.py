from typing import Protocol

import yaml


class ImplicitTagResolver(Protocol):
    def resolve(
        self, kind: type[yaml.Node], value: object, implicit: object
    ) -> str: ...


def resolved_tag(
    *,
    resolver: ImplicitTagResolver,
    kind: type[yaml.Node],
    value: object,
    implicit: object,
) -> str:
    return resolver.resolve(kind, value, implicit)
