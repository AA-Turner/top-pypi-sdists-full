from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="AdsAudienceCrmFeed")


@_attrs_define
class AdsAudienceCrmFeed:
    """za-95 (docs/1006 §72a): a Customer Match list filled from one of the customer's own CRM sources. People whose lead
    or deal is at one of `stages` join; a person who leaves those stages, or whose CRM consent field reads a refusal, is
    removed. The Customer Match attestation is this source's OWN (both consents, who and when) — never the CRM source's
    ad-measurement `consent_attested`. Until both are attested the CRM is not read for the list. Counts only, never a
    person.

        Attributes:
            source_id (UUID):
            stages (list[str]):
            attest_ad_user_data (bool):
            attest_ad_personalization (bool):
            attested (bool): Both attested
            attested_by (str):
            attested_at (datetime.datetime | None):
            last_fed_at (datetime.datetime | None):
            leads_read (int):
            joined (int):
            left (int):
            not_consented (int): Leads at a feed stage whose CRM consent field refused.
    """

    source_id: UUID
    stages: list[str]
    attest_ad_user_data: bool
    attest_ad_personalization: bool
    attested: bool
    attested_by: str
    attested_at: datetime.datetime | None
    last_fed_at: datetime.datetime | None
    leads_read: int
    joined: int
    left: int
    not_consented: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        source_id = str(self.source_id)

        stages = self.stages

        attest_ad_user_data = self.attest_ad_user_data

        attest_ad_personalization = self.attest_ad_personalization

        attested = self.attested

        attested_by = self.attested_by

        attested_at: None | str
        if isinstance(self.attested_at, datetime.datetime):
            attested_at = self.attested_at.isoformat()
        else:
            attested_at = self.attested_at

        last_fed_at: None | str
        if isinstance(self.last_fed_at, datetime.datetime):
            last_fed_at = self.last_fed_at.isoformat()
        else:
            last_fed_at = self.last_fed_at

        leads_read = self.leads_read

        joined = self.joined

        left = self.left

        not_consented = self.not_consented

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "source_id": source_id,
                "stages": stages,
                "attest_ad_user_data": attest_ad_user_data,
                "attest_ad_personalization": attest_ad_personalization,
                "attested": attested,
                "attested_by": attested_by,
                "attested_at": attested_at,
                "last_fed_at": last_fed_at,
                "leads_read": leads_read,
                "joined": joined,
                "left": left,
                "not_consented": not_consented,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        source_id = UUID(d.pop("source_id"))

        stages = cast(list[str], d.pop("stages"))

        attest_ad_user_data = d.pop("attest_ad_user_data")

        attest_ad_personalization = d.pop("attest_ad_personalization")

        attested = d.pop("attested")

        attested_by = d.pop("attested_by")

        def _parse_attested_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                attested_at_type_0 = datetime.datetime.fromisoformat(data)

                return attested_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        attested_at = _parse_attested_at(d.pop("attested_at"))

        def _parse_last_fed_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_fed_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_fed_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        last_fed_at = _parse_last_fed_at(d.pop("last_fed_at"))

        leads_read = d.pop("leads_read")

        joined = d.pop("joined")

        left = d.pop("left")

        not_consented = d.pop("not_consented")

        ads_audience_crm_feed = cls(
            source_id=source_id,
            stages=stages,
            attest_ad_user_data=attest_ad_user_data,
            attest_ad_personalization=attest_ad_personalization,
            attested=attested,
            attested_by=attested_by,
            attested_at=attested_at,
            last_fed_at=last_fed_at,
            leads_read=leads_read,
            joined=joined,
            left=left,
            not_consented=not_consented,
        )

        ads_audience_crm_feed.additional_properties = d
        return ads_audience_crm_feed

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
