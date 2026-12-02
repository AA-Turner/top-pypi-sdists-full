from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="SendAdsWordPressClicksBodyHitsItem")


@_attrs_define
class SendAdsWordPressClicksBodyHitsItem:
    """
    Attributes:
        at (datetime.datetime):
        ip (str):
        method (str | Unset):
        path (str | Unset):
        query (str | Unset):
        status (int | Unset):
        user_agent (str | Unset):
    """

    at: datetime.datetime
    ip: str
    method: str | Unset = UNSET
    path: str | Unset = UNSET
    query: str | Unset = UNSET
    status: int | Unset = UNSET
    user_agent: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        at = self.at.isoformat()

        ip = self.ip

        method = self.method

        path = self.path

        query = self.query

        status = self.status

        user_agent = self.user_agent

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "at": at,
                "ip": ip,
            }
        )
        if method is not UNSET:
            field_dict["method"] = method
        if path is not UNSET:
            field_dict["path"] = path
        if query is not UNSET:
            field_dict["query"] = query
        if status is not UNSET:
            field_dict["status"] = status
        if user_agent is not UNSET:
            field_dict["user_agent"] = user_agent

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        at = datetime.datetime.fromisoformat(d.pop("at"))

        ip = d.pop("ip")

        method = d.pop("method", UNSET)

        path = d.pop("path", UNSET)

        query = d.pop("query", UNSET)

        status = d.pop("status", UNSET)

        user_agent = d.pop("user_agent", UNSET)

        send_ads_word_press_clicks_body_hits_item = cls(
            at=at,
            ip=ip,
            method=method,
            path=path,
            query=query,
            status=status,
            user_agent=user_agent,
        )

        send_ads_word_press_clicks_body_hits_item.additional_properties = d
        return send_ads_word_press_clicks_body_hits_item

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
