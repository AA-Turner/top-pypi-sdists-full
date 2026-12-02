from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.translation_status import TranslationStatus
from ..types import UNSET, Unset

T = TypeVar("T", bound="TranslationBundleEntry")


@_attrs_define
class TranslationBundleEntry:
    """
    Attributes:
        text (str): The translated text. Present (non-empty) whatever the `status` — a `stale` entry serves its last-
            good translation.
        status (TranslationStatus): Per-locale state of one source string. `stale` means the source changed since this
            locale was translated — the previous text is still available and is still served (see `getTranslationBundle`).
            Example: up_to_date.
        current (bool | Unset): True when `text` translates the CURRENT source (the row's source hash equals the
            string's). A `stale` entry that is `current` was re-queued for quality, not because the English changed, so its
            text is still a correct translation and is servable; a non-current entry translates an older English and is not.
        source_hash (str | Unset): SHA-256 (hex, UTF-8) of the English source the engine holds for this field NOW — the
            hash `current` is judged against. A caller whose own source text hashes differently is looking at translations
            of another wording (for example a branch whose changed string a register from `main` put back):
            `scripts/i18n-sync.mjs` re-registers its own English and never exports those rows as finished. Example:
            9f86d081884c7d659a2feaa0c55ad015a3bf4f1b2b0b822cd15d6c15b0f00a08.
        translated_at (datetime.datetime | None | Unset): When `text` became this row's translation (null when it never
            had one). The repo export keeps a committed translation of the SAME English that was committed after this time
            instead of overwriting it, and hands it back through `POST /v1/i18n/repo-translations` (i18n fix A, 2026-10-16).
        person_owned (bool | Unset): True when a person or the repository wrote `text` for the CURRENT source (a human
            author is recorded and `current` holds): no machine translation replaces it until the English changes. False =
            the machine wrote it. The repo export keeps a committed translation authored after its English over a later
            MACHINE re-translation, never over a person's edit, and names every such key in an ops alert (GP-WORDING,
            2026-11-09).
    """

    text: str
    status: TranslationStatus
    current: bool | Unset = UNSET
    source_hash: str | Unset = UNSET
    translated_at: datetime.datetime | None | Unset = UNSET
    person_owned: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        text = self.text

        status = self.status.value

        current = self.current

        source_hash = self.source_hash

        translated_at: None | str | Unset
        if isinstance(self.translated_at, Unset):
            translated_at = UNSET
        elif isinstance(self.translated_at, datetime.datetime):
            translated_at = self.translated_at.isoformat()
        else:
            translated_at = self.translated_at

        person_owned = self.person_owned

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "text": text,
                "status": status,
            }
        )
        if current is not UNSET:
            field_dict["current"] = current
        if source_hash is not UNSET:
            field_dict["source_hash"] = source_hash
        if translated_at is not UNSET:
            field_dict["translated_at"] = translated_at
        if person_owned is not UNSET:
            field_dict["person_owned"] = person_owned

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        text = d.pop("text")

        status = TranslationStatus(d.pop("status"))

        current = d.pop("current", UNSET)

        source_hash = d.pop("source_hash", UNSET)

        def _parse_translated_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                translated_at_type_0 = datetime.datetime.fromisoformat(data)

                return translated_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        translated_at = _parse_translated_at(d.pop("translated_at", UNSET))

        person_owned = d.pop("person_owned", UNSET)

        translation_bundle_entry = cls(
            text=text,
            status=status,
            current=current,
            source_hash=source_hash,
            translated_at=translated_at,
            person_owned=person_owned,
        )

        translation_bundle_entry.additional_properties = d
        return translation_bundle_entry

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
