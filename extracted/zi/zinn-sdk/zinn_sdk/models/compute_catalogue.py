from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define

from ..models.deploy_target import DeployTarget
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.compute_catalogue_panel import ComputeCataloguePanel
    from ..models.compute_provider import ComputeProvider
    from ..models.compute_tier import ComputeTier


T = TypeVar("T", bound="ComputeCatalogue")


@_attrs_define
class ComputeCatalogue:
    """Everything the server order screen is built from. ⛔ Nothing about a provider, a zone, a size or an optimisation may
    be authored in a client: a combination a client invented is one the provider refuses *inside provisioning*, where
    all the customer sees is a machine that failed.

        Attributes:
            data (list[ComputeProvider]): The platforms a machine can be placed on.
            tiers (list[ComputeTier]): The tiers we sell on this range.
            can_order (bool): Whether anything here can actually be ordered — any orderable tier, or any provider size. It
                exists so a screen can say *"this cannot be ordered yet"* instead of rendering a button that `422`s.
            available_targets (list[DeployTarget] | Unset): The compute ranges that have a provider account behind them —
                derived from the platform's provider-account pool, never listed by hand. An order screen offers only these. A
                range NOT in this list is answered with empty `data` and `can_order: false` rather than a `503`, so the screen
                is never left with nothing to switch to (W43-45).
            panel (ComputeCataloguePanel | Unset): CLOUD-U2 (P3-007): whether "With the Zinn® panel" can be ordered on this
                range. The machine half — an image in `images` and at least `min_ram_mb` of memory — is judged per size with
                these numbers by the screen and again by the order, which refuses `422`.
    """

    data: list[ComputeProvider]
    tiers: list[ComputeTier]
    can_order: bool
    available_targets: list[DeployTarget] | Unset = UNSET
    panel: ComputeCataloguePanel | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        data = []
        for data_item_data in self.data:
            data_item = data_item_data.to_dict()
            data.append(data_item)

        tiers = []
        for tiers_item_data in self.tiers:
            tiers_item = tiers_item_data.to_dict()
            tiers.append(tiers_item)

        can_order = self.can_order

        available_targets: list[str] | Unset = UNSET
        if not isinstance(self.available_targets, Unset):
            available_targets = []
            for available_targets_item_data in self.available_targets:
                available_targets_item = available_targets_item_data.value
                available_targets.append(available_targets_item)

        panel: dict[str, Any] | Unset = UNSET
        if not isinstance(self.panel, Unset):
            panel = self.panel.to_dict()

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "data": data,
                "tiers": tiers,
                "can_order": can_order,
            }
        )
        if available_targets is not UNSET:
            field_dict["available_targets"] = available_targets
        if panel is not UNSET:
            field_dict["panel"] = panel

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.compute_catalogue_panel import ComputeCataloguePanel  # noqa: PLC0415
        from ..models.compute_provider import ComputeProvider  # noqa: PLC0415
        from ..models.compute_tier import ComputeTier  # noqa: PLC0415

        d = dict(src_dict)
        data = []
        _data = d.pop("data")
        for data_item_data in _data:
            data_item = ComputeProvider.from_dict(data_item_data)

            data.append(data_item)

        tiers = []
        _tiers = d.pop("tiers")
        for tiers_item_data in _tiers:
            tiers_item = ComputeTier.from_dict(tiers_item_data)

            tiers.append(tiers_item)

        can_order = d.pop("can_order")

        _available_targets = d.pop("available_targets", UNSET)
        available_targets: list[DeployTarget] | Unset = UNSET
        if _available_targets is not UNSET:
            available_targets = []
            for available_targets_item_data in _available_targets:
                available_targets_item = DeployTarget(available_targets_item_data)

                available_targets.append(available_targets_item)

        _panel = d.pop("panel", UNSET)
        panel: ComputeCataloguePanel | Unset
        if isinstance(_panel, Unset):
            panel = UNSET
        else:
            panel = ComputeCataloguePanel.from_dict(_panel)

        compute_catalogue = cls(
            data=data,
            tiers=tiers,
            can_order=can_order,
            available_targets=available_targets,
            panel=panel,
        )

        return compute_catalogue
