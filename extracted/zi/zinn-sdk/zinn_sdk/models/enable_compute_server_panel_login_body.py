from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.enable_compute_server_panel_login_body_access import EnableComputeServerPanelLoginBodyAccess


T = TypeVar("T", bound="EnableComputeServerPanelLoginBody")


@_attrs_define
class EnableComputeServerPanelLoginBody:
    """
    Attributes:
        consent (bool): Must be `true` — the customer agrees to the sign-in key.
        access (EnableComputeServerPanelLoginBodyAccess): One-time access to the machine, as for an add-on install on a
            running machine. ⛔⛔ Write-only. Supply `private_key` **or** `password`.
    """

    consent: bool
    access: EnableComputeServerPanelLoginBodyAccess

    def to_dict(self) -> dict[str, Any]:
        consent = self.consent

        access = self.access.to_dict()

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "consent": consent,
                "access": access,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.enable_compute_server_panel_login_body_access import EnableComputeServerPanelLoginBodyAccess  # noqa: PLC0415

        d = dict(src_dict)
        consent = d.pop("consent")

        access = EnableComputeServerPanelLoginBodyAccess.from_dict(d.pop("access"))

        enable_compute_server_panel_login_body = cls(
            consent=consent,
            access=access,
        )

        return enable_compute_server_panel_login_body
