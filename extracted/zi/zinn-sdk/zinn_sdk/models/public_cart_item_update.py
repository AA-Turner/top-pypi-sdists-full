from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.public_cart_item_update_requirements import PublicCartItemUpdateRequirements


T = TypeVar("T", bound="PublicCartItemUpdate")


@_attrs_define
class PublicCartItemUpdate:
    """Exactly one of `region` (a hosting plan line), `years` (a domain line) or `requirements` (a marketplace line's
    brief).

        Attributes:
            requirements (PublicCartItemUpdateRequirements | Unset): P5-140 (g): a `marketplace_package` line's brief,
                `{question key: answer}`, for the questions in `items[].brief.questions`. Replaces the stored answers.
            region (str | Unset): A public city slug (`helsinki`) or placement code; `""` = choose for me.
            years (int | Unset): s1014 DOMAINS: a domain line's registration term, within the item's own `allowed_years`
                (the extension's range; one year for a premium name). Out of range is a `422` (`refusal.domains.termNotSold`).
                The price follows; renewals follow the chosen term.
    """

    requirements: PublicCartItemUpdateRequirements | Unset = UNSET
    region: str | Unset = UNSET
    years: int | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        requirements: dict[str, Any] | Unset = UNSET
        if not isinstance(self.requirements, Unset):
            requirements = self.requirements.to_dict()

        region = self.region

        years = self.years

        field_dict: dict[str, Any] = {}

        field_dict.update({})
        if requirements is not UNSET:
            field_dict["requirements"] = requirements
        if region is not UNSET:
            field_dict["region"] = region
        if years is not UNSET:
            field_dict["years"] = years

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.public_cart_item_update_requirements import PublicCartItemUpdateRequirements  # noqa: PLC0415

        d = dict(src_dict)
        _requirements = d.pop("requirements", UNSET)
        requirements: PublicCartItemUpdateRequirements | Unset
        if isinstance(_requirements, Unset):
            requirements = UNSET
        else:
            requirements = PublicCartItemUpdateRequirements.from_dict(_requirements)

        region = d.pop("region", UNSET)

        years = d.pop("years", UNSET)

        public_cart_item_update = cls(
            requirements=requirements,
            region=region,
            years=years,
        )

        return public_cart_item_update
