from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define

T = TypeVar("T", bound="WordPressTemplate")


@_attrs_define
class WordPressTemplate:
    """A published blueprint version a customer may apply to a WordPress site.

    Attributes:
        id (UUID):
        key (str):
        version (int):
        name (str):
        product_line (str):
        stack_type (str):
        plugins (list[str]): The plugin slugs applying this template installs (`plugins.must_use`, then
            `plugins.bundled`), so a customer sees what it will install **before** they apply it. The same reader feeds the
            `blueprint_apply` bulk operation, whose `params.blueprint_id` is one of these rows' `id`.
        theme (str):
    """

    id: UUID
    key: str
    version: int
    name: str
    product_line: str
    stack_type: str
    plugins: list[str]
    theme: str

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        key = self.key

        version = self.version

        name = self.name

        product_line = self.product_line

        stack_type = self.stack_type

        plugins = self.plugins

        theme = self.theme

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "id": id,
                "key": key,
                "version": version,
                "name": name,
                "product_line": product_line,
                "stack_type": stack_type,
                "plugins": plugins,
                "theme": theme,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        key = d.pop("key")

        version = d.pop("version")

        name = d.pop("name")

        product_line = d.pop("product_line")

        stack_type = d.pop("stack_type")

        plugins = cast(list[str], d.pop("plugins"))

        theme = d.pop("theme")

        word_press_template = cls(
            id=id,
            key=key,
            version=version,
            name=name,
            product_line=product_line,
            stack_type=stack_type,
            plugins=plugins,
            theme=theme,
        )

        return word_press_template
