from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define

from ..models.managed_care_state_management_mode import ManagedCareStateManagementMode

if TYPE_CHECKING:
    from ..models.compute_add_on_assignment import ComputeAddOnAssignment
    from ..models.managed_care_connection import ManagedCareConnection
    from ..models.managed_care_state_offer import ManagedCareStateOffer
    from ..models.managed_care_state_watch_offer import ManagedCareStateWatchOffer


T = TypeVar("T", bound="ManagedCareState")


@_attrs_define
class ManagedCareState:
    """SERVERCARE-r1 — a machine's care lane, its mode and the add-on as offered.

    Attributes:
        management_mode (ManagedCareStateManagementMode): `zinn_watch` = Server Watch held and paid (we watch the
            machine and tell the customer when it goes silent; no patching, no on-call). `zinn_watch_paused` = held while
            the account is not in good standing (e.g. a trial that ended unpaid): notices and the backup allowance stop,
            nothing is removed, paying restores it.
        included_backup_gb (int): SERVERWATCH: backup storage in GB this machine's add-ons include right now (50 while
            Server Watch is held AND paid, 0 when paused or not held). Read from the catalogue row (`included_backup_gb`),
            never typed. Storage above it follows the machine's backup storage price.
        watch_offer (ManagedCareStateWatchOffer): SERVERWATCH: the Server Watch add-on as offered for this machine — the
            LIVE `watch` catalogue row in the billed currency. `orderable` is false while it is off sale (`enabled=false`)
            or not priced in that currency; buy it with `buyComputeServerAddOn` (`code: watch`).
        care (ComputeAddOnAssignment | None):
        connection (ManagedCareConnection): SERVERCARE-r2 — is the machine connected, what is pending, what was patched
            when. Never carries installer output or the token.
        offer (ManagedCareStateOffer):
    """

    management_mode: ManagedCareStateManagementMode
    included_backup_gb: int
    watch_offer: ManagedCareStateWatchOffer
    care: ComputeAddOnAssignment | None
    connection: ManagedCareConnection
    offer: ManagedCareStateOffer

    def to_dict(self) -> dict[str, Any]:
        from ..models.compute_add_on_assignment import ComputeAddOnAssignment  # noqa: PLC0415

        management_mode = self.management_mode.value

        included_backup_gb = self.included_backup_gb

        watch_offer = self.watch_offer.to_dict()

        care: dict[str, Any] | None
        if isinstance(self.care, ComputeAddOnAssignment):
            care = self.care.to_dict()
        else:
            care = self.care

        connection = self.connection.to_dict()

        offer = self.offer.to_dict()

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "management_mode": management_mode,
                "included_backup_gb": included_backup_gb,
                "watch_offer": watch_offer,
                "care": care,
                "connection": connection,
                "offer": offer,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.compute_add_on_assignment import ComputeAddOnAssignment  # noqa: PLC0415
        from ..models.managed_care_connection import ManagedCareConnection  # noqa: PLC0415
        from ..models.managed_care_state_offer import ManagedCareStateOffer  # noqa: PLC0415
        from ..models.managed_care_state_watch_offer import ManagedCareStateWatchOffer  # noqa: PLC0415

        d = dict(src_dict)
        management_mode = ManagedCareStateManagementMode(d.pop("management_mode"))

        included_backup_gb = d.pop("included_backup_gb")

        watch_offer = ManagedCareStateWatchOffer.from_dict(d.pop("watch_offer"))

        def _parse_care(data: object) -> ComputeAddOnAssignment | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                care_type_1 = ComputeAddOnAssignment.from_dict(data)

                return care_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(ComputeAddOnAssignment | None, data)

        care = _parse_care(d.pop("care"))

        connection = ManagedCareConnection.from_dict(d.pop("connection"))

        offer = ManagedCareStateOffer.from_dict(d.pop("offer"))

        managed_care_state = cls(
            management_mode=management_mode,
            included_backup_gb=included_backup_gb,
            watch_offer=watch_offer,
            care=care,
            connection=connection,
            offer=offer,
        )

        return managed_care_state
