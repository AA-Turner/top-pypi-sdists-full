from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define

T = TypeVar("T", bound="CrawlerBlockUpdate")


@_attrs_define
class CrawlerBlockUpdate:
    """
    Attributes:
        blocked_bots (list[str]):
    """

    blocked_bots: list[str]

    def to_dict(self) -> dict[str, Any]:
        blocked_bots = self.blocked_bots

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "blocked_bots": blocked_bots,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        blocked_bots = cast(list[str], d.pop("blocked_bots"))

        crawler_block_update = cls(
            blocked_bots=blocked_bots,
        )

        return crawler_block_update
