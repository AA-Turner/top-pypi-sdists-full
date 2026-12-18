from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.site_public_check_kind import SitePublicCheckKind
from ..models.site_public_check_state import SitePublicCheckState

T = TypeVar("T", bound="SitePublicCheck")


@_attrs_define
class SitePublicCheck:
    """
    Attributes:
        kind (SitePublicCheckKind):
        state (SitePublicCheckState):
        url (str):
        status (int): HTTP status seen; 0 when no request could be made.
        detail (str): A short machine code for the verdict.
        observed (str): The Location, cache state or PHP version seen.
        checked_at (datetime.datetime):
    """

    kind: SitePublicCheckKind
    state: SitePublicCheckState
    url: str
    status: int
    detail: str
    observed: str
    checked_at: datetime.datetime
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        kind = self.kind.value

        state = self.state.value

        url = self.url

        status = self.status

        detail = self.detail

        observed = self.observed

        checked_at = self.checked_at.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "kind": kind,
                "state": state,
                "url": url,
                "status": status,
                "detail": detail,
                "observed": observed,
                "checked_at": checked_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        kind = SitePublicCheckKind(d.pop("kind"))

        state = SitePublicCheckState(d.pop("state"))

        url = d.pop("url")

        status = d.pop("status")

        detail = d.pop("detail")

        observed = d.pop("observed")

        checked_at = datetime.datetime.fromisoformat(d.pop("checked_at"))

        site_public_check = cls(
            kind=kind,
            state=state,
            url=url,
            status=status,
            detail=detail,
            observed=observed,
            checked_at=checked_at,
        )

        site_public_check.additional_properties = d
        return site_public_check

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
