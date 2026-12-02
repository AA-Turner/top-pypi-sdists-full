from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="AdsAccountChecksReconcileStates")


@_attrs_define
class AdsAccountChecksReconcileStates:
    """
    Attributes:
        uploaded (int):
        processing (int):
        queued (int):
        refused (int):
        not_uploadable (int):
        no_ad_click (int):
    """

    uploaded: int
    processing: int
    queued: int
    refused: int
    not_uploadable: int
    no_ad_click: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        uploaded = self.uploaded

        processing = self.processing

        queued = self.queued

        refused = self.refused

        not_uploadable = self.not_uploadable

        no_ad_click = self.no_ad_click

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "uploaded": uploaded,
                "processing": processing,
                "queued": queued,
                "refused": refused,
                "not_uploadable": not_uploadable,
                "no_ad_click": no_ad_click,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        uploaded = d.pop("uploaded")

        processing = d.pop("processing")

        queued = d.pop("queued")

        refused = d.pop("refused")

        not_uploadable = d.pop("not_uploadable")

        no_ad_click = d.pop("no_ad_click")

        ads_account_checks_reconcile_states = cls(
            uploaded=uploaded,
            processing=processing,
            queued=queued,
            refused=refused,
            not_uploadable=not_uploadable,
            no_ad_click=no_ad_click,
        )

        ads_account_checks_reconcile_states.additional_properties = d
        return ads_account_checks_reconcile_states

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
