from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.compute_addon_offer import ComputeAddonOffer
    from ..models.compute_addon_purchase import ComputeAddonPurchase


T = TypeVar("T", bound="ComputeServerPlan")


@_attrs_define
class ComputeServerPlan:
    """What a machine costs today, what else it could carry, and what may change.

    Attributes:
        deploy_target (str):
        size (str): The machine's size as an opaque `sz-` id (the same id `ComputeServer.spec` carries); staff responses
            carry the provider's machine token.
        resizable (bool): Whether the machine's processor and memory can change after purchase. `false` on the resold
            VPS range — the provider publishes no such operation at all.
        resize_reason (str): The sentence to show when `resizable` is false. Empty when it is true.
        addons_removable (bool): Whether a bought option can be stopped. `false` on the VPS range: the provider offers
            no way to cancel one, in their API or in their own panel.
        addons_removal_reason (str):
        purchased (list[ComputeAddonPurchase]):
        available (list[ComputeAddonOffer]):
    """

    deploy_target: str
    size: str
    resizable: bool
    resize_reason: str
    addons_removable: bool
    addons_removal_reason: str
    purchased: list[ComputeAddonPurchase]
    available: list[ComputeAddonOffer]

    def to_dict(self) -> dict[str, Any]:
        deploy_target = self.deploy_target

        size = self.size

        resizable = self.resizable

        resize_reason = self.resize_reason

        addons_removable = self.addons_removable

        addons_removal_reason = self.addons_removal_reason

        purchased = []
        for purchased_item_data in self.purchased:
            purchased_item = purchased_item_data.to_dict()
            purchased.append(purchased_item)

        available = []
        for available_item_data in self.available:
            available_item = available_item_data.to_dict()
            available.append(available_item)

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "deploy_target": deploy_target,
                "size": size,
                "resizable": resizable,
                "resize_reason": resize_reason,
                "addons_removable": addons_removable,
                "addons_removal_reason": addons_removal_reason,
                "purchased": purchased,
                "available": available,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.compute_addon_offer import ComputeAddonOffer  # noqa: PLC0415
        from ..models.compute_addon_purchase import ComputeAddonPurchase  # noqa: PLC0415

        d = dict(src_dict)
        deploy_target = d.pop("deploy_target")

        size = d.pop("size")

        resizable = d.pop("resizable")

        resize_reason = d.pop("resize_reason")

        addons_removable = d.pop("addons_removable")

        addons_removal_reason = d.pop("addons_removal_reason")

        purchased = []
        _purchased = d.pop("purchased")
        for purchased_item_data in _purchased:
            purchased_item = ComputeAddonPurchase.from_dict(purchased_item_data)

            purchased.append(purchased_item)

        available = []
        _available = d.pop("available")
        for available_item_data in _available:
            available_item = ComputeAddonOffer.from_dict(available_item_data)

            available.append(available_item)

        compute_server_plan = cls(
            deploy_target=deploy_target,
            size=size,
            resizable=resizable,
            resize_reason=resize_reason,
            addons_removable=addons_removable,
            addons_removal_reason=addons_removal_reason,
            purchased=purchased,
            available=available,
        )

        return compute_server_plan
