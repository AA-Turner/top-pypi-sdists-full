from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..models.update_container_signin_body_mode import UpdateContainerSigninBodyMode
from ..types import UNSET, Unset

T = TypeVar("T", bound="UpdateContainerSigninBody")


@_attrs_define
class UpdateContainerSigninBody:
    """
    Attributes:
        enabled (bool | Unset):
        mode (UpdateContainerSigninBodyMode | Unset):
        contact (str | Unset): An email address or empty.
    """

    enabled: bool | Unset = UNSET
    mode: UpdateContainerSigninBodyMode | Unset = UNSET
    contact: str | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        enabled = self.enabled

        mode: str | Unset = UNSET
        if not isinstance(self.mode, Unset):
            mode = self.mode.value

        contact = self.contact

        field_dict: dict[str, Any] = {}

        field_dict.update({})
        if enabled is not UNSET:
            field_dict["enabled"] = enabled
        if mode is not UNSET:
            field_dict["mode"] = mode
        if contact is not UNSET:
            field_dict["contact"] = contact

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        enabled = d.pop("enabled", UNSET)

        _mode = d.pop("mode", UNSET)
        mode: UpdateContainerSigninBodyMode | Unset
        if isinstance(_mode, Unset):
            mode = UNSET
        else:
            mode = UpdateContainerSigninBodyMode(_mode)

        contact = d.pop("contact", UNSET)

        update_container_signin_body = cls(
            enabled=enabled,
            mode=mode,
            contact=contact,
        )

        return update_container_signin_body
