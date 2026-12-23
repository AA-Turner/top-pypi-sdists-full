from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="GuestPostSiteSignals")


@_attrs_define
class GuestPostSiteSignals:
    """DA, TF, CF, spam score and monthly traffic, flat; null where not measured.

    Attributes:
        da (int | None | Unset):
        tf (int | None | Unset):
        cf (int | None | Unset):
        spam_score (int | None | Unset):
        traffic (int | None | Unset):
    """

    da: int | None | Unset = UNSET
    tf: int | None | Unset = UNSET
    cf: int | None | Unset = UNSET
    spam_score: int | None | Unset = UNSET
    traffic: int | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        da: int | None | Unset
        if isinstance(self.da, Unset):
            da = UNSET
        else:
            da = self.da

        tf: int | None | Unset
        if isinstance(self.tf, Unset):
            tf = UNSET
        else:
            tf = self.tf

        cf: int | None | Unset
        if isinstance(self.cf, Unset):
            cf = UNSET
        else:
            cf = self.cf

        spam_score: int | None | Unset
        if isinstance(self.spam_score, Unset):
            spam_score = UNSET
        else:
            spam_score = self.spam_score

        traffic: int | None | Unset
        if isinstance(self.traffic, Unset):
            traffic = UNSET
        else:
            traffic = self.traffic

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if da is not UNSET:
            field_dict["da"] = da
        if tf is not UNSET:
            field_dict["tf"] = tf
        if cf is not UNSET:
            field_dict["cf"] = cf
        if spam_score is not UNSET:
            field_dict["spam_score"] = spam_score
        if traffic is not UNSET:
            field_dict["traffic"] = traffic

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)

        def _parse_da(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        da = _parse_da(d.pop("da", UNSET))

        def _parse_tf(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        tf = _parse_tf(d.pop("tf", UNSET))

        def _parse_cf(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        cf = _parse_cf(d.pop("cf", UNSET))

        def _parse_spam_score(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        spam_score = _parse_spam_score(d.pop("spam_score", UNSET))

        def _parse_traffic(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        traffic = _parse_traffic(d.pop("traffic", UNSET))

        guest_post_site_signals = cls(
            da=da,
            tf=tf,
            cf=cf,
            spam_score=spam_score,
            traffic=traffic,
        )

        guest_post_site_signals.additional_properties = d
        return guest_post_site_signals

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
