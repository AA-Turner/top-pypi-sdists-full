from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.compute_server_snapshot import ComputeServerSnapshot


T = TypeVar("T", bound="ComputeServerBackups")


@_attrs_define
class ComputeServerBackups:
    """A machine's automatic backup arrangement, as its provider actually offers it.

    ⛔⛔ **`manageable` is the field that stops this lying, and it is not the same as `enabled`.** On the resold range the
    tier is readable and **not writable**: the provider states which Timeline tier the machine is on and exposes no
    reseller-API verb to change it. On our own cloud range it is a switch we own. A client that ignored this would put a
    working control in front of half the estate and a broken one in front of the other half.

        Attributes:
            enabled (bool): Whether the provider takes automatic backups of this machine.
            manageable (bool): Whether **we** can change that through an API. `false` means the customer has a real backup
                arrangement we can describe and cannot alter — render a statement, not a switch.
            tier (str): The provider's own name for the tier, verbatim and untranslated, or `""`. ⛔ Never round it to a
                boolean: "which tier am I on" and "are backups on" are different questions, and an upgrade offer depends on the
                first.
            window (str): The daily window backups are taken in, as stated (`"22-02"`), or `""`.
            retained (int | None): How many restore points are kept. `null` when unknown — never `0` as a guess, because "we
                keep none" is a different promise.
            price_minor (int | None): What **we** charge per month to keep this on, in integer minor units of
                `price_currency`.

                ⛔⛔ `null` means *we cannot state a price for this machine* — the truth on the resold range, where automatic
                backups are not something we sell separately — and it is **not** the same as free. A client must render the
                figure when it is present and say plainly that it cannot quote when it is `null`; showing `0` or omitting the
                line both tell the customer their bill will not change, which is a promise this field does not make.
            price_currency (str): ISO-4217 code for `price_minor`, or `""` exactly when that is `null`.
            included (bool | Unset): Staff ticked free backups on this server (DAY-0157): they are included at no charge,
                `price_minor` is `null`, and a client says "included" rather than a price. Default: False.
            restore_points (list[ComputeServerSnapshot] | Unset): DAY-0170: the automatic backups that exist right now,
                newest first. Each one is restored through `restoreComputeServerSnapshot` with its `id`, which overwrites the
                live disk. Empty when backups are off or the provider cannot list them; a backup's storage is covered by the
                backup charge, so `price_minor` is `null` on each.
    """

    enabled: bool
    manageable: bool
    tier: str
    window: str
    retained: int | None
    price_minor: int | None
    price_currency: str
    included: bool | Unset = False
    restore_points: list[ComputeServerSnapshot] | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        enabled = self.enabled

        manageable = self.manageable

        tier = self.tier

        window = self.window

        retained: int | None
        retained = self.retained

        price_minor: int | None
        price_minor = self.price_minor

        price_currency = self.price_currency

        included = self.included

        restore_points: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.restore_points, Unset):
            restore_points = []
            for restore_points_item_data in self.restore_points:
                restore_points_item = restore_points_item_data.to_dict()
                restore_points.append(restore_points_item)

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "enabled": enabled,
                "manageable": manageable,
                "tier": tier,
                "window": window,
                "retained": retained,
                "price_minor": price_minor,
                "price_currency": price_currency,
            }
        )
        if included is not UNSET:
            field_dict["included"] = included
        if restore_points is not UNSET:
            field_dict["restore_points"] = restore_points

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.compute_server_snapshot import ComputeServerSnapshot  # noqa: PLC0415

        d = dict(src_dict)
        enabled = d.pop("enabled")

        manageable = d.pop("manageable")

        tier = d.pop("tier")

        window = d.pop("window")

        def _parse_retained(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        retained = _parse_retained(d.pop("retained"))

        def _parse_price_minor(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        price_minor = _parse_price_minor(d.pop("price_minor"))

        price_currency = d.pop("price_currency")

        included = d.pop("included", UNSET)

        _restore_points = d.pop("restore_points", UNSET)
        restore_points: list[ComputeServerSnapshot] | Unset = UNSET
        if _restore_points is not UNSET:
            restore_points = []
            for restore_points_item_data in _restore_points:
                restore_points_item = ComputeServerSnapshot.from_dict(restore_points_item_data)

                restore_points.append(restore_points_item)

        compute_server_backups = cls(
            enabled=enabled,
            manageable=manageable,
            tier=tier,
            window=window,
            retained=retained,
            price_minor=price_minor,
            price_currency=price_currency,
            included=included,
            restore_points=restore_points,
        )

        return compute_server_backups
