from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.marketplace_requirements_submission_requirements import MarketplaceRequirementsSubmissionRequirements


T = TypeVar("T", bound="MarketplaceRequirementsSubmission")


@_attrs_define
class MarketplaceRequirementsSubmission:
    """
    Attributes:
        requirements (MarketplaceRequirementsSubmissionRequirements): Answer per question key, validated against the
            frozen schema.
    """

    requirements: MarketplaceRequirementsSubmissionRequirements
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        requirements = self.requirements.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "requirements": requirements,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.marketplace_requirements_submission_requirements import (
            MarketplaceRequirementsSubmissionRequirements,  # noqa: PLC0415
        )

        d = dict(src_dict)
        requirements = MarketplaceRequirementsSubmissionRequirements.from_dict(d.pop("requirements"))

        marketplace_requirements_submission = cls(
            requirements=requirements,
        )

        marketplace_requirements_submission.additional_properties = d
        return marketplace_requirements_submission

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
