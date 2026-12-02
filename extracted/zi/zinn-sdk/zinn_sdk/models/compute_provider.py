from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define

from ..models.compute_provider_spec_source import ComputeProviderSpecSource

if TYPE_CHECKING:
    from ..models.compute_image import ComputeImage
    from ..models.compute_spec import ComputeSpec
    from ..models.compute_zone import ComputeZone


T = TypeVar("T", bound="ComputeProvider")


@_attrs_define
class ComputeProvider:
    """One platform a machine can be placed on, with everything the configurator needs. ⛔ Zones and sizes hang off the
    provider and are never flattened into one list: the counts are wildly asymmetric, and a picker that implies parity
    misleads the customer before they have bought anything.

        Attributes:
            id (str): Our provider id.
            label (str): The provider's display name.
            zones (list[ComputeZone]): The data centres this provider offers.
            specs (list[ComputeSpec]): The machine sizes this provider offers. See `spec_source` for where they came from.
            images (list[ComputeImage]): What a machine here can be built from. **Empty** on a provider that builds every
                machine from one fixed managed image — the resold managed range, where the runtime is the product and the
                customer has no choice to make. An empty picker is the honest render there, not a defect.
            optimisations (list[str]): Stack optimisation profiles as **provider tokens**. The customer-facing label for
                each is the client's i18n key, never this string.
            supports_disk_and_bandwidth (bool): Whether this provider takes explicit disk and bandwidth allocations. Carried
                as a fact so a form can change shape, rather than offering inputs the provider will refuse *after* the customer
                has configured everything.
            spec_source (ComputeProviderSpecSource): `vendor` when the provider published these sizes — a size it retires
                must stop being offered without a release. `catalogue` when it published none and our own sold tiers filled the
                list, in which case a size id **is** a plan code and the engine collapses the two at order time.
            private_network (bool): Whether a machine here can join a private network, and so be a node of a Kubernetes
                cluster (`POST /v1/compute/clusters`). Answered by this data centre's own supplier: the cluster form offers only
                these data centres, and an order or quote for any other is refused.
    """

    id: str
    label: str
    zones: list[ComputeZone]
    specs: list[ComputeSpec]
    images: list[ComputeImage]
    optimisations: list[str]
    supports_disk_and_bandwidth: bool
    spec_source: ComputeProviderSpecSource
    private_network: bool

    def to_dict(self) -> dict[str, Any]:
        id = self.id

        label = self.label

        zones = []
        for zones_item_data in self.zones:
            zones_item = zones_item_data.to_dict()
            zones.append(zones_item)

        specs = []
        for specs_item_data in self.specs:
            specs_item = specs_item_data.to_dict()
            specs.append(specs_item)

        images = []
        for images_item_data in self.images:
            images_item = images_item_data.to_dict()
            images.append(images_item)

        optimisations = self.optimisations

        supports_disk_and_bandwidth = self.supports_disk_and_bandwidth

        spec_source = self.spec_source.value

        private_network = self.private_network

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "id": id,
                "label": label,
                "zones": zones,
                "specs": specs,
                "images": images,
                "optimisations": optimisations,
                "supports_disk_and_bandwidth": supports_disk_and_bandwidth,
                "spec_source": spec_source,
                "private_network": private_network,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.compute_image import ComputeImage  # noqa: PLC0415
        from ..models.compute_spec import ComputeSpec  # noqa: PLC0415
        from ..models.compute_zone import ComputeZone  # noqa: PLC0415

        d = dict(src_dict)
        id = d.pop("id")

        label = d.pop("label")

        zones = []
        _zones = d.pop("zones")
        for zones_item_data in _zones:
            zones_item = ComputeZone.from_dict(zones_item_data)

            zones.append(zones_item)

        specs = []
        _specs = d.pop("specs")
        for specs_item_data in _specs:
            specs_item = ComputeSpec.from_dict(specs_item_data)

            specs.append(specs_item)

        images = []
        _images = d.pop("images")
        for images_item_data in _images:
            images_item = ComputeImage.from_dict(images_item_data)

            images.append(images_item)

        optimisations = cast(list[str], d.pop("optimisations"))

        supports_disk_and_bandwidth = d.pop("supports_disk_and_bandwidth")

        spec_source = ComputeProviderSpecSource(d.pop("spec_source"))

        private_network = d.pop("private_network")

        compute_provider = cls(
            id=id,
            label=label,
            zones=zones,
            specs=specs,
            images=images,
            optimisations=optimisations,
            supports_disk_and_bandwidth=supports_disk_and_bandwidth,
            spec_source=spec_source,
            private_network=private_network,
        )

        return compute_provider
