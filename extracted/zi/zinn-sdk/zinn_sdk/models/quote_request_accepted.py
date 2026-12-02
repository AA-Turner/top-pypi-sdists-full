from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="QuoteRequestAccepted")


@_attrs_define
class QuoteRequestAccepted:
    """
    Attributes:
        reference (str): The short handle a human quotes back at us, e.g. `QR-2609-K7M3PX` for a quote or
            `CM-2609-K7M3PX` for a contact message. ⛔ Not sequential: a running number published to strangers leaks how much
            work we are winning, and nothing here needs one.
        status (str):
        attachments_stored (int):
        attachments_refused (None | str): Copy for the visitor when a file could not be attached, or `null`. ⛔ The
            enquiry was still accepted — see the endpoint description.
    """

    reference: str
    status: str
    attachments_stored: int
    attachments_refused: None | str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        reference = self.reference

        status = self.status

        attachments_stored = self.attachments_stored

        attachments_refused: None | str
        attachments_refused = self.attachments_refused

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "reference": reference,
                "status": status,
                "attachments_stored": attachments_stored,
                "attachments_refused": attachments_refused,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        reference = d.pop("reference")

        status = d.pop("status")

        attachments_stored = d.pop("attachments_stored")

        def _parse_attachments_refused(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        attachments_refused = _parse_attachments_refused(d.pop("attachments_refused"))

        quote_request_accepted = cls(
            reference=reference,
            status=status,
            attachments_stored=attachments_stored,
            attachments_refused=attachments_refused,
        )

        quote_request_accepted.additional_properties = d
        return quote_request_accepted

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
