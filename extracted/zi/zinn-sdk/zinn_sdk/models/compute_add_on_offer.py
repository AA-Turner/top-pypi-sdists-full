from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define

from ..models.compute_add_on_offer_applies_at import ComputeAddOnOfferAppliesAt
from ..models.compute_add_on_offer_kind import ComputeAddOnOfferKind
from ..models.compute_add_on_offer_unavailable_reason import ComputeAddOnOfferUnavailableReason
from ..types import UNSET, Unset

T = TypeVar("T", bound="ComputeAddOnOffer")


@_attrs_define
class ComputeAddOnOffer:
    """One row of the add-on picker — what it is, what it costs the customer, and whether they can have it right now.

    ⛔ **Carries `orderable` and `unavailable_reason` rather than simply omitting an unorderable row.** A tier that
    vanishes teaches a customer nothing; "we have run out of licences" is a sentence they can act on, and it is the
    difference between a product that looks broken and one that is honest about a supply constraint.

    ⛔ **There is deliberately no cost field.** What the vendor charges us is on the catalogue row for the admin margin
    ledger; rendered beside the sell price it is a margin leak — the same reason `ComputeSpec` carries no price.

        Attributes:
            code (str): Stable catalogue key — `bare`, `cloudlinux`, `plesk_web_pro`, `managed`.
            kind (ComputeAddOnOfferKind): How it is fulfilled, and the states differ. `licence_automated` is bought and
                released through a vendor API unattended; `licence_pooled` comes from a stock of spare serials because the
                vendor's release is manual in its own portal; `service` is a support promise with no software at all; `none` is
                bare.
            applies_at (ComputeAddOnOfferAppliesAt): ⛔ **A product fact the customer must see before they buy, and the four
                values are four different promises about their disk.**

                `running` — installs over SSH on a machine that is already up, without a reboot and **without touching the data
                on it**. Plesk is this: the vendor's one-click installer takes around fifteen minutes on a live server.

                `running_reboot` — the same, and then the machine **restarts once**. CloudLinux is this: `cldeploy` converts the
                running system in place and swaps the kernel, and the data survives. The customer is told about the restart
                before they confirm.

                `any_time` — nothing has to be installed for it to be true (the managed service).

                `build` — genuinely installable **only** while the machine is being built, so adding it later needs a rebuild,
                which erases the disk. ⛔⛤ **Nothing in the catalogue is `build` today.** Until 2026-08-31 CloudLinux and both
                Plesk editions were, on the reasoning that cloud-init runs only at create — which is true of cloud-init and
                false of the products. See `docs/314`.
            amount_minor (int): Sell price in integer minor units (§2.8). `0` for bare.
            currency (str):
            orderable (bool): Whether it can be bought right now — a question about stock, not configuration.
            supported_images (list[str]): Exact operating-system image ids this add-on installs on. ⛔ **An EMPTY array means
                any**, not none — most add-ons install nothing and constrain nothing.

                ⛔⛔ Without this a customer can buy CloudLinux on Debian: `cldeploy` converts RHEL-family systems only, and the
                range publishes Ubuntu, Debian, Fedora and openSUSE alongside AlmaLinux, Rocky and CentOS Stream. The licence
                would be bought and billed, the machine would build, and the cloud-init would run a script that cannot work —
                **a healthy server with the software simply absent and no error anywhere.** A client should narrow its OS picker
                by this; the engine refuses the pair independently, at add-to-cart and again at purchase.
            unavailable_reason (ComputeAddOnOfferUnavailableReason): Empty when orderable. ⛔ Present as an empty string
                rather than absent, so a client never has to write an existence check before a value check. `out_of_stock`
                resolves on its own when a serial is released; `unstocked` means no pool exists behind the row and needs an
                operator.
            arm_supported_images (list[str] | None | Unset): s1014 VPS-RANGES r15. The image ids this add-on installs on an
                **Arm** size. `null` = not sold on Arm at all (CloudLinux, LiteSpeed, KernelCare); an empty array = any Arm
                image; Plesk = `["ubuntu-22.04"]` (owner ruling 2026-10-23). The order screen hides a `null` add-on when an Arm
                size is chosen; the cart refuses it too.
    """

    code: str
    kind: ComputeAddOnOfferKind
    applies_at: ComputeAddOnOfferAppliesAt
    amount_minor: int
    currency: str
    orderable: bool
    supported_images: list[str]
    unavailable_reason: ComputeAddOnOfferUnavailableReason
    arm_supported_images: list[str] | None | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        code = self.code

        kind = self.kind.value

        applies_at = self.applies_at.value

        amount_minor = self.amount_minor

        currency = self.currency

        orderable = self.orderable

        supported_images = self.supported_images

        unavailable_reason = self.unavailable_reason.value

        arm_supported_images: list[str] | None | Unset
        if isinstance(self.arm_supported_images, Unset):
            arm_supported_images = UNSET
        elif isinstance(self.arm_supported_images, list):
            arm_supported_images = self.arm_supported_images

        else:
            arm_supported_images = self.arm_supported_images

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "code": code,
                "kind": kind,
                "applies_at": applies_at,
                "amount_minor": amount_minor,
                "currency": currency,
                "orderable": orderable,
                "supported_images": supported_images,
                "unavailable_reason": unavailable_reason,
            }
        )
        if arm_supported_images is not UNSET:
            field_dict["arm_supported_images"] = arm_supported_images

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        code = d.pop("code")

        kind = ComputeAddOnOfferKind(d.pop("kind"))

        applies_at = ComputeAddOnOfferAppliesAt(d.pop("applies_at"))

        amount_minor = d.pop("amount_minor")

        currency = d.pop("currency")

        orderable = d.pop("orderable")

        supported_images = cast(list[str], d.pop("supported_images"))

        unavailable_reason = ComputeAddOnOfferUnavailableReason(d.pop("unavailable_reason"))

        def _parse_arm_supported_images(data: object) -> list[str] | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, list):
                    raise TypeError()
                arm_supported_images_type_0 = cast(list[str], data)

                return arm_supported_images_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(list[str] | None | Unset, data)

        arm_supported_images = _parse_arm_supported_images(d.pop("arm_supported_images", UNSET))

        compute_add_on_offer = cls(
            code=code,
            kind=kind,
            applies_at=applies_at,
            amount_minor=amount_minor,
            currency=currency,
            orderable=orderable,
            supported_images=supported_images,
            unavailable_reason=unavailable_reason,
            arm_supported_images=arm_supported_images,
        )

        return compute_add_on_offer
