from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, BinaryIO, TextIO, TYPE_CHECKING, Generator

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

from ..models.forge import Forge
from typing import cast

if TYPE_CHECKING:
  from ..models.rate_limit_budget import RateLimitBudget





T = TypeVar("T", bound="ForgeApiBudget")



@_attrs_define
class ForgeApiBudget:
    """ 
        Attributes:
            forge (Forge):
            rate_limits (list[RateLimitBudget]): The forge's request budgets as last reported, one entry per budget, named
                with the same tokens as `ForgeHealth.rateLimits`. Empty when the forge has no readable budget; nothing is
                guessed.
     """

    forge: Forge
    rate_limits: list[RateLimitBudget]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)





    def to_dict(self) -> dict[str, Any]:
        from ..models.rate_limit_budget import RateLimitBudget # noqa: PLC0415
        forge = self.forge.value

        rate_limits = []
        for rate_limits_item_data in self.rate_limits:
            rate_limits_item = rate_limits_item_data.to_dict()
            rate_limits.append(rate_limits_item)




        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({
            "forge": forge,
            "rateLimits": rate_limits,
        })

        return field_dict



    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.rate_limit_budget import RateLimitBudget # noqa: PLC0415
        d = dict(src_dict)
        forge = Forge(d.pop("forge"))




        rate_limits = []
        _rate_limits = d.pop("rateLimits")
        for rate_limits_item_data in (_rate_limits):
            rate_limits_item = RateLimitBudget.from_dict(rate_limits_item_data)



            rate_limits.append(rate_limits_item)


        forge_api_budget = cls(
            forge=forge,
            rate_limits=rate_limits,
        )


        forge_api_budget.additional_properties = d
        return forge_api_budget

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
