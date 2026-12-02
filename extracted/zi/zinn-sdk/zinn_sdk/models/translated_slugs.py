from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.translated_slugs_moves import TranslatedSlugsMoves
    from ..models.translated_slugs_slugs import TranslatedSlugsSlugs


T = TypeVar("T", bound="TranslatedSlugs")


@_attrs_define
class TranslatedSlugs:
    """
    Attributes:
        slugs (TranslatedSlugsSlugs): Canonical `object_ref` -> locale -> translated slug. A locale appears only when
            its slug is `up_to_date`; anything less settled is omitted and the caller falls back to the canonical URL.
            Example: {'page:pricing': {'fr': 'tarification', 'de': 'preise', 'ar': 'الأسعار'}}.
        moves (TranslatedSlugsMoves | Unset): Present only when a slug in this response was MOVED explicitly:
            `object_ref` -> locale -> the earlier spelling(s) it replaced. A published slug never changes on re-translation
            of unchanged English; only an explicit move (a collision or normalise repair, or `mark_translations_stale
            --move-slugs`) or a changed English moves it. The product-site export records these spellings so the old URL
            answers a 308 to the new one. Example: {'productsite:storeflips/sell': {'yo': ['ta-itaja-re']}}.
        next_cursor (None | str | Unset): Present only in paged mode (`limit` or `cursor` sent): the cursor for the next
            page, or `null` when this was the last one.
    """

    slugs: TranslatedSlugsSlugs
    moves: TranslatedSlugsMoves | Unset = UNSET
    next_cursor: None | str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        slugs = self.slugs.to_dict()

        moves: dict[str, Any] | Unset = UNSET
        if not isinstance(self.moves, Unset):
            moves = self.moves.to_dict()

        next_cursor: None | str | Unset
        if isinstance(self.next_cursor, Unset):
            next_cursor = UNSET
        else:
            next_cursor = self.next_cursor

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "slugs": slugs,
            }
        )
        if moves is not UNSET:
            field_dict["moves"] = moves
        if next_cursor is not UNSET:
            field_dict["next_cursor"] = next_cursor

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.translated_slugs_moves import TranslatedSlugsMoves  # noqa: PLC0415
        from ..models.translated_slugs_slugs import TranslatedSlugsSlugs  # noqa: PLC0415

        d = dict(src_dict)
        slugs = TranslatedSlugsSlugs.from_dict(d.pop("slugs"))

        _moves = d.pop("moves", UNSET)
        moves: TranslatedSlugsMoves | Unset
        if isinstance(_moves, Unset):
            moves = UNSET
        else:
            moves = TranslatedSlugsMoves.from_dict(_moves)

        def _parse_next_cursor(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        next_cursor = _parse_next_cursor(d.pop("next_cursor", UNSET))

        translated_slugs = cls(
            slugs=slugs,
            moves=moves,
            next_cursor=next_cursor,
        )

        translated_slugs.additional_properties = d
        return translated_slugs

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
