from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..types import UNSET, Unset

T = TypeVar("T", bound="SiteTranslationRefresh")


@_attrs_define
class SiteTranslationRefresh:
    """What one re-read did. Every number is reported; none is inferred.

    Attributes:
        documents (int):
        words (int):
        fields_registered (int):
        fields_retired (int): Sources removed because the site no longer has them. Reported rather than silent: a
            destructive step that says nothing is indistinguishable from one that did nothing.
        skipped_not_in_good_standing (bool | Unset): §2.46 — counted and surfaced, never silent. `documents: 0` because
            the account is on hold looks identical to a pass that could not see any work.
        refused (str | Unset): Why nothing was read, empty when it was.
        copies_queued (bool | Unset): True for a hosted static or PHP site: the translated page copies are being rebuilt
            in the background and the counts above are zero until they land.
    """

    documents: int
    words: int
    fields_registered: int
    fields_retired: int
    skipped_not_in_good_standing: bool | Unset = UNSET
    refused: str | Unset = UNSET
    copies_queued: bool | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        documents = self.documents

        words = self.words

        fields_registered = self.fields_registered

        fields_retired = self.fields_retired

        skipped_not_in_good_standing = self.skipped_not_in_good_standing

        refused = self.refused

        copies_queued = self.copies_queued

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "documents": documents,
                "words": words,
                "fields_registered": fields_registered,
                "fields_retired": fields_retired,
            }
        )
        if skipped_not_in_good_standing is not UNSET:
            field_dict["skipped_not_in_good_standing"] = skipped_not_in_good_standing
        if refused is not UNSET:
            field_dict["refused"] = refused
        if copies_queued is not UNSET:
            field_dict["copies_queued"] = copies_queued

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        documents = d.pop("documents")

        words = d.pop("words")

        fields_registered = d.pop("fields_registered")

        fields_retired = d.pop("fields_retired")

        skipped_not_in_good_standing = d.pop("skipped_not_in_good_standing", UNSET)

        refused = d.pop("refused", UNSET)

        copies_queued = d.pop("copies_queued", UNSET)

        site_translation_refresh = cls(
            documents=documents,
            words=words,
            fields_registered=fields_registered,
            fields_retired=fields_retired,
            skipped_not_in_good_standing=skipped_not_in_good_standing,
            refused=refused,
            copies_queued=copies_queued,
        )

        return site_translation_refresh
