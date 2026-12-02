from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.store_consent_input_channel import StoreConsentInputChannel
from ..models.store_consent_input_purpose import StoreConsentInputPurpose
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.store_consent_input_evidence import StoreConsentInputEvidence


T = TypeVar("T", bound="StoreConsentInput")


@_attrs_define
class StoreConsentInput:
    """
    Attributes:
        phone (str): E.164.
        channel (StoreConsentInputChannel):
        purpose (StoreConsentInputPurpose):
        captured_at (datetime.datetime):
        ref (str | Unset): The order the tick was given on.
        withdrawn (bool | Unset):  Default: False.
        evidence (StoreConsentInputEvidence | Unset):
    """

    phone: str
    channel: StoreConsentInputChannel
    purpose: StoreConsentInputPurpose
    captured_at: datetime.datetime
    ref: str | Unset = UNSET
    withdrawn: bool | Unset = False
    evidence: StoreConsentInputEvidence | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        phone = self.phone

        channel = self.channel.value

        purpose = self.purpose.value

        captured_at = self.captured_at.isoformat()

        ref = self.ref

        withdrawn = self.withdrawn

        evidence: dict[str, Any] | Unset = UNSET
        if not isinstance(self.evidence, Unset):
            evidence = self.evidence.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "phone": phone,
                "channel": channel,
                "purpose": purpose,
                "captured_at": captured_at,
            }
        )
        if ref is not UNSET:
            field_dict["ref"] = ref
        if withdrawn is not UNSET:
            field_dict["withdrawn"] = withdrawn
        if evidence is not UNSET:
            field_dict["evidence"] = evidence

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.store_consent_input_evidence import StoreConsentInputEvidence  # noqa: PLC0415

        d = dict(src_dict)
        phone = d.pop("phone")

        channel = StoreConsentInputChannel(d.pop("channel"))

        purpose = StoreConsentInputPurpose(d.pop("purpose"))

        captured_at = datetime.datetime.fromisoformat(d.pop("captured_at"))

        ref = d.pop("ref", UNSET)

        withdrawn = d.pop("withdrawn", UNSET)

        _evidence = d.pop("evidence", UNSET)
        evidence: StoreConsentInputEvidence | Unset
        if isinstance(_evidence, Unset):
            evidence = UNSET
        else:
            evidence = StoreConsentInputEvidence.from_dict(_evidence)

        store_consent_input = cls(
            phone=phone,
            channel=channel,
            purpose=purpose,
            captured_at=captured_at,
            ref=ref,
            withdrawn=withdrawn,
            evidence=evidence,
        )

        store_consent_input.additional_properties = d
        return store_consent_input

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
