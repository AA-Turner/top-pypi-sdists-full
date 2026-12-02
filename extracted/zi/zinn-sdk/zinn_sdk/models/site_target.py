from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.site_target_suitability import SiteTargetSuitability
from ..models.site_target_target_kind import SiteTargetTargetKind

T = TypeVar("T", bound="SiteTarget")


@_attrs_define
class SiteTarget:
    """One site, and whether it can receive a post right now (W24-I, `docs/198`).

    ⛔⛔ `suitability` carries five values and the difference between `unsuitable` and `unknown` is load-bearing.
    `unsuitable` is **measured** — every adapter was asked which sites it claims and each declined. `unknown` means **we
    could not determine it**. A client must never render the second as the first, and must count it separately in any
    confirmation step.

        Attributes:
            site_id (UUID):
            primary_domain (str):
            name (str):
            product_line (str):
            stack_type (str):
            site_status (str):
            group_ids (list[UUID]): The site groups this site belongs to, for the picker's group filter.
            suitability (SiteTargetSuitability):
            reason (str): A machine code the client localises. One of `ok`, `site_not_active`, `no_adapter`,
                `no_target_configured`, `no_credential`, `no_repository`, `never_probed`, `probe_failed`, `missing_capability`.
                ⛔ A code **and** the sentence below, never one or the other: the code is what a filter and a facet count group
                by, the sentence is what the customer reads.
            detail (str): The sentence, saying what to do rather than only what happened. Rendered in English as a fallback;
                the client localises from `reason` where it has a key.
            target_kind (SiteTargetTargetKind):
            detected_cms (str): What the destination reported itself to be, last time it answered.
            capabilities (list[str]): Capability ids this site's target advertises — `cms_target:publish`,
                `cms_target:draft`, `cms_target:schedule`, `cms_target:category`, `cms_target:tag`, `cms_target:excerpt`,
                `cms_target:author`, `cms_target:canonical`, `cms_target:featured_image`, `cms_target:update`,
                `cms_target:delete`. Empty when no target is resolved. These differ per site, not per adapter: a WordPress site
                on our fleet can set an author and a schedule, the same site reached over REST cannot, and a static site can do
                neither but can carry a canonical.
            missing_capabilities (list[str]): Which of the request's `requires` this target cannot do. ⛔ Empty for a site
                whose capabilities are not established — claiming a site fails a requirement we never measured would turn "we
                could not look" into a product refusal.
            checked_at (datetime.datetime | None): When the destination was last contacted. ⛔ `null` means **never checked**
                and must be rendered as such, not as a fresh result.
    """

    site_id: UUID
    primary_domain: str
    name: str
    product_line: str
    stack_type: str
    site_status: str
    group_ids: list[UUID]
    suitability: SiteTargetSuitability
    reason: str
    detail: str
    target_kind: SiteTargetTargetKind
    detected_cms: str
    capabilities: list[str]
    missing_capabilities: list[str]
    checked_at: datetime.datetime | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        site_id = str(self.site_id)

        primary_domain = self.primary_domain

        name = self.name

        product_line = self.product_line

        stack_type = self.stack_type

        site_status = self.site_status

        group_ids = []
        for group_ids_item_data in self.group_ids:
            group_ids_item = str(group_ids_item_data)
            group_ids.append(group_ids_item)

        suitability = self.suitability.value

        reason = self.reason

        detail = self.detail

        target_kind = self.target_kind.value

        detected_cms = self.detected_cms

        capabilities = self.capabilities

        missing_capabilities = self.missing_capabilities

        checked_at: None | str
        if isinstance(self.checked_at, datetime.datetime):
            checked_at = self.checked_at.isoformat()
        else:
            checked_at = self.checked_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "site_id": site_id,
                "primary_domain": primary_domain,
                "name": name,
                "product_line": product_line,
                "stack_type": stack_type,
                "site_status": site_status,
                "group_ids": group_ids,
                "suitability": suitability,
                "reason": reason,
                "detail": detail,
                "target_kind": target_kind,
                "detected_cms": detected_cms,
                "capabilities": capabilities,
                "missing_capabilities": missing_capabilities,
                "checked_at": checked_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        site_id = UUID(d.pop("site_id"))

        primary_domain = d.pop("primary_domain")

        name = d.pop("name")

        product_line = d.pop("product_line")

        stack_type = d.pop("stack_type")

        site_status = d.pop("site_status")

        group_ids = []
        _group_ids = d.pop("group_ids")
        for group_ids_item_data in _group_ids:
            group_ids_item = UUID(group_ids_item_data)

            group_ids.append(group_ids_item)

        suitability = SiteTargetSuitability(d.pop("suitability"))

        reason = d.pop("reason")

        detail = d.pop("detail")

        target_kind = SiteTargetTargetKind(d.pop("target_kind"))

        detected_cms = d.pop("detected_cms")

        capabilities = cast(list[str], d.pop("capabilities"))

        missing_capabilities = cast(list[str], d.pop("missing_capabilities"))

        def _parse_checked_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                checked_at_type_0 = datetime.datetime.fromisoformat(data)

                return checked_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        checked_at = _parse_checked_at(d.pop("checked_at"))

        site_target = cls(
            site_id=site_id,
            primary_domain=primary_domain,
            name=name,
            product_line=product_line,
            stack_type=stack_type,
            site_status=site_status,
            group_ids=group_ids,
            suitability=suitability,
            reason=reason,
            detail=detail,
            target_kind=target_kind,
            detected_cms=detected_cms,
            capabilities=capabilities,
            missing_capabilities=missing_capabilities,
            checked_at=checked_at,
        )

        site_target.additional_properties = d
        return site_target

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
