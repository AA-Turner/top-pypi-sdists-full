from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="MailResponder")


@_attrs_define
class MailResponder:
    """An auto-reply on one mailbox.

    Attributes:
        id (str): The mail backend's identifier - the handle `DELETE` needs.
        local (str): The part before the `@`.
        address (str): The mailbox this replies for.
        subject (str):
        content (str): The reply body.
        start_time (datetime.datetime | None): When the auto-reply starts. `null` when unscheduled (it replies from now
            on).

            ⭐ This used to be declared **"Opaque - do not parse, compare or render as a date"** (#664), out of a sound fear
            that a backend's internal format would leak into this contract. The remedy was backwards: it did not keep the
            vendor's format out, it put the vendor's format in and forbade anyone from reading it — which is why the
            scheduling feature was parked for a wave as unbuildable (D9246), a date picker being impossible against a field
            nobody was allowed to interpret. The format was never mysterious, only unmeasured. It is RFC 3339, the seam
            lives in the driver where every other vendor difference lives, and a future replacement mail backend cannot
            change what this schema says.
        end_time (datetime.datetime | None): When the auto-reply stops. `null` to run until switched off.
    """

    id: str
    local: str
    address: str
    subject: str
    content: str
    start_time: datetime.datetime | None
    end_time: datetime.datetime | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = self.id

        local = self.local

        address = self.address

        subject = self.subject

        content = self.content

        start_time: None | str
        if isinstance(self.start_time, datetime.datetime):
            start_time = self.start_time.isoformat()
        else:
            start_time = self.start_time

        end_time: None | str
        if isinstance(self.end_time, datetime.datetime):
            end_time = self.end_time.isoformat()
        else:
            end_time = self.end_time

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "local": local,
                "address": address,
                "subject": subject,
                "content": content,
                "start_time": start_time,
                "end_time": end_time,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = d.pop("id")

        local = d.pop("local")

        address = d.pop("address")

        subject = d.pop("subject")

        content = d.pop("content")

        def _parse_start_time(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                start_time_type_0 = datetime.datetime.fromisoformat(data)

                return start_time_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        start_time = _parse_start_time(d.pop("start_time"))

        def _parse_end_time(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                end_time_type_0 = datetime.datetime.fromisoformat(data)

                return end_time_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        end_time = _parse_end_time(d.pop("end_time"))

        mail_responder = cls(
            id=id,
            local=local,
            address=address,
            subject=subject,
            content=content,
            start_time=start_time,
            end_time=end_time,
        )

        mail_responder.additional_properties = d
        return mail_responder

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
