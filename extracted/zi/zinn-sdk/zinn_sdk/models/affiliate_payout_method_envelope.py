from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.affiliate_payout_method import AffiliatePayoutMethod


T = TypeVar("T", bound="AffiliatePayoutMethodEnvelope")


@_attrs_define
class AffiliatePayoutMethodEnvelope:
    """
    Attributes:
        method (AffiliatePayoutMethod | None):
    """

    method: AffiliatePayoutMethod | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.affiliate_payout_method import AffiliatePayoutMethod  # noqa: PLC0415

        method: dict[str, Any] | None
        if isinstance(self.method, AffiliatePayoutMethod):
            method = self.method.to_dict()
        else:
            method = self.method

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "method": method,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.affiliate_payout_method import AffiliatePayoutMethod  # noqa: PLC0415

        d = dict(src_dict)

        def _parse_method(data: object) -> AffiliatePayoutMethod | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                method_type_1 = AffiliatePayoutMethod.from_dict(data)

                return method_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(AffiliatePayoutMethod | None, data)

        method = _parse_method(d.pop("method"))

        affiliate_payout_method_envelope = cls(
            method=method,
        )

        affiliate_payout_method_envelope.additional_properties = d
        return affiliate_payout_method_envelope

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
