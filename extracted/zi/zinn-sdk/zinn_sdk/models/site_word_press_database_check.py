from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="SiteWordPressDatabaseCheck")


@_attrs_define
class SiteWordPressDatabaseCheck:
    """Whether a site's WordPress can reach its own database. One boolean, because that is the whole answer the vendor
    gives — inventing detail around it would be fiction.

        Attributes:
            ok (bool): Whether the install can reach its database.
    """

    ok: bool

    def to_dict(self) -> dict[str, Any]:
        ok = self.ok

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "ok": ok,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        ok = d.pop("ok")

        site_word_press_database_check = cls(
            ok=ok,
        )

        return site_word_press_database_check
