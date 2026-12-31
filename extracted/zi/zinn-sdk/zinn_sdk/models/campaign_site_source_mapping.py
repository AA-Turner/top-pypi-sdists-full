from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.campaign_site_source_mapping_at import CampaignSiteSourceMappingAt
    from ..models.campaign_site_source_mapping_eav import CampaignSiteSourceMappingEav


T = TypeVar("T", bound="CampaignSiteSourceMapping")


@_attrs_define
class CampaignSiteSourceMapping:
    """Which table and columns of the site hold the people. `id` and either `email` or `json` are required; `json_*` name
    keys inside the JSON column; `eav` joins a key/value table (Gravity Forms). Every identifier is checked against the
    site's real schema.

        Attributes:
            table (str):
            id (str | Unset):
            email (str | Unset):
            first_name (str | Unset):
            last_name (str | Unset):
            name (str | Unset):
            consent (str | Unset):
            consent_yes (list[str] | Unset):
            submitted (str | Unset): A Google sheet's column with the time of the answer.
            at (CampaignSiteSourceMappingAt | Unset): Where each chosen column of a Google sheet was when it was connected.
            json (str | Unset):
            json_email (str | Unset):
            json_first_name (str | Unset):
            json_last_name (str | Unset):
            json_consent (str | Unset):
            skip_col (str | Unset):
            skip_values (list[str] | Unset):
            only_col (str | Unset): With `only_value`: read only the rows whose column equals the value (an SQL equality),
                for plugins that keep entries in a shared table (Ninja Forms, Flamingo: `posts` of one `post_type`).
            only_value (str | Unset):
            eav (CampaignSiteSourceMappingEav | Unset):
    """

    table: str
    id: str | Unset = UNSET
    email: str | Unset = UNSET
    first_name: str | Unset = UNSET
    last_name: str | Unset = UNSET
    name: str | Unset = UNSET
    consent: str | Unset = UNSET
    consent_yes: list[str] | Unset = UNSET
    submitted: str | Unset = UNSET
    at: CampaignSiteSourceMappingAt | Unset = UNSET
    json: str | Unset = UNSET
    json_email: str | Unset = UNSET
    json_first_name: str | Unset = UNSET
    json_last_name: str | Unset = UNSET
    json_consent: str | Unset = UNSET
    skip_col: str | Unset = UNSET
    skip_values: list[str] | Unset = UNSET
    only_col: str | Unset = UNSET
    only_value: str | Unset = UNSET
    eav: CampaignSiteSourceMappingEav | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        table = self.table

        id = self.id

        email = self.email

        first_name = self.first_name

        last_name = self.last_name

        name = self.name

        consent = self.consent

        consent_yes: list[str] | Unset = UNSET
        if not isinstance(self.consent_yes, Unset):
            consent_yes = self.consent_yes

        submitted = self.submitted

        at: dict[str, Any] | Unset = UNSET
        if not isinstance(self.at, Unset):
            at = self.at.to_dict()

        json = self.json

        json_email = self.json_email

        json_first_name = self.json_first_name

        json_last_name = self.json_last_name

        json_consent = self.json_consent

        skip_col = self.skip_col

        skip_values: list[str] | Unset = UNSET
        if not isinstance(self.skip_values, Unset):
            skip_values = self.skip_values

        only_col = self.only_col

        only_value = self.only_value

        eav: dict[str, Any] | Unset = UNSET
        if not isinstance(self.eav, Unset):
            eav = self.eav.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "table": table,
            }
        )
        if id is not UNSET:
            field_dict["id"] = id
        if email is not UNSET:
            field_dict["email"] = email
        if first_name is not UNSET:
            field_dict["first_name"] = first_name
        if last_name is not UNSET:
            field_dict["last_name"] = last_name
        if name is not UNSET:
            field_dict["name"] = name
        if consent is not UNSET:
            field_dict["consent"] = consent
        if consent_yes is not UNSET:
            field_dict["consent_yes"] = consent_yes
        if submitted is not UNSET:
            field_dict["submitted"] = submitted
        if at is not UNSET:
            field_dict["at"] = at
        if json is not UNSET:
            field_dict["json"] = json
        if json_email is not UNSET:
            field_dict["json_email"] = json_email
        if json_first_name is not UNSET:
            field_dict["json_first_name"] = json_first_name
        if json_last_name is not UNSET:
            field_dict["json_last_name"] = json_last_name
        if json_consent is not UNSET:
            field_dict["json_consent"] = json_consent
        if skip_col is not UNSET:
            field_dict["skip_col"] = skip_col
        if skip_values is not UNSET:
            field_dict["skip_values"] = skip_values
        if only_col is not UNSET:
            field_dict["only_col"] = only_col
        if only_value is not UNSET:
            field_dict["only_value"] = only_value
        if eav is not UNSET:
            field_dict["eav"] = eav

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.campaign_site_source_mapping_at import CampaignSiteSourceMappingAt  # noqa: PLC0415
        from ..models.campaign_site_source_mapping_eav import CampaignSiteSourceMappingEav  # noqa: PLC0415

        d = dict(src_dict)
        table = d.pop("table")

        id = d.pop("id", UNSET)

        email = d.pop("email", UNSET)

        first_name = d.pop("first_name", UNSET)

        last_name = d.pop("last_name", UNSET)

        name = d.pop("name", UNSET)

        consent = d.pop("consent", UNSET)

        consent_yes = cast(list[str], d.pop("consent_yes", UNSET))

        submitted = d.pop("submitted", UNSET)

        _at = d.pop("at", UNSET)
        at: CampaignSiteSourceMappingAt | Unset
        if isinstance(_at, Unset):
            at = UNSET
        else:
            at = CampaignSiteSourceMappingAt.from_dict(_at)

        json = d.pop("json", UNSET)

        json_email = d.pop("json_email", UNSET)

        json_first_name = d.pop("json_first_name", UNSET)

        json_last_name = d.pop("json_last_name", UNSET)

        json_consent = d.pop("json_consent", UNSET)

        skip_col = d.pop("skip_col", UNSET)

        skip_values = cast(list[str], d.pop("skip_values", UNSET))

        only_col = d.pop("only_col", UNSET)

        only_value = d.pop("only_value", UNSET)

        _eav = d.pop("eav", UNSET)
        eav: CampaignSiteSourceMappingEav | Unset
        if isinstance(_eav, Unset):
            eav = UNSET
        else:
            eav = CampaignSiteSourceMappingEav.from_dict(_eav)

        campaign_site_source_mapping = cls(
            table=table,
            id=id,
            email=email,
            first_name=first_name,
            last_name=last_name,
            name=name,
            consent=consent,
            consent_yes=consent_yes,
            submitted=submitted,
            at=at,
            json=json,
            json_email=json_email,
            json_first_name=json_first_name,
            json_last_name=json_last_name,
            json_consent=json_consent,
            skip_col=skip_col,
            skip_values=skip_values,
            only_col=only_col,
            only_value=only_value,
            eav=eav,
        )

        campaign_site_source_mapping.additional_properties = d
        return campaign_site_source_mapping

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
