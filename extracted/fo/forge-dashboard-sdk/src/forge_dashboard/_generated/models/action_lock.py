from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, BinaryIO, TextIO, TYPE_CHECKING, Generator

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

from ..types import UNSET, Unset
from typing import cast
import datetime






T = TypeVar("T", bound="ActionLock")



@_attrs_define
class ActionLock:
    """ Which of the forge's actions can't run when this response is built,
    and why. Omitted when none are locked. It comes from the same rule as
    each pull request's `allowedActions`, so a client locks by this and
    not by `reachable`, which only says whether the last refresh
    succeeded.

    A refresh refused as `rate_limited` that reports its budgets locks
    only what the spent ones block, and the rows stay marked as an earlier
    answer by `staleSince`. A forge that did not answer, or refused
    without reporting a budget, locks everything.

    This is the forge as a whole. After a refresh that failed for an
    unknown reason it stays `all`, while a pull request in a repository
    read since (no `staleSince`) is not locked in its `allowedActions`.

    It is per entry in `forges`, which is one per host. A pull request
    names only its forge kind, so an action in `allowedActions` is locked
    only when every host of the kind locks it.

        Attributes:
            scope (str): `all` locks every action, `rest` the actions that spend the REST
                budget, `graphql` those that spend the GraphQL budget.
            code (str): `rate_limited` when a spent budget is the reason,
                `forge_unreachable` when the forge can't be asked.
            actions (list[str]): The locked actions, named as `AllowedAction.action`. It lists
                every action the lock covers, whether or not any pull request
                offers it now.
            resets_at (datetime.datetime | Unset): Only with `rate_limited`: the first reset among the spent budgets,
                when something unlocks.
     """

    scope: str
    code: str
    actions: list[str]
    resets_at: datetime.datetime | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)





    def to_dict(self) -> dict[str, Any]:
        scope = self.scope

        code = self.code

        actions = self.actions



        resets_at: str | Unset = UNSET
        if not isinstance(self.resets_at, Unset):
            resets_at = self.resets_at.isoformat()


        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({
            "scope": scope,
            "code": code,
            "actions": actions,
        })
        if resets_at is not UNSET:
            field_dict["resetsAt"] = resets_at

        return field_dict



    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        scope = d.pop("scope")

        code = d.pop("code")

        actions = cast(list[str], d.pop("actions"))


        _resets_at = d.pop("resetsAt", UNSET)
        resets_at: datetime.datetime | Unset
        if isinstance(_resets_at,  Unset):
            resets_at = UNSET
        else:
            resets_at = datetime.datetime.fromisoformat(_resets_at)




        action_lock = cls(
            scope=scope,
            code=code,
            actions=actions,
            resets_at=resets_at,
        )


        action_lock.additional_properties = d
        return action_lock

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
