from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.translation_surface import TranslationSurface
from ..types import UNSET, Unset

T = TypeVar("T", bound="TranslationNamespacePrune")


@_attrs_define
class TranslationNamespacePrune:
    """Retire every registered DOCUMENT under `ref_prefix` that is not named in `expected_refs`. `TranslationPruneScope`
    retires fields inside one document; this retires documents that have stopped existing.
    ⛔ The two are not interchangeable. A field that changes key is retired by the save hook that re-enumerates its
    document. A document that is deleted, renamed or moved to another collection never fires a save hook for its old ref
    and has no fields left to enumerate, so nothing could ever reach it. Measured on the live engine 2026-08-25, that
    gap held 266 dead sources and 15,162 translation rows under `page:legal/` after the legal pages moved into their own
    collection, and 12 more under `blogCategory:` after a re-key from numeric id to slug.
    ⛔⛔ A namespace may have SEVERAL producers. `page:` has three — the CMS pages collection, `scripts/register-home.mjs`
    and `scripts/register-pricing.mjs` — so a caller enumerating only its own documents would delete the other two.
    Enumerate against what the CONSUMER reads, never against what one producer writes.

        Attributes:
            ref_prefix (str): The `object_ref` namespace to prune, including its separator — e.g. `page:` or
                `blogCategory:`. Matched as a literal prefix. Example: blogCategory:.
            expected_refs (list[str]): The COMPLETE set of `object_ref`s that should exist under `ref_prefix`. Anything
                under the prefix and absent from this list is retired, with its `Translation` rows, by cascade.
                ⛔ May not be empty. An empty list is exactly what a caller that failed to read its own source produces, and the
                ambiguous value must never be the destructive one (§2.44).
            surfaces (list[TranslationSurface] | Unset): Restrict the prune to these surfaces. Omit only when one live set
                really governs every surface in the namespace — under `page:` it does not, because the document surfaces are
                keyed by the CMS document set while `slug` is keyed by the wider route registry.
    """

    ref_prefix: str
    expected_refs: list[str]
    surfaces: list[TranslationSurface] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        ref_prefix = self.ref_prefix

        expected_refs = self.expected_refs

        surfaces: list[str] | Unset = UNSET
        if not isinstance(self.surfaces, Unset):
            surfaces = []
            for surfaces_item_data in self.surfaces:
                surfaces_item = surfaces_item_data.value
                surfaces.append(surfaces_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "ref_prefix": ref_prefix,
                "expected_refs": expected_refs,
            }
        )
        if surfaces is not UNSET:
            field_dict["surfaces"] = surfaces

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        ref_prefix = d.pop("ref_prefix")

        expected_refs = cast(list[str], d.pop("expected_refs"))

        _surfaces = d.pop("surfaces", UNSET)
        surfaces: list[TranslationSurface] | Unset = UNSET
        if _surfaces is not UNSET:
            surfaces = []
            for surfaces_item_data in _surfaces:
                surfaces_item = TranslationSurface(surfaces_item_data)

                surfaces.append(surfaces_item)

        translation_namespace_prune = cls(
            ref_prefix=ref_prefix,
            expected_refs=expected_refs,
            surfaces=surfaces,
        )

        translation_namespace_prune.additional_properties = d
        return translation_namespace_prune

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
