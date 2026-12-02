from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.site_maker_disposition import SiteMakerDisposition
from ..models.site_maker_occupancy import SiteMakerOccupancy
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.site_maker_preview_renamed import SiteMakerPreviewRenamed


T = TypeVar("T", bound="SiteMakerPreview")


@_attrs_define
class SiteMakerPreview:
    """
    Attributes:
        disposition (SiteMakerDisposition): What to do with what is already on the destination. `add_to` keeps every
            existing byte, `revamp` replaces presentation and keeps content, `replace` is destructive and requires a typed
            confirmation and a completed backup. `wordpress` (offered only on a WordPress or WooCommerce site on our own
            hosting, and its default) builds the draft INSIDE WordPress: a block theme made from the design, one WordPress
            page per built page, the home page set as the front page. Nothing existing is deleted, the previous theme stays
            installed, and a full backup is taken first.
        occupancy (SiteMakerOccupancy): What is on a destination right now. ⛔ `unknown` is **not** `empty`: an empty
            destination is the one where overwriting is safe, so a destination we cannot read must never be reported as one.
        needs_backup (bool): Whether this publication would overwrite live files and therefore takes a full backup
            first. Keyed on what the publication does, so a `revamp` that overwrites real pages needs one just as a
            `replace` does.
        needs_confirmation (bool):
        occupancy_detail (str | Unset):
        confirm_with (str | Unset): The exact hostname the customer must type to confirm a `replace`.
        kept (int | Unset):
        added (list[str] | Unset):
        overwritten (list[str] | Unset): Existing paths this publication would not preserve. Empty for `add_to` by
            construction.
        renamed (SiteMakerPreviewRenamed | Unset): Generated path → the name it will be written under to avoid a
            collision.
        total_files (int | Unset):
    """

    disposition: SiteMakerDisposition
    occupancy: SiteMakerOccupancy
    needs_backup: bool
    needs_confirmation: bool
    occupancy_detail: str | Unset = UNSET
    confirm_with: str | Unset = UNSET
    kept: int | Unset = UNSET
    added: list[str] | Unset = UNSET
    overwritten: list[str] | Unset = UNSET
    renamed: SiteMakerPreviewRenamed | Unset = UNSET
    total_files: int | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        disposition = self.disposition.value

        occupancy = self.occupancy.value

        needs_backup = self.needs_backup

        needs_confirmation = self.needs_confirmation

        occupancy_detail = self.occupancy_detail

        confirm_with = self.confirm_with

        kept = self.kept

        added: list[str] | Unset = UNSET
        if not isinstance(self.added, Unset):
            added = self.added

        overwritten: list[str] | Unset = UNSET
        if not isinstance(self.overwritten, Unset):
            overwritten = self.overwritten

        renamed: dict[str, Any] | Unset = UNSET
        if not isinstance(self.renamed, Unset):
            renamed = self.renamed.to_dict()

        total_files = self.total_files

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "disposition": disposition,
                "occupancy": occupancy,
                "needs_backup": needs_backup,
                "needs_confirmation": needs_confirmation,
            }
        )
        if occupancy_detail is not UNSET:
            field_dict["occupancy_detail"] = occupancy_detail
        if confirm_with is not UNSET:
            field_dict["confirm_with"] = confirm_with
        if kept is not UNSET:
            field_dict["kept"] = kept
        if added is not UNSET:
            field_dict["added"] = added
        if overwritten is not UNSET:
            field_dict["overwritten"] = overwritten
        if renamed is not UNSET:
            field_dict["renamed"] = renamed
        if total_files is not UNSET:
            field_dict["total_files"] = total_files

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.site_maker_preview_renamed import SiteMakerPreviewRenamed  # noqa: PLC0415

        d = dict(src_dict)
        disposition = SiteMakerDisposition(d.pop("disposition"))

        occupancy = SiteMakerOccupancy(d.pop("occupancy"))

        needs_backup = d.pop("needs_backup")

        needs_confirmation = d.pop("needs_confirmation")

        occupancy_detail = d.pop("occupancy_detail", UNSET)

        confirm_with = d.pop("confirm_with", UNSET)

        kept = d.pop("kept", UNSET)

        added = cast(list[str], d.pop("added", UNSET))

        overwritten = cast(list[str], d.pop("overwritten", UNSET))

        _renamed = d.pop("renamed", UNSET)
        renamed: SiteMakerPreviewRenamed | Unset
        if isinstance(_renamed, Unset):
            renamed = UNSET
        else:
            renamed = SiteMakerPreviewRenamed.from_dict(_renamed)

        total_files = d.pop("total_files", UNSET)

        site_maker_preview = cls(
            disposition=disposition,
            occupancy=occupancy,
            needs_backup=needs_backup,
            needs_confirmation=needs_confirmation,
            occupancy_detail=occupancy_detail,
            confirm_with=confirm_with,
            kept=kept,
            added=added,
            overwritten=overwritten,
            renamed=renamed,
            total_files=total_files,
        )

        site_maker_preview.additional_properties = d
        return site_maker_preview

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
