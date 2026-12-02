from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.reseller_plugin_affiliate_programme import ResellerPluginAffiliateProgramme
    from ..models.reseller_plugin_affiliates_skipped_item import ResellerPluginAffiliatesSkippedItem
    from ..models.reseller_plugin_affiliates_without_programme_item import ResellerPluginAffiliatesWithoutProgrammeItem


T = TypeVar("T", bound="ResellerPluginAffiliates")


@_attrs_define
class ResellerPluginAffiliates:
    """
    Attributes:
        enabled (bool): False when Zinn® staff turned the Pro-plugin affiliate programmes off for this reseller (then
            `programmes` is empty). Commission already earned is never clawed back.
        complete (bool): False only when Freemius was asked about a product and could not answer (an HTTP error or no
            connection); the list may be short and a retry may help. No programme, or a product that cannot be checked,
            never makes it false.
        programmes (list[ResellerPluginAffiliateProgramme]):
        without_programme (list[ResellerPluginAffiliatesWithoutProgrammeItem]): Products Freemius answered for with no
            active, visible affiliate programme.
        skipped (list[ResellerPluginAffiliatesSkippedItem]): Products that were not asked, with why (`no_keys`, no key
            pair on the platform, e.g. a bundle).
    """

    enabled: bool
    complete: bool
    programmes: list[ResellerPluginAffiliateProgramme]
    without_programme: list[ResellerPluginAffiliatesWithoutProgrammeItem]
    skipped: list[ResellerPluginAffiliatesSkippedItem]

    def to_dict(self) -> dict[str, Any]:
        enabled = self.enabled

        complete = self.complete

        programmes = []
        for programmes_item_data in self.programmes:
            programmes_item = programmes_item_data.to_dict()
            programmes.append(programmes_item)

        without_programme = []
        for without_programme_item_data in self.without_programme:
            without_programme_item = without_programme_item_data.to_dict()
            without_programme.append(without_programme_item)

        skipped = []
        for skipped_item_data in self.skipped:
            skipped_item = skipped_item_data.to_dict()
            skipped.append(skipped_item)

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "enabled": enabled,
                "complete": complete,
                "programmes": programmes,
                "without_programme": without_programme,
                "skipped": skipped,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.reseller_plugin_affiliate_programme import ResellerPluginAffiliateProgramme  # noqa: PLC0415
        from ..models.reseller_plugin_affiliates_skipped_item import ResellerPluginAffiliatesSkippedItem  # noqa: PLC0415
        from ..models.reseller_plugin_affiliates_without_programme_item import (
            ResellerPluginAffiliatesWithoutProgrammeItem,  # noqa: PLC0415
        )

        d = dict(src_dict)
        enabled = d.pop("enabled")

        complete = d.pop("complete")

        programmes = []
        _programmes = d.pop("programmes")
        for programmes_item_data in _programmes:
            programmes_item = ResellerPluginAffiliateProgramme.from_dict(programmes_item_data)

            programmes.append(programmes_item)

        without_programme = []
        _without_programme = d.pop("without_programme")
        for without_programme_item_data in _without_programme:
            without_programme_item = ResellerPluginAffiliatesWithoutProgrammeItem.from_dict(without_programme_item_data)

            without_programme.append(without_programme_item)

        skipped = []
        _skipped = d.pop("skipped")
        for skipped_item_data in _skipped:
            skipped_item = ResellerPluginAffiliatesSkippedItem.from_dict(skipped_item_data)

            skipped.append(skipped_item)

        reseller_plugin_affiliates = cls(
            enabled=enabled,
            complete=complete,
            programmes=programmes,
            without_programme=without_programme,
            skipped=skipped,
        )

        return reseller_plugin_affiliates
