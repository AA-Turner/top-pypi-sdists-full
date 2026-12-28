from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="UpdateContainerSigninPersonBody")


@_attrs_define
class UpdateContainerSigninPersonBody:
    """
    Attributes:
        blocked (bool):
    """

    blocked: bool

    def to_dict(self) -> dict[str, Any]:
        blocked = self.blocked

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "blocked": blocked,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        blocked = d.pop("blocked")

        update_container_signin_person_body = cls(
            blocked=blocked,
        )

        return update_container_signin_person_body
