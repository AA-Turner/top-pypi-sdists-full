from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.client_report_headline_better import ClientReportHeadlineBetter
from ..models.client_report_section_key import ClientReportSectionKey
from ..types import UNSET, Unset

T = TypeVar("T", bound="ClientReportHeadline")


@_attrs_define
class ClientReportHeadline:
    """
    Attributes:
        section (ClientReportSectionKey):
        key (str): The figure's stable key, e.g. `rank_top10`.
        value (float):
        of (int | None | Unset):
        better (ClientReportHeadlineBetter | Unset):
    """

    section: ClientReportSectionKey
    key: str
    value: float
    of: int | None | Unset = UNSET
    better: ClientReportHeadlineBetter | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        section = self.section.value

        key = self.key

        value = self.value

        of: int | None | Unset
        if isinstance(self.of, Unset):
            of = UNSET
        else:
            of = self.of

        better: str | Unset = UNSET
        if not isinstance(self.better, Unset):
            better = self.better.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "section": section,
                "key": key,
                "value": value,
            }
        )
        if of is not UNSET:
            field_dict["of"] = of
        if better is not UNSET:
            field_dict["better"] = better

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        section = ClientReportSectionKey(d.pop("section"))

        key = d.pop("key")

        value = d.pop("value")

        def _parse_of(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        of = _parse_of(d.pop("of", UNSET))

        _better = d.pop("better", UNSET)
        better: ClientReportHeadlineBetter | Unset
        if isinstance(_better, Unset):
            better = UNSET
        else:
            better = ClientReportHeadlineBetter(_better)

        client_report_headline = cls(
            section=section,
            key=key,
            value=value,
            of=of,
            better=better,
        )

        client_report_headline.additional_properties = d
        return client_report_headline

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
