from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.site_diagnostic_probe_state import SiteDiagnosticProbeState
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.site_diagnostic_probe_detail import SiteDiagnosticProbeDetail


T = TypeVar("T", bound="SiteDiagnosticProbe")


@_attrs_define
class SiteDiagnosticProbe:
    """
    Attributes:
        key (str): Which check — `lve`, `php_ini`, `php_version`, `disk`.
        state (SiteDiagnosticProbeState): ⛔⛔ Three states, never two. `unavailable` means the check could not run, and
            it must NOT render as a clean result — the blind version of every probe here would otherwise report a throttled
            site as healthy.
        reason (str | Unset): Machine code explaining an `unavailable`, e.g. `no_samples`.
        detail (SiteDiagnosticProbeDetail | Unset):
    """

    key: str
    state: SiteDiagnosticProbeState
    reason: str | Unset = UNSET
    detail: SiteDiagnosticProbeDetail | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        key = self.key

        state = self.state.value

        reason = self.reason

        detail: dict[str, Any] | Unset = UNSET
        if not isinstance(self.detail, Unset):
            detail = self.detail.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "key": key,
                "state": state,
            }
        )
        if reason is not UNSET:
            field_dict["reason"] = reason
        if detail is not UNSET:
            field_dict["detail"] = detail

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.site_diagnostic_probe_detail import SiteDiagnosticProbeDetail  # noqa: PLC0415

        d = dict(src_dict)
        key = d.pop("key")

        state = SiteDiagnosticProbeState(d.pop("state"))

        reason = d.pop("reason", UNSET)

        _detail = d.pop("detail", UNSET)
        detail: SiteDiagnosticProbeDetail | Unset
        if isinstance(_detail, Unset):
            detail = UNSET
        else:
            detail = SiteDiagnosticProbeDetail.from_dict(_detail)

        site_diagnostic_probe = cls(
            key=key,
            state=state,
            reason=reason,
            detail=detail,
        )

        site_diagnostic_probe.additional_properties = d
        return site_diagnostic_probe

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
