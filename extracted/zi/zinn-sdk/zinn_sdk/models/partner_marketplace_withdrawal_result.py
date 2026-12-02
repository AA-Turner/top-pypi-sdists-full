from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.partner_marketplace_withdrawal_result_announce import PartnerMarketplaceWithdrawalResultAnnounce

T = TypeVar("T", bound="PartnerMarketplaceWithdrawalResult")


@_attrs_define
class PartnerMarketplaceWithdrawalResult:
    """
    Attributes:
        archived (list[str]):
        already_gone (list[str]):
        unknown (list[str]):
        purged_urls (int):
        purge_ok (bool):
        indexnow_urls (int):
        announce (PartnerMarketplaceWithdrawalResultAnnounce): How the purge and IndexNow step runs: `workflow`
            (started, after the response), `inline` (done before the response; the counts above are its result) or `none`.
    """

    archived: list[str]
    already_gone: list[str]
    unknown: list[str]
    purged_urls: int
    purge_ok: bool
    indexnow_urls: int
    announce: PartnerMarketplaceWithdrawalResultAnnounce
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        archived = self.archived

        already_gone = self.already_gone

        unknown = self.unknown

        purged_urls = self.purged_urls

        purge_ok = self.purge_ok

        indexnow_urls = self.indexnow_urls

        announce = self.announce.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "archived": archived,
                "already_gone": already_gone,
                "unknown": unknown,
                "purged_urls": purged_urls,
                "purge_ok": purge_ok,
                "indexnow_urls": indexnow_urls,
                "announce": announce,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        archived = cast(list[str], d.pop("archived"))

        already_gone = cast(list[str], d.pop("already_gone"))

        unknown = cast(list[str], d.pop("unknown"))

        purged_urls = d.pop("purged_urls")

        purge_ok = d.pop("purge_ok")

        indexnow_urls = d.pop("indexnow_urls")

        announce = PartnerMarketplaceWithdrawalResultAnnounce(d.pop("announce"))

        partner_marketplace_withdrawal_result = cls(
            archived=archived,
            already_gone=already_gone,
            unknown=unknown,
            purged_urls=purged_urls,
            purge_ok=purge_ok,
            indexnow_urls=indexnow_urls,
            announce=announce,
        )

        partner_marketplace_withdrawal_result.additional_properties = d
        return partner_marketplace_withdrawal_result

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
