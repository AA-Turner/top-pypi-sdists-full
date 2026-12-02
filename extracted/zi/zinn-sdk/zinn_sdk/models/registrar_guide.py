from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define

from ..models.registrar_guide_slug import RegistrarGuideSlug

T = TypeVar("T", bound="RegistrarGuide")


@_attrs_define
class RegistrarGuide:
    """How a customer changes this domain's delegation, keyed to the registrar the public registry says holds it.

    Attributes:
        slug (RegistrarGuideSlug): Which instruction set to render. ⛔ A slug, never step text — a client supplies its
            own localized steps. `generic` is a real answer covering every registrar. `unregistered` means the registry
            answered that it holds no record of this name (an RDAP `404` from the registry for its TLD): there is no
            registrar, no steps, `panel_url` and `registrar` are null and `nameservers` is empty.
        registrar (None | str): The registrar exactly as the registry names it, or `null` when none was published. ⛔
            Never inferred from `slug`: showing a brand name the registry did not state would present our guess as the
            registry's statement.
        panel_url (None | str): A deep link into that registrar's own nameserver screen, where known.
        self_serve (bool): Can we make the change for the customer with an API key they supply? Derived from which
            delegation adapters exist, never stated per registrar.
        locked (bool): The domain cannot be delegated anywhere else — true for Cloudflare Registrar. ⛔ A STATE, not a
            failure, and not the same as `self_serve: false`.
        expected (list[str]): The nameservers this domain should be set to. Resolved from the zone's own nameservers
            first, so a provider-assigned pair is reported rather than a fleet-wide constant.
        nameservers (list[str]): Where the registry says the domain delegates right now.
    """

    slug: RegistrarGuideSlug
    registrar: None | str
    panel_url: None | str
    self_serve: bool
    locked: bool
    expected: list[str]
    nameservers: list[str]

    def to_dict(self) -> dict[str, Any]:
        slug = self.slug.value

        registrar: None | str
        registrar = self.registrar

        panel_url: None | str
        panel_url = self.panel_url

        self_serve = self.self_serve

        locked = self.locked

        expected = self.expected

        nameservers = self.nameservers

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "slug": slug,
                "registrar": registrar,
                "panel_url": panel_url,
                "self_serve": self_serve,
                "locked": locked,
                "expected": expected,
                "nameservers": nameservers,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        slug = RegistrarGuideSlug(d.pop("slug"))

        def _parse_registrar(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        registrar = _parse_registrar(d.pop("registrar"))

        def _parse_panel_url(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        panel_url = _parse_panel_url(d.pop("panel_url"))

        self_serve = d.pop("self_serve")

        locked = d.pop("locked")

        expected = cast(list[str], d.pop("expected"))

        nameservers = cast(list[str], d.pop("nameservers"))

        registrar_guide = cls(
            slug=slug,
            registrar=registrar,
            panel_url=panel_url,
            self_serve=self_serve,
            locked=locked,
            expected=expected,
            nameservers=nameservers,
        )

        return registrar_guide
