from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="TranslationFailure")


@_attrs_define
class TranslationFailure:
    """One (string, locale) pair that failed, with everything needed to decide what to do about it — without opening a
    database.

        Attributes:
            id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
                0190f1a2-3b4c-7d8e-9f01-234567890abc.
            locale (str):
            surface (str):
            object_ref (str):
            field (str):
            source_text (str): The English source. Carried because the reason is usually only legible next to it — `byte-
                identical` means nothing until you can see that the source was `Zinn Digital®`.
            last_error (str): The stored exception, never truncated away to a status code.
            updated_at (datetime.datetime):
            parked (bool | Unset): True when the row has STOPPED retrying: the quality checks refused the machine's answer
                on content three times in a row, so it was parked for a person (review reason `repeated_rejection`) instead of
                costing a model call every backoff period for ever (Q85). Translate it in the human queue, or fix the check or
                glossary entry `last_error` names and retry it from here — a retry re-queues it with fresh counters. A row that
                is not parked is still being retried by the machine, with a growing backoff.
    """

    id: UUID
    locale: str
    surface: str
    object_ref: str
    field: str
    source_text: str
    last_error: str
    updated_at: datetime.datetime
    parked: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        locale = self.locale

        surface = self.surface

        object_ref = self.object_ref

        field = self.field

        source_text = self.source_text

        last_error = self.last_error

        updated_at = self.updated_at.isoformat()

        parked = self.parked

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "locale": locale,
                "surface": surface,
                "object_ref": object_ref,
                "field": field,
                "source_text": source_text,
                "last_error": last_error,
                "updated_at": updated_at,
            }
        )
        if parked is not UNSET:
            field_dict["parked"] = parked

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        locale = d.pop("locale")

        surface = d.pop("surface")

        object_ref = d.pop("object_ref")

        field = d.pop("field")

        source_text = d.pop("source_text")

        last_error = d.pop("last_error")

        updated_at = datetime.datetime.fromisoformat(d.pop("updated_at"))

        parked = d.pop("parked", UNSET)

        translation_failure = cls(
            id=id,
            locale=locale,
            surface=surface,
            object_ref=object_ref,
            field=field,
            source_text=source_text,
            last_error=last_error,
            updated_at=updated_at,
            parked=parked,
        )

        translation_failure.additional_properties = d
        return translation_failure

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
