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
        contact_list_id (UUID):
        site_id (UUID | Unset): A site you host. Exactly one of `site_id` or `connection_id`.
        connection_id (UUID | Unset): A connected external database (`/v1/email-marketing/db-connections`). Exactly one
            of `site_id` or `connection_id`.
        kind (CreateCampaignSiteSourceBodyKind | Unset): `site_forms` (a hosted site only): the site's platform form
            handler. A submission whose visitor ticked the site's own `_subscribe` box joins the list as it arrives; nothing
            is read on a schedule, `mapping` is not needed (it is required for every other kind). `google_sheet`: the answer
            sheet of a Google Form, by `sheet_url` instead of a site.
        sheet_url (str | Unset): The Google sheet's address, for `google_sheet` only. The sheet must belong to the
            signed-in person.
        tab_id (int | Unset): The sheet's tab, from `inspectCampaignSheet`; the tab in the link, else the first, when
            absent.
        mapping (CampaignSiteSourceMapping | Unset): Which table and columns of the site hold the people. `id` and
            either `email` or `json` are required; `json_*` name keys inside the JSON column; `eav` joins a key/value table
            (Gravity Forms). Every identifier is checked against the site's real schema.
    """

    contact_list_id: UUID
    site_id: UUID | Unset = UNSET
    connection_id: UUID | Unset = UNSET
    kind: CreateCampaignSiteSourceBodyKind | Unset = UNSET
    sheet_url: str | Unset = UNSET
    tab_id: int | Unset = UNSET
    mapping: CampaignSiteSourceMapping | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        contact_list_id = str(self.contact_list_id)

        site_id: str | Unset = UNSET
        if not isinstance(self.site_id, Unset):
            site_id = str(self.site_id)

        connection_id: str | Unset = UNSET
        if not isinstance(self.connection_id, Unset):
            connection_id = str(self.connection_id)

        kind: str | Unset = UNSET
        if not isinstance(self.kind, Unset):
            kind = self.kind.value

        sheet_url = self.sheet_url

        tab_id = self.tab_id

        mapping: dict[str, Any] | Unset = UNSET
        if not isinstance(self.mapping, Unset):
            mapping = self.mapping.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "contact_list_id": contact_list_id,
            }
        )
        if site_id is not UNSET:
            field_dict["site_id"] = site_id
        if connection_id is not UNSET:
            field_dict["connection_id"] = connection_id
        if kind is not UNSET:
            field_dict["kind"] = kind
        if sheet_url is not UNSET:
            field_dict["sheet_url"] = sheet_url
        if tab_id is not UNSET:
            field_dict["tab_id"] = tab_id
        if mapping is not UNSET:
            field_dict["mapping"] = mapping

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.campaign_site_source_mapping import CampaignSiteSourceMapping  # noqa: PLC0415

        d = dict(src_dict)
        contact_list_id = UUID(d.pop("contact_list_id"))

        _site_id = d.pop("site_id", UNSET)
        site_id: UUID | Unset
        if isinstance(_site_id, Unset):
            site_id = UNSET
        else:
            site_id = UUID(_site_id)

        _connection_id = d.pop("connection_id", UNSET)
        connection_id: UUID | Unset
        if isinstance(_connection_id, Unset):
            connection_id = UNSET
        else:
            connection_id = UUID(_connection_id)

        _kind = d.pop("kind", UNSET)
        kind: CreateCampaignSiteSourceBodyKind | Unset
        if isinstance(_kind, Unset):
            kind = UNSET
        else:
            kind = CreateCampaignSiteSourceBodyKind(_kind)

        sheet_url = d.pop("sheet_url", UNSET)

        tab_id = d.pop("tab_id", UNSET)

        _mapping = d.pop("mapping", UNSET)
        mapping: CampaignSiteSourceMapping | Unset
        if isinstance(_mapping, Unset):
            mapping = UNSET
        else:
            mapping = CampaignSiteSourceMapping.from_dict(_mapping)

        create_campaign_site_source_body = cls(
            contact_list_id=contact_list_id,
            site_id=site_id,
            connection_id=connection_id,
            kind=kind,
            sheet_url=sheet_url,
            tab_id=tab_id,
            mapping=mapping,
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
