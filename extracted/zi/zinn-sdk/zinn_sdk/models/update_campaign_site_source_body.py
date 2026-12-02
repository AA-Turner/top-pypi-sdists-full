from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.update_campaign_site_source_body_status import UpdateCampaignSiteSourceBodyStatus
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.campaign_site_source_mapping import CampaignSiteSourceMapping


T = TypeVar("T", bound="UpdateCampaignSiteSourceBody")


@_attrs_define
class UpdateCampaignSiteSourceBody:
    """
    Attributes:
        status (UpdateCampaignSiteSourceBodyStatus | Unset):
        contact_list_id (UUID | Unset):
        mapping (CampaignSiteSourceMapping | Unset): Which table and columns of the site hold the people. `id` and
            either `email` or `json` are required; `json_*` name keys inside the JSON column; `eav` joins a key/value table
            (Gravity Forms). Every identifier is checked against the site's real schema.
    """

    status: UpdateCampaignSiteSourceBodyStatus | Unset = UNSET
    contact_list_id: UUID | Unset = UNSET
    mapping: CampaignSiteSourceMapping | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        status: str | Unset = UNSET
        if not isinstance(self.status, Unset):
            status = self.status.value

        contact_list_id: str | Unset = UNSET
        if not isinstance(self.contact_list_id, Unset):
            contact_list_id = str(self.contact_list_id)

        mapping: dict[str, Any] | Unset = UNSET
        if not isinstance(self.mapping, Unset):
            mapping = self.mapping.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if status is not UNSET:
            field_dict["status"] = status
        if contact_list_id is not UNSET:
            field_dict["contact_list_id"] = contact_list_id
        if mapping is not UNSET:
            field_dict["mapping"] = mapping

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.campaign_site_source_mapping import CampaignSiteSourceMapping  # noqa: PLC0415

        d = dict(src_dict)
        _status = d.pop("status", UNSET)
        status: UpdateCampaignSiteSourceBodyStatus | Unset
        if isinstance(_status, Unset):
            status = UNSET
        else:
            status = UpdateCampaignSiteSourceBodyStatus(_status)

        _contact_list_id = d.pop("contact_list_id", UNSET)
        contact_list_id: UUID | Unset
        if isinstance(_contact_list_id, Unset):
            contact_list_id = UNSET
        else:
            contact_list_id = UUID(_contact_list_id)

        _mapping = d.pop("mapping", UNSET)
        mapping: CampaignSiteSourceMapping | Unset
        if isinstance(_mapping, Unset):
            mapping = UNSET
        else:
            mapping = CampaignSiteSourceMapping.from_dict(_mapping)

        update_campaign_site_source_body = cls(
            status=status,
            contact_list_id=contact_list_id,
            mapping=mapping,
        )

        update_campaign_site_source_body.additional_properties = d
        return update_campaign_site_source_body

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
