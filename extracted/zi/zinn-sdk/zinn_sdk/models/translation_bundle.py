from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.translation_bundle_entries import TranslationBundleEntries


T = TypeVar("T", bound="TranslationBundle")


@_attrs_define
class TranslationBundle:
    """
    Attributes:
        locale (str): BCP-47 / ISO locale code from the language registry (docs/28). Example: en.
        generated_at (datetime.datetime): When this bundle was assembled (server time).
        entries (TranslationBundleEntries): `object_ref` -> `field` -> the translated entry. Entries with no text yet
            are omitted rather than returned blank. Example: {'page:pricing': {'title': {'text': 'Tarification', 'status':
            'up_to_date'}, 'body': {'text': 'Des forfaits pour…', 'status': 'stale'}}}.
        next_cursor (None | str | Unset): Pass back as `cursor` for the next page. `null` on the last page, and **absent
            entirely** unless the request opted into paging with `limit` or `cursor` — so a caller that never asked for
            pages cannot be handed a partial bundle it mistakes for the whole one.

            Deliberately distinct states: `null` means "this was the last page"; missing means "you did not ask for pages".
            A client that cannot tell those apart either stops one page early or loops forever, and on a translation export
            both look like success. Example: WyJ1aSIsImRhc2hib2FyZCIsIm5hdi5ibHVlcHJpbnRzIl0=.
    """

    locale: str
    generated_at: datetime.datetime
    entries: TranslationBundleEntries
    next_cursor: None | str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        locale = self.locale

        generated_at = self.generated_at.isoformat()

        entries = self.entries.to_dict()

        next_cursor: None | str | Unset
        if isinstance(self.next_cursor, Unset):
            next_cursor = UNSET
        else:
            next_cursor = self.next_cursor

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "locale": locale,
                "generated_at": generated_at,
                "entries": entries,
            }
        )
        if next_cursor is not UNSET:
            field_dict["next_cursor"] = next_cursor

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.translation_bundle_entries import TranslationBundleEntries  # noqa: PLC0415

        d = dict(src_dict)
        locale = d.pop("locale")

        generated_at = datetime.datetime.fromisoformat(d.pop("generated_at"))

        entries = TranslationBundleEntries.from_dict(d.pop("entries"))

        def _parse_next_cursor(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        next_cursor = _parse_next_cursor(d.pop("next_cursor", UNSET))

        translation_bundle = cls(
            locale=locale,
            generated_at=generated_at,
            entries=entries,
            next_cursor=next_cursor,
        )

        translation_bundle.additional_properties = d
        return translation_bundle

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
