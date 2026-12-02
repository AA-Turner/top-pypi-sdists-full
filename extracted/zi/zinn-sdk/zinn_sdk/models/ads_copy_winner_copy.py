from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_copy_winner_copy_status import AdsCopyWinnerCopyStatus
from ..types import UNSET, Unset

T = TypeVar("T", bound="AdsCopyWinnerCopy")


@_attrs_define
class AdsCopyWinnerCopy:
    """
    Attributes:
        source_ad_id (str):
        ad_group (str):
        connection_id (UUID): The target connection (same org).
        campaign_id (str):
        language (str):
        status (AdsCopyWinnerCopyStatus):
        campaign (str | Unset):
        countries (list[str] | Unset):
        reason (str | Unset): Why it waits - noTranslation, tooLong, gateRefused, noStartBid.
        detail (list[str] | Unset):
        change_id (UUID | Unset):
        headlines (list[str] | Unset):
        descriptions (list[str] | Unset):
        keywords (list[str] | Unset):
    """

    source_ad_id: str
    ad_group: str
    connection_id: UUID
    campaign_id: str
    language: str
    status: AdsCopyWinnerCopyStatus
    campaign: str | Unset = UNSET
    countries: list[str] | Unset = UNSET
    reason: str | Unset = UNSET
    detail: list[str] | Unset = UNSET
    change_id: UUID | Unset = UNSET
    headlines: list[str] | Unset = UNSET
    descriptions: list[str] | Unset = UNSET
    keywords: list[str] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        source_ad_id = self.source_ad_id

        ad_group = self.ad_group

        connection_id = str(self.connection_id)

        campaign_id = self.campaign_id

        language = self.language

        status = self.status.value

        campaign = self.campaign

        countries: list[str] | Unset = UNSET
        if not isinstance(self.countries, Unset):
            countries = self.countries

        reason = self.reason

        detail: list[str] | Unset = UNSET
        if not isinstance(self.detail, Unset):
            detail = self.detail

        change_id: str | Unset = UNSET
        if not isinstance(self.change_id, Unset):
            change_id = str(self.change_id)

        headlines: list[str] | Unset = UNSET
        if not isinstance(self.headlines, Unset):
            headlines = self.headlines

        descriptions: list[str] | Unset = UNSET
        if not isinstance(self.descriptions, Unset):
            descriptions = self.descriptions

        keywords: list[str] | Unset = UNSET
        if not isinstance(self.keywords, Unset):
            keywords = self.keywords

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "source_ad_id": source_ad_id,
                "ad_group": ad_group,
                "connection_id": connection_id,
                "campaign_id": campaign_id,
                "language": language,
                "status": status,
            }
        )
        if campaign is not UNSET:
            field_dict["campaign"] = campaign
        if countries is not UNSET:
            field_dict["countries"] = countries
        if reason is not UNSET:
            field_dict["reason"] = reason
        if detail is not UNSET:
            field_dict["detail"] = detail
        if change_id is not UNSET:
            field_dict["change_id"] = change_id
        if headlines is not UNSET:
            field_dict["headlines"] = headlines
        if descriptions is not UNSET:
            field_dict["descriptions"] = descriptions
        if keywords is not UNSET:
            field_dict["keywords"] = keywords

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        source_ad_id = d.pop("source_ad_id")

        ad_group = d.pop("ad_group")

        connection_id = UUID(d.pop("connection_id"))

        campaign_id = d.pop("campaign_id")

        language = d.pop("language")

        status = AdsCopyWinnerCopyStatus(d.pop("status"))

        campaign = d.pop("campaign", UNSET)

        countries = cast(list[str], d.pop("countries", UNSET))

        reason = d.pop("reason", UNSET)

        detail = cast(list[str], d.pop("detail", UNSET))

        _change_id = d.pop("change_id", UNSET)
        change_id: UUID | Unset
        if isinstance(_change_id, Unset):
            change_id = UNSET
        else:
            change_id = UUID(_change_id)

        headlines = cast(list[str], d.pop("headlines", UNSET))

        descriptions = cast(list[str], d.pop("descriptions", UNSET))

        keywords = cast(list[str], d.pop("keywords", UNSET))

        ads_copy_winner_copy = cls(
            source_ad_id=source_ad_id,
            ad_group=ad_group,
            connection_id=connection_id,
            campaign_id=campaign_id,
            language=language,
            status=status,
            campaign=campaign,
            countries=countries,
            reason=reason,
            detail=detail,
            change_id=change_id,
            headlines=headlines,
            descriptions=descriptions,
            keywords=keywords,
        )

        ads_copy_winner_copy.additional_properties = d
        return ads_copy_winner_copy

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
