from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.seo_client_work_row_kind import SeoClientWorkRowKind

T = TypeVar("T", bound="SeoClientWorkRow")


@_attrs_define
class SeoClientWorkRow:
    """
    Attributes:
        id (UUID):
        month_no (int):
        kind (SeoClientWorkRowKind):
        url (str):
        text (str):
        done_on (datetime.date):
    """

    id: UUID
    month_no: int
    kind: SeoClientWorkRowKind
    url: str
    text: str
    done_on: datetime.date
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        month_no = self.month_no

        kind = self.kind.value

        url = self.url

        text = self.text

        done_on = self.done_on.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "month_no": month_no,
                "kind": kind,
                "url": url,
                "text": text,
                "done_on": done_on,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        month_no = d.pop("month_no")

        kind = SeoClientWorkRowKind(d.pop("kind"))

        url = d.pop("url")

        text = d.pop("text")

        done_on = datetime.date.fromisoformat(d.pop("done_on"))

        seo_client_work_row = cls(
            id=id,
            month_no=month_no,
            kind=kind,
            url=url,
            text=text,
            done_on=done_on,
        )

        seo_client_work_row.additional_properties = d
        return seo_client_work_row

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
