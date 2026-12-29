from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.acquisition_touch_request_latest import AcquisitionTouchRequestLatest
    from ..models.acquisition_touch_request_touch import AcquisitionTouchRequestTouch


T = TypeVar("T", bound="AcquisitionTouchRequest")


@_attrs_define
class AcquisitionTouchRequest:
    """
    Attributes:
        touch (AcquisitionTouchRequestTouch): Captured on landing. Kept keys: utm_source, utm_medium, utm_campaign,
            utm_term, utm_content, gclid, gbraid, wbraid, fbclid, ttclid, msclkid, twclid (a malformed twclid is dropped),
            oppref, ref, zd_vid, referrer_host, landing_page, first_seen (epoch seconds, only within the last 400 days;
            context only, never a touch on its own), and entry (only the value `direct`). Others are dropped, including
            method, which only the server writes.
        org_id (UUID | Unset): The org to record against; optional when the caller owns exactly one.
        device_id (str | Unset): A random id of this browser, the one the free-trial calls send. Stored only as a keyed
            hash; recognises a blocked account that signs up again.
        latest (AcquisitionTouchRequestLatest | Unset): The campaign the visitor landed with most recently (the
            marketing edge's zinn_camp slot: the UTM parameters and landing_page), sent when it differs from `touch`.
            `touch` can still become the first touch; this becomes the last touch. Same kept keys as `touch`.
    """

    touch: AcquisitionTouchRequestTouch
    org_id: UUID | Unset = UNSET
    device_id: str | Unset = UNSET
    latest: AcquisitionTouchRequestLatest | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        touch = self.touch.to_dict()

        org_id: str | Unset = UNSET
        if not isinstance(self.org_id, Unset):
            org_id = str(self.org_id)

        device_id = self.device_id

        latest: dict[str, Any] | Unset = UNSET
        if not isinstance(self.latest, Unset):
            latest = self.latest.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "touch": touch,
            }
        )
        if org_id is not UNSET:
            field_dict["org_id"] = org_id
        if device_id is not UNSET:
            field_dict["device_id"] = device_id
        if latest is not UNSET:
            field_dict["latest"] = latest

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.acquisition_touch_request_latest import AcquisitionTouchRequestLatest  # noqa: PLC0415
        from ..models.acquisition_touch_request_touch import AcquisitionTouchRequestTouch  # noqa: PLC0415

        d = dict(src_dict)
        touch = AcquisitionTouchRequestTouch.from_dict(d.pop("touch"))

        _org_id = d.pop("org_id", UNSET)
        org_id: UUID | Unset
        if isinstance(_org_id, Unset):
            org_id = UNSET
        else:
            org_id = UUID(_org_id)

        device_id = d.pop("device_id", UNSET)

        _latest = d.pop("latest", UNSET)
        latest: AcquisitionTouchRequestLatest | Unset
        if isinstance(_latest, Unset):
            latest = UNSET
        else:
            latest = AcquisitionTouchRequestLatest.from_dict(_latest)

        acquisition_touch_request = cls(
            touch=touch,
            org_id=org_id,
            device_id=device_id,
            latest=latest,
        )

        acquisition_touch_request.additional_properties = d
        return acquisition_touch_request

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
