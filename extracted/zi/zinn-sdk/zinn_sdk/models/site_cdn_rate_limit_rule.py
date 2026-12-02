from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..models.site_cdn_rate_limit_rule_action import SiteCdnRateLimitRuleAction
from ..models.site_cdn_rate_limit_rule_match import SiteCdnRateLimitRuleMatch
from ..types import UNSET, Unset

T = TypeVar("T", bound="SiteCdnRateLimitRule")


@_attrs_define
class SiteCdnRateLimitRule:
    """
    Attributes:
        id (str): The rule's name on this site; `login` is the login-page rate limit. Example: login.
        path (str):  Example: /wp-login.php.
        match (SiteCdnRateLimitRuleMatch | Unset):  Default: SiteCdnRateLimitRuleMatch.EXACT.
        requests_per_period (int | Unset):  Default: 10.
        period_seconds (int | Unset):  Default: 10.
        action (SiteCdnRateLimitRuleAction | Unset):  Default: SiteCdnRateLimitRuleAction.BLOCK.
        timeout_seconds (int | Unset): How long a block lasts. A challenge throttles instead and reads 0. Default: 10.
    """

    id: str
    path: str
    match: SiteCdnRateLimitRuleMatch | Unset = SiteCdnRateLimitRuleMatch.EXACT
    requests_per_period: int | Unset = 10
    period_seconds: int | Unset = 10
    action: SiteCdnRateLimitRuleAction | Unset = SiteCdnRateLimitRuleAction.BLOCK
    timeout_seconds: int | Unset = 10

    def to_dict(self) -> dict[str, Any]:
        id = self.id

        path = self.path

        match: str | Unset = UNSET
        if not isinstance(self.match, Unset):
            match = self.match.value

        requests_per_period = self.requests_per_period

        period_seconds = self.period_seconds

        action: str | Unset = UNSET
        if not isinstance(self.action, Unset):
            action = self.action.value

        timeout_seconds = self.timeout_seconds

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "id": id,
                "path": path,
            }
        )
        if match is not UNSET:
            field_dict["match"] = match
        if requests_per_period is not UNSET:
            field_dict["requests_per_period"] = requests_per_period
        if period_seconds is not UNSET:
            field_dict["period_seconds"] = period_seconds
        if action is not UNSET:
            field_dict["action"] = action
        if timeout_seconds is not UNSET:
            field_dict["timeout_seconds"] = timeout_seconds

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = d.pop("id")

        path = d.pop("path")

        _match = d.pop("match", UNSET)
        match: SiteCdnRateLimitRuleMatch | Unset
        if isinstance(_match, Unset):
            match = UNSET
        else:
            match = SiteCdnRateLimitRuleMatch(_match)

        requests_per_period = d.pop("requests_per_period", UNSET)

        period_seconds = d.pop("period_seconds", UNSET)

        _action = d.pop("action", UNSET)
        action: SiteCdnRateLimitRuleAction | Unset
        if isinstance(_action, Unset):
            action = UNSET
        else:
            action = SiteCdnRateLimitRuleAction(_action)

        timeout_seconds = d.pop("timeout_seconds", UNSET)

        site_cdn_rate_limit_rule = cls(
            id=id,
            path=path,
            match=match,
            requests_per_period=requests_per_period,
            period_seconds=period_seconds,
            action=action,
            timeout_seconds=timeout_seconds,
        )

        return site_cdn_rate_limit_rule
