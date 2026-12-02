from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.licence_seat_pool_licence_state import LicenceSeatPoolLicenceState
from ..models.licence_seat_pool_position import LicenceSeatPoolPosition
from ..models.licence_seat_pool_product import LicenceSeatPoolProduct
from ..models.licence_seat_pool_source import LicenceSeatPoolSource
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.licence_seat import LicenceSeat


T = TypeVar("T", bound="LicenceSeatPool")


@_attrs_define
class LicenceSeatPool:
    """One licence-bearing product's position on **both** axes: `licence_state` is the expiry question the per-host tiles
    already answered, rolled up to the worst seen across the fleet; the seat counts are the capacity question nothing
    answered until #1682.

    ⛔ Read `position`, not the raw counts. An `unrecorded` pool reports `seats_owned: 0` and `seats_free: 0` — byte-
    identical to a genuinely exhausted one, and the fix is opposite (write down the seats we already own, rather than
    buy more).

        Attributes:
            product (LicenceSeatPoolProduct):
            seats_owned (int): Seats we have paid for. Operator-recorded for the three account-level CloudLinux Network
                products; **derived from the registered serials** for LiteSpeed, where a typed figure beside a derived one would
                be a field that lies.
            seats_used (int): Consumed by enrolled worker hosts. Derived from the worker table on every read and never
                stored, so it cannot drift from the fleet. Includes hosts still `provisioning` — a seat is spoken for the moment
                we commit to a box, or two concurrent declarations would both take the last one.
            seats_blocked (int): Owned but unavailable: a serial still IP-locked at the vendor (`releasing`). A different
                job from a used seat — clear a Locked IP, do not buy a licence — so it is counted separately. Always 0 for the
                account-level products.
            seats_free (int): `seats_owned - seats_used - seats_blocked`, floored at zero.
            position (LicenceSeatPoolPosition): `warn` means the last free seat(s) — buy now, because at `exhausted`
                provisioning is already refused rather than degraded. `unrecorded` means no seat pool row exists, so the engine
                cannot say and refuses to build a box on an unknown.
            warn_at (int): The free-seat count at or below which this product reads `warn`. Sent so the console and the
                alert rule quote the engine's threshold rather than a copy of it. LiteSpeed's is higher: it is not a CloudLinux
                Network product, each licence is a separate purchase, and it binds to an IP on activation — the longest lead
                time of the four.
            pool_managed (bool): Whether individual serials are tracked (`serials` below). True for LiteSpeed only: its
                licences are individually numbered and IP-bound, so "which serial is on which box" is a real question. For an
                account-level key it is meaningless.
            source (LicenceSeatPoolSource): Where `seats_owned` came from. `manual` is the honest default and the only value
                that works today — CloudLinux Network reports these numbers but its v2 API surface is unknown (docs/70 §4b), so
                a sync is an upgrade and not a dependency.
            notes (str): The procurement fact that explains the number.
            licence_state (LicenceSeatPoolLicenceState): The **worst** per-host licence state observed for this component
                across the fleet — the expiry axis, computed by the same code the Servers tab uses. A component no fresh report
                mentions is `unknown`, never `ok`.
            last_synced_at (datetime.datetime | None | Unset): Null for a manual row. "Never synced" and "synced and agrees"
                must not render alike.
            serials (list[LicenceSeat] | Unset): Present only when `pool_managed`. ⛔ Absent — not empty — for the account-
                level products, because an empty array would read as "we own none".
    """

    product: LicenceSeatPoolProduct
    seats_owned: int
    seats_used: int
    seats_blocked: int
    seats_free: int
    position: LicenceSeatPoolPosition
    warn_at: int
    pool_managed: bool
    source: LicenceSeatPoolSource
    notes: str
    licence_state: LicenceSeatPoolLicenceState
    last_synced_at: datetime.datetime | None | Unset = UNSET
    serials: list[LicenceSeat] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        product = self.product.value

        seats_owned = self.seats_owned

        seats_used = self.seats_used

        seats_blocked = self.seats_blocked

        seats_free = self.seats_free

        position = self.position.value

        warn_at = self.warn_at

        pool_managed = self.pool_managed

        source = self.source.value

        notes = self.notes

        licence_state = self.licence_state.value

        last_synced_at: None | str | Unset
        if isinstance(self.last_synced_at, Unset):
            last_synced_at = UNSET
        elif isinstance(self.last_synced_at, datetime.datetime):
            last_synced_at = self.last_synced_at.isoformat()
        else:
            last_synced_at = self.last_synced_at

        serials: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.serials, Unset):
            serials = []
            for serials_item_data in self.serials:
                serials_item = serials_item_data.to_dict()
                serials.append(serials_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "product": product,
                "seats_owned": seats_owned,
                "seats_used": seats_used,
                "seats_blocked": seats_blocked,
                "seats_free": seats_free,
                "position": position,
                "warn_at": warn_at,
                "pool_managed": pool_managed,
                "source": source,
                "notes": notes,
                "licence_state": licence_state,
            }
        )
        if last_synced_at is not UNSET:
            field_dict["last_synced_at"] = last_synced_at
        if serials is not UNSET:
            field_dict["serials"] = serials

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.licence_seat import LicenceSeat  # noqa: PLC0415

        d = dict(src_dict)
        product = LicenceSeatPoolProduct(d.pop("product"))

        seats_owned = d.pop("seats_owned")

        seats_used = d.pop("seats_used")

        seats_blocked = d.pop("seats_blocked")

        seats_free = d.pop("seats_free")

        position = LicenceSeatPoolPosition(d.pop("position"))

        warn_at = d.pop("warn_at")

        pool_managed = d.pop("pool_managed")

        source = LicenceSeatPoolSource(d.pop("source"))

        notes = d.pop("notes")

        licence_state = LicenceSeatPoolLicenceState(d.pop("licence_state"))

        def _parse_last_synced_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_synced_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_synced_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        last_synced_at = _parse_last_synced_at(d.pop("last_synced_at", UNSET))

        _serials = d.pop("serials", UNSET)
        serials: list[LicenceSeat] | Unset = UNSET
        if _serials is not UNSET:
            serials = []
            for serials_item_data in _serials:
                serials_item = LicenceSeat.from_dict(serials_item_data)

                serials.append(serials_item)

        licence_seat_pool = cls(
            product=product,
            seats_owned=seats_owned,
            seats_used=seats_used,
            seats_blocked=seats_blocked,
            seats_free=seats_free,
            position=position,
            warn_at=warn_at,
            pool_managed=pool_managed,
            source=source,
            notes=notes,
            licence_state=licence_state,
            last_synced_at=last_synced_at,
            serials=serials,
        )

        licence_seat_pool.additional_properties = d
        return licence_seat_pool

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
