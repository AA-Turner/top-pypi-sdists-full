from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.crawler_catalog_entry import CrawlerCatalogEntry
    from ..models.crawler_enforcement import CrawlerEnforcement
    from ..models.crawler_policy import CrawlerPolicy
    from ..models.crawler_policy_rendered import CrawlerPolicyRendered


T = TypeVar("T", bound="CrawlerPolicyResponse")


@_attrs_define
class CrawlerPolicyResponse:
    """
    Attributes:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        policy (CrawlerPolicy):
        available_crawlers (list[CrawlerCatalogEntry]):
        rendered (CrawlerPolicyRendered): The rendered rule artifacts for the worker / Zinn® plugin to write.
        enforcement (CrawlerEnforcement | Unset): Whether the stored crawler policy is actually a rule on a web server,
            and if not why not (#1954, D8300).

            ⛔ These are two different questions and collapsing them is the defect this schema exists to prevent. `supported`
            is a property of the site's PLATFORM and is answerable without contacting anything; `applied` is a claim only a
            successful WRITE can make, so it is `false` on a read unless a previous write recorded success on the policy
            row. Inferring "enforced" from "a policy row exists" is precisely how nine backlink crawlers were reported
            blocked while every one of them was served a `200`.
    """

    site_id: UUID
    policy: CrawlerPolicy
    available_crawlers: list[CrawlerCatalogEntry]
    rendered: CrawlerPolicyRendered
    enforcement: CrawlerEnforcement | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        site_id = str(self.site_id)

        policy = self.policy.to_dict()

        available_crawlers = []
        for available_crawlers_item_data in self.available_crawlers:
            available_crawlers_item = available_crawlers_item_data.to_dict()
            available_crawlers.append(available_crawlers_item)

        rendered = self.rendered.to_dict()

        enforcement: dict[str, Any] | Unset = UNSET
        if not isinstance(self.enforcement, Unset):
            enforcement = self.enforcement.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "site_id": site_id,
                "policy": policy,
                "available_crawlers": available_crawlers,
                "rendered": rendered,
            }
        )
        if enforcement is not UNSET:
            field_dict["enforcement"] = enforcement

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.crawler_catalog_entry import CrawlerCatalogEntry  # noqa: PLC0415
        from ..models.crawler_enforcement import CrawlerEnforcement  # noqa: PLC0415
        from ..models.crawler_policy import CrawlerPolicy  # noqa: PLC0415
        from ..models.crawler_policy_rendered import CrawlerPolicyRendered  # noqa: PLC0415

        d = dict(src_dict)
        site_id = UUID(d.pop("site_id"))

        policy = CrawlerPolicy.from_dict(d.pop("policy"))

        available_crawlers = []
        _available_crawlers = d.pop("available_crawlers")
        for available_crawlers_item_data in _available_crawlers:
            available_crawlers_item = CrawlerCatalogEntry.from_dict(available_crawlers_item_data)

            available_crawlers.append(available_crawlers_item)

        rendered = CrawlerPolicyRendered.from_dict(d.pop("rendered"))

        _enforcement = d.pop("enforcement", UNSET)
        enforcement: CrawlerEnforcement | Unset
        if isinstance(_enforcement, Unset):
            enforcement = UNSET
        else:
            enforcement = CrawlerEnforcement.from_dict(_enforcement)

        crawler_policy_response = cls(
            site_id=site_id,
            policy=policy,
            available_crawlers=available_crawlers,
            rendered=rendered,
            enforcement=enforcement,
        )

        crawler_policy_response.additional_properties = d
        return crawler_policy_response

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
