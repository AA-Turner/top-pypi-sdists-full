from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.translation_namespace_prune import TranslationNamespacePrune
    from ..models.translation_prune_scope import TranslationPruneScope
    from ..models.translation_source_item import TranslationSourceItem


T = TypeVar("T", bound="TranslationSourceBatch")


@_attrs_define
class TranslationSourceBatch:
    """A batch must register something, retire something, or both. A body with neither `items` nor a prune is a `422`: it
    would otherwise answer `200` with an empty result list, which is a reassuring success for a request that did nothing
    and is indistinguishable from a batch whose items were lost in transit (§2.44).

        Attributes:
            items (list[TranslationSourceItem] | Unset): The source fields to register. Capped at 500 per request (200 until
                2026-10-25) — a larger batch is a `422` telling the caller to split it.
                Optional so that a RETIREMENT-ONLY request is expressible: the repo-level orphan sweep sends `prune_namespace`
                and has nothing of its own to register, and inventing a filler item to carry a deletion is exactly the shape
                nobody reviews properly.
            prune (TranslationPruneScope | Unset): Retire every registered source inside this scope that is NOT named in
                `items` — the de-registration path (#735). Without it, a key deleted from the caller's catalogue leaves its
                `TranslatableString` and all 57 `Translation` rows behind for ever.
                ⛔ The scope is REQUIRED rather than a `prune: true` boolean, and that is the whole safety argument: the CMS
                posts one document per request, so a boolean would make every page save retire every *other* page's strings.
                Naming the scope means a prune can only affect rows the caller has just enumerated completely, and a mis-scoped
                request deletes nothing instead of everything.

                **A RE-KEY IS FREE (#4131).** A retiring source whose `source_text` is byte-identical to a surviving one in the
                same scope hands its finished translations over instead of taking them to the grave — so a field that changes
                KEY without changing its WORDING is not re-translated into 57 locales and not re-billed. Adoption is
                deliberately conservative and silent when it cannot be certain: it fills only locales the survivor has not
                already finished, moves only `up_to_date` rows, and does nothing at all when two SURVIVING keys want the same
                text, because there is then no basis to prefer either. Several *retiring* rows sharing the text is not ambiguity
                — they are generations of one field, so the richest is adopted. A genuine content edit has a different hash,
                finds no candidate, and re-translates exactly as it should.
            prune_namespace (TranslationNamespacePrune | Unset): Retire every registered DOCUMENT under `ref_prefix` that is
                not named in `expected_refs`. `TranslationPruneScope` retires fields inside one document; this retires documents
                that have stopped existing.
                ⛔ The two are not interchangeable. A field that changes key is retired by the save hook that re-enumerates its
                document. A document that is deleted, renamed or moved to another collection never fires a save hook for its old
                ref and has no fields left to enumerate, so nothing could ever reach it. Measured on the live engine 2026-08-25,
                that gap held 266 dead sources and 15,162 translation rows under `page:legal/` after the legal pages moved into
                their own collection, and 12 more under `blogCategory:` after a re-key from numeric id to slug.
                ⛔⛔ A namespace may have SEVERAL producers. `page:` has three — the CMS pages collection, `scripts/register-
                home.mjs` and `scripts/register-pricing.mjs` — so a caller enumerating only its own documents would delete the
                other two. Enumerate against what the CONSUMER reads, never against what one producer writes.
    """

    items: list[TranslationSourceItem] | Unset = UNSET
    prune: TranslationPruneScope | Unset = UNSET
    prune_namespace: TranslationNamespacePrune | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        items: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.items, Unset):
            items = []
            for items_item_data in self.items:
                items_item = items_item_data.to_dict()
                items.append(items_item)

        prune: dict[str, Any] | Unset = UNSET
        if not isinstance(self.prune, Unset):
            prune = self.prune.to_dict()

        prune_namespace: dict[str, Any] | Unset = UNSET
        if not isinstance(self.prune_namespace, Unset):
            prune_namespace = self.prune_namespace.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if items is not UNSET:
            field_dict["items"] = items
        if prune is not UNSET:
            field_dict["prune"] = prune
        if prune_namespace is not UNSET:
            field_dict["prune_namespace"] = prune_namespace

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.translation_namespace_prune import TranslationNamespacePrune  # noqa: PLC0415
        from ..models.translation_prune_scope import TranslationPruneScope  # noqa: PLC0415
        from ..models.translation_source_item import TranslationSourceItem  # noqa: PLC0415

        d = dict(src_dict)
        _items = d.pop("items", UNSET)
        items: list[TranslationSourceItem] | Unset = UNSET
        if _items is not UNSET:
            items = []
            for items_item_data in _items:
                items_item = TranslationSourceItem.from_dict(items_item_data)

                items.append(items_item)

        _prune = d.pop("prune", UNSET)
        prune: TranslationPruneScope | Unset
        if isinstance(_prune, Unset):
            prune = UNSET
        else:
            prune = TranslationPruneScope.from_dict(_prune)

        _prune_namespace = d.pop("prune_namespace", UNSET)
        prune_namespace: TranslationNamespacePrune | Unset
        if isinstance(_prune_namespace, Unset):
            prune_namespace = UNSET
        else:
            prune_namespace = TranslationNamespacePrune.from_dict(_prune_namespace)

        translation_source_batch = cls(
            items=items,
            prune=prune,
            prune_namespace=prune_namespace,
        )

        translation_source_batch.additional_properties = d
        return translation_source_batch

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
