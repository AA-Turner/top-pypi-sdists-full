from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..models.cdn_header_rule_match import CdnHeaderRuleMatch

T = TypeVar("T", bound="CdnHeaderRule")


@_attrs_define
class CdnHeaderRule:
    """One response header a customer sets or removes on some of a site's pages.

    Attributes:
        id (str):
        path (str): The page path, starting with `/`; no spaces, quotes or backslashes.
        match (CdnHeaderRuleMatch):
        name (str): The header name (letters, digits and `-`); not one of `protected_headers`.
        value (str): The value to send; an empty string removes the header.
    """

    id: str
    path: str
    match: CdnHeaderRuleMatch
    name: str
    value: str

    def to_dict(self) -> dict[str, Any]:
        id = self.id

        path = self.path

        match = self.match.value

        name = self.name

        value = self.value

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "id": id,
                "path": path,
                "match": match,
                "name": name,
                "value": value,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = d.pop("id")

        path = d.pop("path")

        match = CdnHeaderRuleMatch(d.pop("match"))

        name = d.pop("name")

        value = d.pop("value")

        cdn_header_rule = cls(
            id=id,
            path=path,
            match=match,
            name=name,
            value=value,
        )

        return cdn_header_rule
