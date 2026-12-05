from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.domain_forward_reading_ineligible_reason_type_1 import DomainForwardReadingIneligibleReasonType1
from ..models.domain_forward_reading_ineligible_reason_type_2_type_1 import (
    DomainForwardReadingIneligibleReasonType2Type1,
)
from ..models.domain_forward_reading_ineligible_reason_type_3_type_1 import (
    DomainForwardReadingIneligibleReasonType3Type1,
)
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.domain_forward_reading_forward_type_0 import DomainForwardReadingForwardType0


T = TypeVar("T", bound="DomainForwardReading")


@_attrs_define
class DomainForwardReading:
    """
    Attributes:
        domain_id (UUID):
        eligible (bool):
        ineligible_reason (DomainForwardReadingIneligibleReasonType1 | DomainForwardReadingIneligibleReasonType2Type1 |
            DomainForwardReadingIneligibleReasonType3Type1 | None):
        forward (DomainForwardReadingForwardType0 | None):
        dns (str | Unset): PUT only: the holder pass outcome for the apex and `www` (`written`, `already`,
            `live_content`, `no_zone`, `failed`, `not_configured`).
    """

    domain_id: UUID
    eligible: bool
    ineligible_reason: (
        DomainForwardReadingIneligibleReasonType1
        | DomainForwardReadingIneligibleReasonType2Type1
        | DomainForwardReadingIneligibleReasonType3Type1
        | None
    )
    forward: DomainForwardReadingForwardType0 | None
    dns: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.domain_forward_reading_forward_type_0 import DomainForwardReadingForwardType0  # noqa: PLC0415

        domain_id = str(self.domain_id)

        eligible = self.eligible

        ineligible_reason: None | str
        if isinstance(self.ineligible_reason, DomainForwardReadingIneligibleReasonType1):
            ineligible_reason = self.ineligible_reason.value
        elif isinstance(self.ineligible_reason, DomainForwardReadingIneligibleReasonType2Type1):
            ineligible_reason = self.ineligible_reason.value
        elif isinstance(self.ineligible_reason, DomainForwardReadingIneligibleReasonType3Type1):
            ineligible_reason = self.ineligible_reason.value
        else:
            ineligible_reason = self.ineligible_reason

        forward: dict[str, Any] | None
        if isinstance(self.forward, DomainForwardReadingForwardType0):
            forward = self.forward.to_dict()
        else:
            forward = self.forward

        dns = self.dns

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "domain_id": domain_id,
                "eligible": eligible,
                "ineligible_reason": ineligible_reason,
                "forward": forward,
            }
        )
        if dns is not UNSET:
            field_dict["dns"] = dns

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.domain_forward_reading_forward_type_0 import DomainForwardReadingForwardType0  # noqa: PLC0415

        d = dict(src_dict)
        domain_id = UUID(d.pop("domain_id"))

        eligible = d.pop("eligible")

        def _parse_ineligible_reason(
            data: object,
        ) -> (
            DomainForwardReadingIneligibleReasonType1
            | DomainForwardReadingIneligibleReasonType2Type1
            | DomainForwardReadingIneligibleReasonType3Type1
            | None
        ):
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                ineligible_reason_type_1 = DomainForwardReadingIneligibleReasonType1(data)

                return ineligible_reason_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                ineligible_reason_type_2_type_1 = DomainForwardReadingIneligibleReasonType2Type1(data)

                return ineligible_reason_type_2_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                ineligible_reason_type_3_type_1 = DomainForwardReadingIneligibleReasonType3Type1(data)

                return ineligible_reason_type_3_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(
                DomainForwardReadingIneligibleReasonType1
                | DomainForwardReadingIneligibleReasonType2Type1
                | DomainForwardReadingIneligibleReasonType3Type1
                | None,
                data,
            )

        ineligible_reason = _parse_ineligible_reason(d.pop("ineligible_reason"))

        def _parse_forward(data: object) -> DomainForwardReadingForwardType0 | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                forward_type_0 = DomainForwardReadingForwardType0.from_dict(data)

                return forward_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(DomainForwardReadingForwardType0 | None, data)

        forward = _parse_forward(d.pop("forward"))

        dns = d.pop("dns", UNSET)

        domain_forward_reading = cls(
            domain_id=domain_id,
            eligible=eligible,
            ineligible_reason=ineligible_reason,
            forward=forward,
            dns=dns,
        )

        domain_forward_reading.additional_properties = d
        return domain_forward_reading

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
