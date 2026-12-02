from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..models.compute_image_kind import ComputeImageKind
from ..models.compute_image_os_family import ComputeImageOsFamily
from ..types import UNSET, Unset

T = TypeVar("T", bound="ComputeImage")


@_attrs_define
class ComputeImage:
    """One thing a machine can be **built from** — an operating system or a ready-to-run application.

    ⛔ Not an entry in `ComputeProvider.optimisations`, and the difference is not cosmetic: an optimisation is a profile
    applied to a stack the provider already installed, and an image is the disk the machine boots.

        Attributes:
            id (str): The provider's own token (`ubuntu-24.04`, `wordpress`) — what an order sends as `image`. ⛔ Match on
                this and never on `label`: the label is punctuated prose and changes without notice.
            label (str): The image's display name, e.g. "Ubuntu 24.04".
            kind (ComputeImageKind): A closed pair so a picker can group "operating systems" and "one-click apps" without
                deriving the grouping from a name — which is how `wordpress` ends up filed under Ubuntu.
            architecture (str): `x86` or `arm` as the provider states it; empty means it stated none, which is a real answer
                for a provider with one architecture and must **not** read as "either".

                ⛔⛔ **Filter the picker on this.** The provider publishes x86 and ARM images as separate entries with the **same
                name**, and building an ARM machine from an x86 image is refused *after* the customer has paid.
            description (str): The provider's own longer description, where it gives one.
            os_family (ComputeImageOsFamily): `windows` for a Windows Server image (reached over Remote Desktop with the
                Administrator password, shown by `revealComputeServerAdministratorPassword`; no SSH key needed); `""` otherwise.
                Must match the chosen size's `os_family`.
            os_slug (str | Unset): The catalogue slug for this image (`ubuntu-24.04`, `alma-9`), the token an add-on's
                `supported_images` lists. Equal to `id` on the cloud range; on a dedicated server `id` is the supplier's
                distribution name ("Ubuntu 24.04 LTS base"). ⛔ Match an add-on's `supported_images` against THIS, never `id`, or
                no add-on that lists systems can be chosen on a dedicated server. An image with no known slug (an app image)
                returns `id` unchanged and matches nothing.
    """

    id: str
    label: str
    kind: ComputeImageKind
    architecture: str
    description: str
    os_family: ComputeImageOsFamily
    os_slug: str | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        id = self.id

        label = self.label

        kind = self.kind.value

        architecture = self.architecture

        description = self.description

        os_family = self.os_family.value

        os_slug = self.os_slug

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "id": id,
                "label": label,
                "kind": kind,
                "architecture": architecture,
                "description": description,
                "os_family": os_family,
            }
        )
        if os_slug is not UNSET:
            field_dict["os_slug"] = os_slug

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = d.pop("id")

        label = d.pop("label")

        kind = ComputeImageKind(d.pop("kind"))

        architecture = d.pop("architecture")

        description = d.pop("description")

        os_family = ComputeImageOsFamily(d.pop("os_family"))

        os_slug = d.pop("os_slug", UNSET)

        compute_image = cls(
            id=id,
            label=label,
            kind=kind,
            architecture=architecture,
            description=description,
            os_family=os_family,
            os_slug=os_slug,
        )

        return compute_image
