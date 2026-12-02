from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.create_campaign_site_source_body_kind import CreateCampaignSiteSourceBodyKind
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.campaign_site_source_mapping import CampaignSiteSourceMapping


T = TypeVar("T", bound="CreateCampaignSiteSourceBody")


@_attrs_define
class CreateCampaignSiteSourceBody:
    """
    Attributes:
        site_id (UUID):
        contact_list_id (UUID):
        mapping (CampaignSiteSourceMapping): Which table and columns of the site hold the people. `id` and either
            `email` or `json` are required; `json_*` name keys inside the JSON column; `eav` joins a key/value table
            (Gravity Forms). Every identifier is checked against the site's real schema.
        kind (CreateCampaignSiteSourceBodyKind | Unset):
    """

    site_id: UUID
    contact_list_id: UUID
    mapping: CampaignSiteSourceMapping
    kind: CreateCampaignSiteSourceBodyKind | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        site_id = str(self.site_id)

        contact_list_id = str(self.contact_list_id)

        mapping = self.mapping.to_dict()

        kind: str | Unset = UNSET
        if not isinstance(self.kind, Unset):
            kind = self.kind.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "site_id": site_id,
                "contact_list_id": contact_list_id,
                "mapping": mapping,
            }
        )
        if kind is not UNSET:
            field_dict["kind"] = kind

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.campaign_site_source_mapping import CampaignSiteSourceMapping  # noqa: PLC0415

        d = dict(src_dict)
        site_id = UUID(d.pop("site_id"))

        contact_list_id = UUID(d.pop("contact_list_id"))

        mapping = CampaignSiteSourceMapping.from_dict(d.pop("mapping"))

        _kind = d.pop("kind", UNSET)
        kind: CreateCampaignSiteSourceBodyKind | Unset
        if isinstance(_kind, Unset):
            kind = UNSET
        else:
            kind = CreateCampaignSiteSourceBodyKind(_kind)

        create_campaign_site_source_body = cls(
            site_id=site_id,
            contact_list_id=contact_list_id,
            mapping=mapping,
            kind=kind,
        )

        create_campaign_site_source_body.additional_properties = d
        return create_campaign_site_source_body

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
