from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.get_lead_store_share_feed_response_200_records_item import GetLeadStoreShareFeedResponse200RecordsItem
    from ..models.get_lead_store_share_feed_response_200_suppressed_reasons import (
        GetLeadStoreShareFeedResponse200SuppressedReasons,
    )


T = TypeVar("T", bound="GetLeadStoreShareFeedResponse200")


@_attrs_define
class GetLeadStoreShareFeedResponse200:
    """
    Attributes:
        as_of (datetime.datetime):
        count (int):
        next_ (None | str):
        resume (str):
        records (list[GetLeadStoreShareFeedResponse200RecordsItem]):
        suppressed (list[str]):
        suppressed_reasons (GetLeadStoreShareFeedResponse200SuppressedReasons): Address hash to the word on the stop
            list (replied, bounced, unsubscribed, complained, erased, or another word, which is also a stop), for every hash
            in `suppressed` that is on the list. A hash is sent again when a stronger wish replaces its word: keep the
            newest. A hash in `suppressed` without a word here is only withdrawn.
        suppressed_domains (list[str]): Every whole-domain stop, complete on every page (not by cursor), as the hex
            SHA-256 of `"domain:" + <registrable domain>` in lower case. Nobody at that domain is ever mailed, in any
            project: hash the registrable domain of your own lead's address and website and compare. Never compare these
            with address hashes.
        legal_desk_local_parts (list[str]): The legal/complaint-desk local parts (privacy, legal, dmca, gdpr, abuse...).
            An address whose local part (any +tag dropped) is on this list is never mailed and never sent to ZeroBounce, in
            any project; such leads are never in `records`.
    """

    as_of: datetime.datetime
    count: int
    next_: None | str
    resume: str
    records: list[GetLeadStoreShareFeedResponse200RecordsItem]
    suppressed: list[str]
    suppressed_reasons: GetLeadStoreShareFeedResponse200SuppressedReasons
    suppressed_domains: list[str]
    legal_desk_local_parts: list[str]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        as_of = self.as_of.isoformat()

        count = self.count

        next_: None | str
        next_ = self.next_

        resume = self.resume

        records = []
        for records_item_data in self.records:
            records_item = records_item_data.to_dict()
            records.append(records_item)

        suppressed = self.suppressed

        suppressed_reasons = self.suppressed_reasons.to_dict()

        suppressed_domains = self.suppressed_domains

        legal_desk_local_parts = self.legal_desk_local_parts

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "as_of": as_of,
                "count": count,
                "next": next_,
                "resume": resume,
                "records": records,
                "suppressed": suppressed,
                "suppressed_reasons": suppressed_reasons,
                "suppressed_domains": suppressed_domains,
                "legal_desk_local_parts": legal_desk_local_parts,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.get_lead_store_share_feed_response_200_records_item import (
            GetLeadStoreShareFeedResponse200RecordsItem,  # noqa: PLC0415
        )
        from ..models.get_lead_store_share_feed_response_200_suppressed_reasons import (
            GetLeadStoreShareFeedResponse200SuppressedReasons,  # noqa: PLC0415
        )

        d = dict(src_dict)
        as_of = datetime.datetime.fromisoformat(d.pop("as_of"))

        count = d.pop("count")

        def _parse_next_(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        next_ = _parse_next_(d.pop("next"))

        resume = d.pop("resume")

        records = []
        _records = d.pop("records")
        for records_item_data in _records:
            records_item = GetLeadStoreShareFeedResponse200RecordsItem.from_dict(records_item_data)

            records.append(records_item)

        suppressed = cast(list[str], d.pop("suppressed"))

        suppressed_reasons = GetLeadStoreShareFeedResponse200SuppressedReasons.from_dict(d.pop("suppressed_reasons"))

        suppressed_domains = cast(list[str], d.pop("suppressed_domains"))

        legal_desk_local_parts = cast(list[str], d.pop("legal_desk_local_parts"))

        get_lead_store_share_feed_response_200 = cls(
            as_of=as_of,
            count=count,
            next_=next_,
            resume=resume,
            records=records,
            suppressed=suppressed,
            suppressed_reasons=suppressed_reasons,
            suppressed_domains=suppressed_domains,
            legal_desk_local_parts=legal_desk_local_parts,
        )

        get_lead_store_share_feed_response_200.additional_properties = d
        return get_lead_store_share_feed_response_200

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
