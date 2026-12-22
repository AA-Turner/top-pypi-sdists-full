from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.record_affiliate_click_body_ids import RecordAffiliateClickBodyIds


T = TypeVar("T", bound="RecordAffiliateClickBody")


@_attrs_define
class RecordAffiliateClickBody:
    """
    Attributes:
        ref (str): The referral code from `?ref=`.
        path (str | Unset): The landing path.
        referrer (str | Unset):
        visitor (str | Unset): A random id kept in the visitor's browser, used only to count a first touch.
        sub (str | Unset): The campaign link's sub-id (`utm_campaign` when `utm_source=affiliate`). When it names one of
            the affiliate's live links, the click counts against that link (AF-1-05).
        ids (RecordAffiliateClickBodyIds | Unset): AF-2-07: the publisher's own click ids on the visited URL. Only
            `subid1`, `subid2`, `subid3`, `aff_sub` and `irclickid` are kept, each only if it is 1 to 100 characters of `A-Z
            a-z 0-9 . _ ~ : -`; anything else is dropped.
    """

    ref: str
    path: str | Unset = UNSET
    referrer: str | Unset = UNSET
    visitor: str | Unset = UNSET
    sub: str | Unset = UNSET
    ids: RecordAffiliateClickBodyIds | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        ref = self.ref

        path = self.path

        referrer = self.referrer

        visitor = self.visitor

        sub = self.sub

        ids: dict[str, Any] | Unset = UNSET
        if not isinstance(self.ids, Unset):
            ids = self.ids.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "ref": ref,
            }
        )
        if path is not UNSET:
            field_dict["path"] = path
        if referrer is not UNSET:
            field_dict["referrer"] = referrer
        if visitor is not UNSET:
            field_dict["visitor"] = visitor
        if sub is not UNSET:
            field_dict["sub"] = sub
        if ids is not UNSET:
            field_dict["ids"] = ids

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.record_affiliate_click_body_ids import RecordAffiliateClickBodyIds  # noqa: PLC0415

        d = dict(src_dict)
        ref = d.pop("ref")

        path = d.pop("path", UNSET)

        referrer = d.pop("referrer", UNSET)

        visitor = d.pop("visitor", UNSET)

        sub = d.pop("sub", UNSET)

        _ids = d.pop("ids", UNSET)
        ids: RecordAffiliateClickBodyIds | Unset
        if isinstance(_ids, Unset):
            ids = UNSET
        else:
            ids = RecordAffiliateClickBodyIds.from_dict(_ids)

        record_affiliate_click_body = cls(
            ref=ref,
            path=path,
            referrer=referrer,
            visitor=visitor,
            sub=sub,
            ids=ids,
        )

        record_affiliate_click_body.additional_properties = d
        return record_affiliate_click_body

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
