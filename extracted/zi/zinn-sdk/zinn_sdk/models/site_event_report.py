from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="SiteEventReport")


@_attrs_define
class SiteEventReport:
    """The ingest webhook's acknowledgement. Deliberately says almost nothing — the caller is a WordPress plugin doing a
    fire-and-forget POST that discards the body, and anything richer would be a description of another tenant's data to
    whoever guessed a hostname.

        Attributes:
            accepted (bool):
            stored (int): How many rows were **new**. A duplicate delivery is accepted with `0` rather than refused:
                WordPress fires some of these hooks more than once per change and the POST is fire-and-forget, so replay safety
                lives in the database, not in the sender's manners.
    """

    accepted: bool
    stored: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        accepted = self.accepted

        stored = self.stored

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "accepted": accepted,
                "stored": stored,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        accepted = d.pop("accepted")

        stored = d.pop("stored")

        site_event_report = cls(
            accepted=accepted,
            stored=stored,
        )

        site_event_report.additional_properties = d
        return site_event_report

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
