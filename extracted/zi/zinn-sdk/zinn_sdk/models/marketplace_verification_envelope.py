from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.marketplace_verification import MarketplaceVerification
    from ..models.marketplace_verification_requirements import MarketplaceVerificationRequirements


T = TypeVar("T", bound="MarketplaceVerificationEnvelope")


@_attrs_define
class MarketplaceVerificationEnvelope:
    """
    Attributes:
        verification (MarketplaceVerification | None):
        requirements (MarketplaceVerificationRequirements): What the file still needs, computed from the track. ⭐
            Published so a screen renders the checklist rather than re-implementing the track rules and drifting from them.
    """

    verification: MarketplaceVerification | None
    requirements: MarketplaceVerificationRequirements
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.marketplace_verification import MarketplaceVerification  # noqa: PLC0415

        verification: dict[str, Any] | None
        if isinstance(self.verification, MarketplaceVerification):
            verification = self.verification.to_dict()
        else:
            verification = self.verification

        requirements = self.requirements.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "verification": verification,
                "requirements": requirements,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.marketplace_verification import MarketplaceVerification  # noqa: PLC0415
        from ..models.marketplace_verification_requirements import MarketplaceVerificationRequirements  # noqa: PLC0415

        d = dict(src_dict)

        def _parse_verification(data: object) -> MarketplaceVerification | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                verification_type_1 = MarketplaceVerification.from_dict(data)

                return verification_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(MarketplaceVerification | None, data)

        verification = _parse_verification(d.pop("verification"))

        requirements = MarketplaceVerificationRequirements.from_dict(d.pop("requirements"))

        marketplace_verification_envelope = cls(
            verification=verification,
            requirements=requirements,
        )

        marketplace_verification_envelope.additional_properties = d
        return marketplace_verification_envelope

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
