from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.hosting_code_offer import HostingCodeOffer


T = TypeVar("T", bound="HostingCodeAnswer")


@_attrs_define
class HostingCodeAnswer:
    """
    Attributes:
        org_id (UUID):
        offer (HostingCodeOffer | None):
    """

    org_id: UUID
    offer: HostingCodeOffer | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.hosting_code_offer import HostingCodeOffer  # noqa: PLC0415

        org_id = str(self.org_id)

        offer: dict[str, Any] | None
        if isinstance(self.offer, HostingCodeOffer):
            offer = self.offer.to_dict()
        else:
            offer = self.offer

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "org_id": org_id,
                "offer": offer,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.hosting_code_offer import HostingCodeOffer  # noqa: PLC0415

        d = dict(src_dict)
        org_id = UUID(d.pop("org_id"))

        def _parse_offer(data: object) -> HostingCodeOffer | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                offer_type_0 = HostingCodeOffer.from_dict(data)

                return offer_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(HostingCodeOffer | None, data)

        offer = _parse_offer(d.pop("offer"))

        hosting_code_answer = cls(
            org_id=org_id,
            offer=offer,
        )

        hosting_code_answer.additional_properties = d
        return hosting_code_answer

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
