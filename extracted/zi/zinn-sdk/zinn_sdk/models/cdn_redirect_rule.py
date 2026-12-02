from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..models.cdn_redirect_rule_match import CdnRedirectRuleMatch
from ..models.cdn_redirect_rule_status import CdnRedirectRuleStatus
from ..types import UNSET, Unset

T = TypeVar("T", bound="CdnRedirectRule")


@_attrs_define
class CdnRedirectRule:
    """One redirect a customer sets on some of a site's pages.

    Attributes:
        id (str):
        path (str): The page path, starting with `/`; no spaces, quotes or backslashes.
        match (CdnRedirectRuleMatch):
        target (str): Where visitors go: a path on this site (`/new-page`) or a full `http://` or `https://` address.
            Never a page the rule itself matches on this site.
        status (CdnRedirectRuleStatus | Unset): 301 and 308 are permanent, 302 and 307 temporary. Default:
            CdnRedirectRuleStatus.VALUE_301.
        keep_query (bool | Unset): Whether the visitor's query string is added to the target. Default: True.
    """

    id: str
    path: str
    match: CdnRedirectRuleMatch
    target: str
    status: CdnRedirectRuleStatus | Unset = CdnRedirectRuleStatus.VALUE_301
    keep_query: bool | Unset = True

    def to_dict(self) -> dict[str, Any]:
        id = self.id

        path = self.path

        match = self.match.value

        target = self.target

        status: int | Unset = UNSET
        if not isinstance(self.status, Unset):
            status = self.status.value

        keep_query = self.keep_query

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "id": id,
                "path": path,
                "match": match,
                "target": target,
            }
        )
        if status is not UNSET:
            field_dict["status"] = status
        if keep_query is not UNSET:
            field_dict["keep_query"] = keep_query

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = d.pop("id")

        path = d.pop("path")

        match = CdnRedirectRuleMatch(d.pop("match"))

        target = d.pop("target")

        _status = d.pop("status", UNSET)
        status: CdnRedirectRuleStatus | Unset
        if isinstance(_status, Unset):
            status = UNSET
        else:
            status = CdnRedirectRuleStatus(_status)

        keep_query = d.pop("keep_query", UNSET)

        cdn_redirect_rule = cls(
            id=id,
            path=path,
            match=match,
            target=target,
            status=status,
            keep_query=keep_query,
        )

        return cdn_redirect_rule
