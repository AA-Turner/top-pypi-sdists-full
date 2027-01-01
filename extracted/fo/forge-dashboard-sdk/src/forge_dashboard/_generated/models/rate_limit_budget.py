from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, BinaryIO, TextIO, TYPE_CHECKING, Generator

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

from ..models.rate_limit_budget_name import RateLimitBudgetName
from ..types import UNSET, Unset
from typing import cast
import datetime

if TYPE_CHECKING:
  from ..models.poll_cost import PollCost





T = TypeVar("T", bound="RateLimitBudget")



@_attrs_define
class RateLimitBudget:
    """ One named request budget of a forge. The name is an identifier the page words, not display text.

        Attributes:
            name (RateLimitBudgetName): Which budget this is.
            limit (int): Requests allowed per window.
            remaining (int): Requests left in the current window.
            resets_at (datetime.datetime): When the window resets and remaining goes back to limit.
            help_url (str | Unset): The forge's published rules for this budget. Omitted when the forge has none.
            poll_cost (PollCost | Unset): What one refresh of a GraphQL budget costs, in points. `unknown` means the backend
                has no cost for it yet, which is not a cost of zero.
     """

    name: RateLimitBudgetName
    limit: int
    remaining: int
    resets_at: datetime.datetime
    help_url: str | Unset = UNSET
    poll_cost: PollCost | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)





    def to_dict(self) -> dict[str, Any]:
        from ..models.poll_cost import PollCost # noqa: PLC0415
        name = self.name.value

        limit = self.limit

        remaining = self.remaining

        resets_at = self.resets_at.isoformat()

        help_url = self.help_url

        poll_cost: dict[str, Any] | Unset = UNSET
        if not isinstance(self.poll_cost, Unset):
            poll_cost = self.poll_cost.to_dict()


        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({
            "name": name,
            "limit": limit,
            "remaining": remaining,
            "resetsAt": resets_at,
        })
        if help_url is not UNSET:
            field_dict["helpUrl"] = help_url
        if poll_cost is not UNSET:
            field_dict["pollCost"] = poll_cost

        return field_dict



    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.poll_cost import PollCost # noqa: PLC0415
        d = dict(src_dict)
        name = RateLimitBudgetName(d.pop("name"))




        limit = d.pop("limit")

        remaining = d.pop("remaining")

        resets_at = datetime.datetime.fromisoformat(d.pop("resetsAt"))




        help_url = d.pop("helpUrl", UNSET)

        _poll_cost = d.pop("pollCost", UNSET)
        poll_cost: PollCost | Unset
        if isinstance(_poll_cost,  Unset):
            poll_cost = UNSET
        else:
            poll_cost = PollCost.from_dict(_poll_cost)




        rate_limit_budget = cls(
            name=name,
            limit=limit,
            remaining=remaining,
            resets_at=resets_at,
            help_url=help_url,
            poll_cost=poll_cost,
        )


        rate_limit_budget.additional_properties = d
        return rate_limit_budget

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
