from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.connected_server_usage import ConnectedServerUsage


T = TypeVar("T", bound="ReportConnectedServerBody")


@_attrs_define
class ReportConnectedServerBody:
    """
    Attributes:
        os_name (str | Unset):
        kernel (str | Unset):
        panel_access_revoked (bool | Unset): The agent removed our panel account, both key files and the sudo entry.
        usage (ConnectedServerUsage | Unset): The newest usage reading a connected server's reporter sent (DAY-0780).
            Only the keys it sent, each a non-negative number; empty for a reporter installed before usage existed.
    """

    os_name: str | Unset = UNSET
    kernel: str | Unset = UNSET
    panel_access_revoked: bool | Unset = UNSET
    usage: ConnectedServerUsage | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        os_name = self.os_name

        kernel = self.kernel

        panel_access_revoked = self.panel_access_revoked

        usage: dict[str, Any] | Unset = UNSET
        if not isinstance(self.usage, Unset):
            usage = self.usage.to_dict()

        field_dict: dict[str, Any] = {}

        field_dict.update({})
        if os_name is not UNSET:
            field_dict["os_name"] = os_name
        if kernel is not UNSET:
            field_dict["kernel"] = kernel
        if panel_access_revoked is not UNSET:
            field_dict["panel_access_revoked"] = panel_access_revoked
        if usage is not UNSET:
            field_dict["usage"] = usage

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.connected_server_usage import ConnectedServerUsage  # noqa: PLC0415

        d = dict(src_dict)
        os_name = d.pop("os_name", UNSET)

        kernel = d.pop("kernel", UNSET)

        panel_access_revoked = d.pop("panel_access_revoked", UNSET)

        _usage = d.pop("usage", UNSET)
        usage: ConnectedServerUsage | Unset
        if isinstance(_usage, Unset):
            usage = UNSET
        else:
            usage = ConnectedServerUsage.from_dict(_usage)

        report_connected_server_body = cls(
            os_name=os_name,
            kernel=kernel,
            panel_access_revoked=panel_access_revoked,
            usage=usage,
        )

        return report_connected_server_body
