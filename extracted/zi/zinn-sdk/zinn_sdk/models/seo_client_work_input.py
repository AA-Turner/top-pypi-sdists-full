from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.seo_client_work_input_kind import SeoClientWorkInputKind
from ..types import UNSET, Unset

T = TypeVar("T", bound="SeoClientWorkInput")


@_attrs_define
class SeoClientWorkInput:
    """
    Attributes:
        kind (SeoClientWorkInputKind):
        url (str | Unset): Required for link_built and report_url.
        text (str | Unset): Required for onsite and note.
        done_on (datetime.date | Unset):
        month_no (int | Unset):
    """

    kind: SeoClientWorkInputKind
    url: str | Unset = UNSET
    text: str | Unset = UNSET
    done_on: datetime.date | Unset = UNSET
    month_no: int | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        kind = self.kind.value

        url = self.url

        text = self.text

        done_on: str | Unset = UNSET
        if not isinstance(self.done_on, Unset):
            done_on = self.done_on.isoformat()

        month_no = self.month_no

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "kind": kind,
            }
        )
        if url is not UNSET:
            field_dict["url"] = url
        if text is not UNSET:
            field_dict["text"] = text
        if done_on is not UNSET:
            field_dict["done_on"] = done_on
        if month_no is not UNSET:
            field_dict["month_no"] = month_no

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        kind = SeoClientWorkInputKind(d.pop("kind"))

        url = d.pop("url", UNSET)

        text = d.pop("text", UNSET)

        _done_on = d.pop("done_on", UNSET)
        done_on: datetime.date | Unset
        if isinstance(_done_on, Unset):
            done_on = UNSET
        else:
            done_on = datetime.date.fromisoformat(_done_on)

        month_no = d.pop("month_no", UNSET)

        seo_client_work_input = cls(
            kind=kind,
            url=url,
            text=text,
            done_on=done_on,
            month_no=month_no,
        )

        seo_client_work_input.additional_properties = d
        return seo_client_work_input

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
