from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.dns_record_live_state import DnsRecordLiveState

if TYPE_CHECKING:
    from ..models.dns_resolver_answer import DnsResolverAnswer


T = TypeVar("T", bound="DnsRecordLive")


@_attrs_define
class DnsRecordLive:
    """One record's live state for the public (P4-026).

    Attributes:
        record_id (str):
        fqdn (str): The fully qualified name that was asked. Example: www.example.com.
        type_ (str):  Example: A.
        state (DnsRecordLiveState):
        published (bool | None): Whether the authority holds the stored value; `null` when it cannot be judged.
        wait_seconds (int | None): When `spreading`, the longest remaining cache lifetime a public resolver reported
            (seconds); otherwise `null`.
        authoritative (DnsResolverAnswer):
        public (list[DnsResolverAnswer]):
        checked_at (datetime.datetime):
    """

    record_id: str
    fqdn: str
    type_: str
    state: DnsRecordLiveState
    published: bool | None
    wait_seconds: int | None
    authoritative: DnsResolverAnswer
    public: list[DnsResolverAnswer]
    checked_at: datetime.datetime
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        record_id = self.record_id

        fqdn = self.fqdn

        type_ = self.type_

        state = self.state.value

        published: bool | None
        published = self.published

        wait_seconds: int | None
        wait_seconds = self.wait_seconds

        authoritative = self.authoritative.to_dict()

        public = []
        for public_item_data in self.public:
            public_item = public_item_data.to_dict()
            public.append(public_item)

        checked_at = self.checked_at.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "record_id": record_id,
                "fqdn": fqdn,
                "type": type_,
                "state": state,
                "published": published,
                "wait_seconds": wait_seconds,
                "authoritative": authoritative,
                "public": public,
                "checked_at": checked_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.dns_resolver_answer import DnsResolverAnswer  # noqa: PLC0415

        d = dict(src_dict)
        record_id = d.pop("record_id")

        fqdn = d.pop("fqdn")

        type_ = d.pop("type")

        state = DnsRecordLiveState(d.pop("state"))

        def _parse_published(data: object) -> bool | None:
            if data is None:
                return data
            return cast(bool | None, data)

        published = _parse_published(d.pop("published"))

        def _parse_wait_seconds(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        wait_seconds = _parse_wait_seconds(d.pop("wait_seconds"))

        authoritative = DnsResolverAnswer.from_dict(d.pop("authoritative"))

        public = []
        _public = d.pop("public")
        for public_item_data in _public:
            public_item = DnsResolverAnswer.from_dict(public_item_data)

            public.append(public_item)

        checked_at = datetime.datetime.fromisoformat(d.pop("checked_at"))

        dns_record_live = cls(
            record_id=record_id,
            fqdn=fqdn,
            type_=type_,
            state=state,
            published=published,
            wait_seconds=wait_seconds,
            authoritative=authoritative,
            public=public,
            checked_at=checked_at,
        )

        dns_record_live.additional_properties = d
        return dns_record_live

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
