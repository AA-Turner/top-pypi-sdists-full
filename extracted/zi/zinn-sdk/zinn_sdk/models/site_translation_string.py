from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="SiteTranslationString")


@_attrs_define
class SiteTranslationString:
    """
    Attributes:
        id (UUID): UUIDv7 identifier — sortable by creation time. Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        locale (str):
        document (str): The page or post, as `<type>:<id>`.
        field (str):
        source_text (str):
        text (str):
        status (str):
        corrected_at (datetime.datetime | None):
    """

    id: UUID
    locale: str
    document: str
    field: str
    source_text: str
    text: str
    status: str
    corrected_at: datetime.datetime | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        locale = self.locale

        document = self.document

        field = self.field

        source_text = self.source_text

        text = self.text

        status = self.status

        corrected_at: None | str
        if isinstance(self.corrected_at, datetime.datetime):
            corrected_at = self.corrected_at.isoformat()
        else:
            corrected_at = self.corrected_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "locale": locale,
                "document": document,
                "field": field,
                "source_text": source_text,
                "text": text,
                "status": status,
                "corrected_at": corrected_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        locale = d.pop("locale")

        document = d.pop("document")

        field = d.pop("field")

        source_text = d.pop("source_text")

        text = d.pop("text")

        status = d.pop("status")

        def _parse_corrected_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                corrected_at_type_0 = datetime.datetime.fromisoformat(data)

                return corrected_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        corrected_at = _parse_corrected_at(d.pop("corrected_at"))

        site_translation_string = cls(
            id=id,
            locale=locale,
            document=document,
            field=field,
            source_text=source_text,
            text=text,
            status=status,
            corrected_at=corrected_at,
        )

        site_translation_string.additional_properties = d
        return site_translation_string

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
