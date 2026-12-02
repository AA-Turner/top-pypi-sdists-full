from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.admin_site_quota_grants_unavailable_reason import AdminSiteQuotaGrantsUnavailableReason

if TYPE_CHECKING:
    from ..models.admin_site_quota_grant import AdminSiteQuotaGrant


T = TypeVar("T", bound="AdminSiteQuotaGrants")


@_attrs_define
class AdminSiteQuotaGrants:
    """
    Attributes:
        enforceable (list[str]): Which resources extra space may be given for on this site: the deploy target must be
            one where a per-site ceiling can exist (our own fleet) AND the site's driver must be able to apply it, AND the
            site must not be deleted. Empty otherwise — including on managed hosting, static edge hosts and deleted sites.
        unavailable_reason (AdminSiteQuotaGrantsUnavailableReason): Why nothing can be given, as a code the console
            turns into a localised sentence — `deleted` for a deleted site, otherwise the same platform code `GET
            /v1/admin/sites/{siteId}/allowances` answers. Empty when `enforceable` is not.
        deploy_target (str): The site's deploy target, so the console names the platform in its own staff labels.
        grants (list[AdminSiteQuotaGrant]): The whole history, not only live rows — a grant that expired yesterday is
            the context for today's question.
    """

    enforceable: list[str]
    unavailable_reason: AdminSiteQuotaGrantsUnavailableReason
    deploy_target: str
    grants: list[AdminSiteQuotaGrant]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        enforceable = self.enforceable

        unavailable_reason = self.unavailable_reason.value

        deploy_target = self.deploy_target

        grants = []
        for grants_item_data in self.grants:
            grants_item = grants_item_data.to_dict()
            grants.append(grants_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "enforceable": enforceable,
                "unavailable_reason": unavailable_reason,
                "deploy_target": deploy_target,
                "grants": grants,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.admin_site_quota_grant import AdminSiteQuotaGrant  # noqa: PLC0415

        d = dict(src_dict)
        enforceable = cast(list[str], d.pop("enforceable"))

        unavailable_reason = AdminSiteQuotaGrantsUnavailableReason(d.pop("unavailable_reason"))

        deploy_target = d.pop("deploy_target")

        grants = []
        _grants = d.pop("grants")
        for grants_item_data in _grants:
            grants_item = AdminSiteQuotaGrant.from_dict(grants_item_data)

            grants.append(grants_item)

        admin_site_quota_grants = cls(
            enforceable=enforceable,
            unavailable_reason=unavailable_reason,
            deploy_target=deploy_target,
            grants=grants,
        )

        admin_site_quota_grants.additional_properties = d
        return admin_site_quota_grants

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
