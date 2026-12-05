from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.compute_catalogue_panel_image_providers import ComputeCataloguePanelImageProviders
    from ..models.compute_panel_build_wait_type_0 import ComputePanelBuildWaitType0


T = TypeVar("T", bound="ComputeCataloguePanel")


@_attrs_define
class ComputeCataloguePanel:
    """CLOUD-U2 (P3-007): whether "With the Zinn® panel" can be ordered on this range. The machine half — an image in
    `images` and at least `min_ram_mb` of memory — is judged per size with these numbers by the screen and again by the
    order, which refuses `422`.

        Attributes:
            offered (bool):
            min_ram_mb (int):
            images (list[str]): The operating-system images the panel can be installed on, as normalised keys (`alma-9`);
                empty when the panel is not offered. An order with the panel on any other image is refused `422`
                (`refusal.compute.panelImageNotSupported`).
            refusal (None | str): The refusal key naming why this range cannot have the panel, or null.
            build_wait (ComputePanelBuildWaitType0 | None): P3-005: how long a server ordered now with the Zinn® panel
                should take to be ready for sites. A panel server is built on a bounded number of build slots; the rest wait for
                one, so the screen states the wait BEFORE payment. `estimated_minutes` is one build (measured median, or the
                measured typical build when there is no recent sample) per full round of slots ahead plus this order's own,
                rounded up to 5. Null when the panel is not offered on the range or the queue could not be read — never a
                guessed estimate. Cached for 60 seconds.
            image_providers (ComputeCataloguePanelImageProviders | Unset): TESTSERVER r1 (2026-12-04). An image in `images`
                that the panel is proven on in only some data centres maps to the provider ids (as in `data[].id`) that may take
                it with the panel; an image absent here has no such limit. The picker hides the image with the panel on any
                other data centre, and the order refuses that pair `422` (`refusal.compute.panelImageNotSupported`) before
                anything is charged.
    """

    offered: bool
    min_ram_mb: int
    images: list[str]
    refusal: None | str
    build_wait: ComputePanelBuildWaitType0 | None
    image_providers: ComputeCataloguePanelImageProviders | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        from ..models.compute_panel_build_wait_type_0 import ComputePanelBuildWaitType0  # noqa: PLC0415

        offered = self.offered

        min_ram_mb = self.min_ram_mb

        images = self.images

        refusal: None | str
        refusal = self.refusal

        build_wait: dict[str, Any] | None
        if isinstance(self.build_wait, ComputePanelBuildWaitType0):
            build_wait = self.build_wait.to_dict()
        else:
            build_wait = self.build_wait

        image_providers: dict[str, Any] | Unset = UNSET
        if not isinstance(self.image_providers, Unset):
            image_providers = self.image_providers.to_dict()

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "offered": offered,
                "min_ram_mb": min_ram_mb,
                "images": images,
                "refusal": refusal,
                "build_wait": build_wait,
            }
        )
        if image_providers is not UNSET:
            field_dict["image_providers"] = image_providers

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.compute_catalogue_panel_image_providers import ComputeCataloguePanelImageProviders  # noqa: PLC0415
        from ..models.compute_panel_build_wait_type_0 import ComputePanelBuildWaitType0  # noqa: PLC0415

        d = dict(src_dict)
        offered = d.pop("offered")

        min_ram_mb = d.pop("min_ram_mb")

        images = cast(list[str], d.pop("images"))

        def _parse_refusal(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        refusal = _parse_refusal(d.pop("refusal"))

        def _parse_build_wait(data: object) -> ComputePanelBuildWaitType0 | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                componentsschemas_compute_panel_build_wait_type_0 = ComputePanelBuildWaitType0.from_dict(data)

                return componentsschemas_compute_panel_build_wait_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(ComputePanelBuildWaitType0 | None, data)

        build_wait = _parse_build_wait(d.pop("build_wait"))

        _image_providers = d.pop("image_providers", UNSET)
        image_providers: ComputeCataloguePanelImageProviders | Unset
        if isinstance(_image_providers, Unset):
            image_providers = UNSET
        else:
            image_providers = ComputeCataloguePanelImageProviders.from_dict(_image_providers)

        compute_catalogue_panel = cls(
            offered=offered,
            min_ram_mb=min_ram_mb,
            images=images,
            refusal=refusal,
            build_wait=build_wait,
            image_providers=image_providers,
        )

        return compute_catalogue_panel
