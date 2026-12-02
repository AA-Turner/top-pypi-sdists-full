from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.fleet_component_kind import FleetComponentKind
from ..models.fleet_component_status import FleetComponentStatus
from ..models.fleet_licence_probe import FleetLicenceProbe
from ..models.fleet_licence_state import FleetLicenceState

T = TypeVar("T", bound="FleetComponent")


@_attrs_define
class FleetComponent:
    """One health tile on a fleet host.

    Attributes:
        kind (FleetComponentKind): The health components a fleet host reports.
        status (FleetComponentStatus): Per-component health. `unknown` is a first-class value — a component the host has
            not reported recently is never shown as `ok`.
        detail (str): A short stored fact rendered verbatim (a version · "patched" · "4 panels reachable"). Not a
            translated string.
        license_expires_at (datetime.datetime | None): Licence expiry for the licence-bearing components (LiteSpeed
            Enterprise · Imunify · KernelCare · CloudLinux); null for the rest.
        licence_state (FleetLicenceState): What the platform **knows** about a paid licence. Computed engine-side, and
            the one spelling both sides use. Split out from `FleetComponentStatus` because health and licence are different
            questions: a component can run perfectly on a licence that lapses next week. `unknown` is the member this schema
            exists for — until wave 4 the console received only a nullable expiry, could not tell "cloudflared has no
            licence" from "we have never heard from this box about LiteSpeed", and rendered both as a green `OK` (docs/45
            §0.4.2) while issue #377 had the LiteSpeed Enterprise trial expiring ~2026-08-05, at which point the box stops
            serving every site on it. Absence is never `ok`. `none` means there is nothing to expire; `unknown` means we do
            not know and must say so.
        licence_probe (FleetLicenceProbe): What the **box's own vendor tool** answered about a licence, as opposed to
            `FleetLicenceState`, which is what the engine concluded from it. Read by `agent.health.LICENCE_ARGV` — `cldetect
            --check-license`, `lshttpd -V`, `kcarectl --license-info`, `imunify360-agent rstatus --json`.

            The two fields disagree usefully and are both required. A `trial` whose expiry is still weeks out computes to a
            green `ok` state, and "this is a trial" is precisely the fact an operator must see before it stops being green —
            Imunify360 on `zinn-worker-dev-1` was `imunify360Trial` with six days left while the licence register in Vault
            recorded a paid, auto-renewing unlimited subscription (#531).

            `valid`, `trial` and `invalid` are all **readings**. Only `unknown` means no reading was obtained — the probe
            was refused, the binary was absent, or the box predates this field. It never means "there is nothing to read": a
            CloudLinux or KernelCare entitlement is an account-level key with no expiry date at all, and that is `valid`
            with a null `license_expires_at`. Collapsing those two into one rendering is the defect this field exists to
            make impossible (CLAUDE.md §2.33).
        licence_detail (str): The vendor tool's own words, verbatim and truncated — "imunify360Trial", "Key-based valid
            license found", "Leased license key 1 will expire in 37 days!". A stored fact, not a translated string, exactly
            like `detail`. Empty when no probe has answered. Rendered beside the tag so an operator can check the conclusion
            against what it was drawn from.
        licence_grace_note (str): A vendor notice that no numeric field carries — in practice a TEMPORARY LIMIT INCREASE
            with a hard deadline. Empty on a healthy licence. A stored fact, not a translated string.
            This exists because a vendor grants grace by INFLATING the very numbers an alarm would compare, so every numeric
            field reads healthy while the entitlement is unchanged. Measured on `zinn-worker-dev-1`: `status: true`,
            `expiration: null`, `user_limit` 250 against a `user_count` of 4 — while the real entitlement was 2 and the
            product would stop working properly in three weeks. The only field that said so was this one.
    """

    kind: FleetComponentKind
    status: FleetComponentStatus
    detail: str
    license_expires_at: datetime.datetime | None
    licence_state: FleetLicenceState
    licence_probe: FleetLicenceProbe
    licence_detail: str
    licence_grace_note: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        kind = self.kind.value

        status = self.status.value

        detail = self.detail

        license_expires_at: None | str
        if isinstance(self.license_expires_at, datetime.datetime):
            license_expires_at = self.license_expires_at.isoformat()
        else:
            license_expires_at = self.license_expires_at

        licence_state = self.licence_state.value

        licence_probe = self.licence_probe.value

        licence_detail = self.licence_detail

        licence_grace_note = self.licence_grace_note

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "kind": kind,
                "status": status,
                "detail": detail,
                "license_expires_at": license_expires_at,
                "licence_state": licence_state,
                "licence_probe": licence_probe,
                "licence_detail": licence_detail,
                "licence_grace_note": licence_grace_note,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        kind = FleetComponentKind(d.pop("kind"))

        status = FleetComponentStatus(d.pop("status"))

        detail = d.pop("detail")

        def _parse_license_expires_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                license_expires_at_type_0 = datetime.datetime.fromisoformat(data)

                return license_expires_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        license_expires_at = _parse_license_expires_at(d.pop("license_expires_at"))

        licence_state = FleetLicenceState(d.pop("licence_state"))

        licence_probe = FleetLicenceProbe(d.pop("licence_probe"))

        licence_detail = d.pop("licence_detail")

        licence_grace_note = d.pop("licence_grace_note")

        fleet_component = cls(
            kind=kind,
            status=status,
            detail=detail,
            license_expires_at=license_expires_at,
            licence_state=licence_state,
            licence_probe=licence_probe,
            licence_detail=licence_detail,
            licence_grace_note=licence_grace_note,
        )

        fleet_component.additional_properties = d
        return fleet_component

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
