from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define

T = TypeVar("T", bound="WordPressSet")


@_attrs_define
class WordPressSet:
    """A customer-owned, named list of plugin slugs plus an optional theme.

    Attributes:
        id (UUID):
        org_id (UUID):
        name (str):
        plugins (list[str]): WordPress.org plugin directory names, in the order saved.
        theme (str): A WordPress.org theme directory name, or empty for a plugins-only set.
        is_default (bool): P3-061: this set is installed on every new WordPress site the org creates, with no extra
            click (`createSite` without `wordpress_set_id`). At most one per org.
        created_at (datetime.datetime):
        updated_at (datetime.datetime):
    """

    id: UUID
    org_id: UUID
    name: str
    plugins: list[str]
    theme: str
    is_default: bool
    created_at: datetime.datetime
    updated_at: datetime.datetime

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        org_id = str(self.org_id)

        name = self.name

        plugins = self.plugins

        theme = self.theme

        is_default = self.is_default

        created_at = self.created_at.isoformat()

        updated_at = self.updated_at.isoformat()

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "id": id,
                "org_id": org_id,
                "name": name,
                "plugins": plugins,
                "theme": theme,
                "is_default": is_default,
                "created_at": created_at,
                "updated_at": updated_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        org_id = UUID(d.pop("org_id"))

        name = d.pop("name")

        plugins = cast(list[str], d.pop("plugins"))

        theme = d.pop("theme")

        is_default = d.pop("is_default")

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        updated_at = datetime.datetime.fromisoformat(d.pop("updated_at"))

        word_press_set = cls(
            id=id,
            org_id=org_id,
            name=name,
            plugins=plugins,
            theme=theme,
            is_default=is_default,
            created_at=created_at,
            updated_at=updated_at,
        )

        return word_press_set
