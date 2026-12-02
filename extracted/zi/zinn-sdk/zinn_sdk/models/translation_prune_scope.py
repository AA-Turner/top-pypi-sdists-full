from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.translation_surface import TranslationSurface
from ..types import UNSET, Unset

T = TypeVar("T", bound="TranslationPruneScope")


@_attrs_define
class TranslationPruneScope:
    """Retire every registered source inside this scope that is NOT named in `items` — the de-registration path (#735).
    Without it, a key deleted from the caller's catalogue leaves its `TranslatableString` and all 57 `Translation` rows
    behind for ever.
    ⛔ The scope is REQUIRED rather than a `prune: true` boolean, and that is the whole safety argument: the CMS posts
    one document per request, so a boolean would make every page save retire every *other* page's strings. Naming the
    scope means a prune can only affect rows the caller has just enumerated completely, and a mis-scoped request deletes
    nothing instead of everything.

    **A RE-KEY IS FREE (#4131).** A retiring source whose `source_text` is byte-identical to a surviving one in the same
    scope hands its finished translations over instead of taking them to the grave — so a field that changes KEY without
    changing its WORDING is not re-translated into 57 locales and not re-billed. Adoption is deliberately conservative
    and silent when it cannot be certain: it fills only locales the survivor has not already finished, moves only
    `up_to_date` rows, and does nothing at all when two SURVIVING keys want the same text, because there is then no
    basis to prefer either. Several *retiring* rows sharing the text is not ambiguity — they are generations of one
    field, so the richest is adopted. A genuine content edit has a different hash, finds no candidate, and re-translates
    exactly as it should.

        Attributes:
            surface (TranslationSurface): What kind of content a source string is. Drives the admin Translation Status
                coverage matrix and lets a caller fetch only the surfaces it renders (docs/28). `admin_ui` is the staff
                console's catalogue and the one surface translated into a SUBSET of the enabled locales — Arabic only, because
                the admin console ships `en` + `ar` (docs/759). Example: page.
            object_ref (str): Opaque reference to the owning entity, conventionally `<kind>:<id>` — e.g.
                `kb_article:0190f1a2-…` or `page:pricing`. The engine never parses it; it is the caller's join key back to its
                own content. Example: page:pricing.
            expected_fields (list[str]): The COMPLETE set of field names this scope should contain. Anything registered in
                the scope and absent from this list is retired.
                ⛔ Stated explicitly rather than inferred from `items`, because `POST /v1/i18n/sources` is capped at 200 items
                and a real catalogue is larger — inferring the keep-list from a single batch would retire everything the *other*
                batches just registered. Being explicit also makes the destructive intent legible in the request rather than
                emergent from what the caller happened to omit.
                ⛔ `maxItems` is a backstop, not a shaping choice: this list's length IS the catalogue's size, so it grows with
                the product. It was 10000, the dashboard catalogue crossed it on 2026-08-30, and `i18n-register` then failed on
                every push for 42 hours — no source registered, nothing marked stale, nothing re-translated, and nothing red on
                any PR. The client (`scripts/i18n-sync.mjs`) now refuses before it reaches this bound and warns at 80% of it, so
                the next breach is caught on the PR that causes it.
                ⭐ With `field_from`/`field_before` the list need only be complete for that RANGE, so a catalogue of any size is
                pruned in chunks and this bound is a per-request size, not a ceiling on the catalogue (2026-10-25).
            field_from (None | str | Unset): Optional lower bound (inclusive) of the field range this prune reaches, in
                code-point order. `null` or absent = open. With `field_before`, lets a caller send its keep-list in chunks whose
                half-open ranges tile the keyspace (first `field_from` and last `field_before` null), so every registered field
                falls in exactly one request. Every `expected_fields` entry must lie inside the range, or the request is a
                `422`.
            field_before (None | str | Unset): Optional upper bound (exclusive) of the field range, in code-point order.
                Must sort after `field_from` when both are given.
    """

    surface: TranslationSurface
    object_ref: str
    expected_fields: list[str]
    field_from: None | str | Unset = UNSET
    field_before: None | str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        surface = self.surface.value

        object_ref = self.object_ref

        expected_fields = self.expected_fields

        field_from: None | str | Unset
        if isinstance(self.field_from, Unset):
            field_from = UNSET
        else:
            field_from = self.field_from

        field_before: None | str | Unset
        if isinstance(self.field_before, Unset):
            field_before = UNSET
        else:
            field_before = self.field_before

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "surface": surface,
                "object_ref": object_ref,
                "expected_fields": expected_fields,
            }
        )
        if field_from is not UNSET:
            field_dict["field_from"] = field_from
        if field_before is not UNSET:
            field_dict["field_before"] = field_before

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        surface = TranslationSurface(d.pop("surface"))

        object_ref = d.pop("object_ref")

        expected_fields = cast(list[str], d.pop("expected_fields"))

        def _parse_field_from(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        field_from = _parse_field_from(d.pop("field_from", UNSET))

        def _parse_field_before(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        field_before = _parse_field_before(d.pop("field_before", UNSET))

        translation_prune_scope = cls(
            surface=surface,
            object_ref=object_ref,
            expected_fields=expected_fields,
            field_from=field_from,
            field_before=field_before,
        )

        translation_prune_scope.additional_properties = d
        return translation_prune_scope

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
