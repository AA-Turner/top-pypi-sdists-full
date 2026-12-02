from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.crawler_enforcement import CrawlerEnforcement


T = TypeVar("T", bound="CrawlerBlock")


@_attrs_define
class CrawlerBlock:
    """
    Attributes:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        blocked_bots (list[str]): Crawler keys currently blocked at the server level.
        available_bots (list[str]): The crawlers the customer may block. Contains no search engine, which is what makes
            de-indexing yourself impossible through this surface.
        enforcement (CrawlerEnforcement | Unset): Whether the stored crawler policy is actually a rule on a web server,
            and if not why not (#1954, D8300).

            ⛔ These are two different questions and collapsing them is the defect this schema exists to prevent. `supported`
            is a property of the site's PLATFORM and is answerable without contacting anything; `applied` is a claim only a
            successful WRITE can make, so it is `false` on a read unless a previous write recorded success on the policy
            row. Inferring "enforced" from "a policy row exists" is precisely how nine backlink crawlers were reported
            blocked while every one of them was served a `200`.
    """

    site_id: UUID
    blocked_bots: list[str]
    available_bots: list[str]
    enforcement: CrawlerEnforcement | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        site_id = str(self.site_id)

        blocked_bots = self.blocked_bots

        available_bots = self.available_bots

        enforcement: dict[str, Any] | Unset = UNSET
        if not isinstance(self.enforcement, Unset):
            enforcement = self.enforcement.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "site_id": site_id,
                "blocked_bots": blocked_bots,
                "available_bots": available_bots,
            }
        )
        if enforcement is not UNSET:
            field_dict["enforcement"] = enforcement

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.crawler_enforcement import CrawlerEnforcement  # noqa: PLC0415

        d = dict(src_dict)
        site_id = UUID(d.pop("site_id"))

        blocked_bots = cast(list[str], d.pop("blocked_bots"))

        available_bots = cast(list[str], d.pop("available_bots"))

        _enforcement = d.pop("enforcement", UNSET)
        enforcement: CrawlerEnforcement | Unset
        if isinstance(_enforcement, Unset):
            enforcement = UNSET
        else:
            enforcement = CrawlerEnforcement.from_dict(_enforcement)

        crawler_block = cls(
            site_id=site_id,
            blocked_bots=blocked_bots,
            available_bots=available_bots,
            enforcement=enforcement,
        )

        crawler_block.additional_properties = d
        return crawler_block

    @property
    def additional_keys(self) -> list[str]:
        return list(self.additional_properties.keys())

    def __getitem__(self, key: str) -> Any:
        return self.additional_properties[key]

    def __setitem__(self, key: str, value: Any) -> None:
        self.additional_properties[key] = value

    def __delitem__(self, key: str) -> None:
        del self.additional_properties[key]

    def __contains__(self, key: str) -> bool:
        return key in self.additional_properties
