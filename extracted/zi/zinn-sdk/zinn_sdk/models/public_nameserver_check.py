from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define

from ..models.public_nameserver_check_outcome import PublicNameserverCheckOutcome
from ..models.public_nameserver_check_slug import PublicNameserverCheckSlug

T = TypeVar("T", bound="PublicNameserverCheck")


@_attrs_define
class PublicNameserverCheck:
    """The public instruction card for one domain, plus a live reading of its delegation. The unauthenticated twin of
    `RegistrarGuide`, which serves the same card to a signed-in customer for a domain the platform already holds.

        Attributes:
            fqdn (str): The domain as we normalised it — lower-cased, trailing dot removed.
            slug (PublicNameserverCheckSlug): Which instruction set to render. ⛔ A slug, never step text — the client
                supplies its own localized steps, because step text returned from an API cannot go through the translation
                pipeline. `generic` is a real answer covering every registrar on earth, not a failure to identify one.
            registrar (None | str): The registrar exactly as the registry names it, or `null` when none was published. ⛔
                Never inferred from `slug`.
            panel_url (None | str): A deep link into that registrar's own nameserver screen, where known.
            self_serve (bool): Can we make the change for the customer with an API key they supply? Derived from which
                delegation adapters exist, never stated per registrar.
            locked (bool): The domain cannot be delegated anywhere else — true for Cloudflare Registrar, whose domains use
                Cloudflare's nameservers by design. ⛔ This is a STATE, not a failure, and it is not the same as `self_serve:
                false`: plenty of registrars we cannot automate can still be changed by hand, and those two need opposite copy.
            expected (list[str]): The nameservers to enter at the registrar. ⛔ Derived per request from the platform's own
                assignment, never written into card content — a hostname typed into a page is correct on the day it is written
                and silently wrong after any DNS change, with nothing to go red.
            observed (list[str]): What the domain points at right now — public DNS where it answered, the registry's record
                otherwise. Empty means the reading was positive and there was nothing there; it does **not** mean the reading
                failed. See `outcome`.
            outcome (PublicNameserverCheckOutcome): What we established. `delegated` = done. `propagating` = the registry
                has our pair and DNS has not caught up; the customer did it right and must simply wait. `not_delegated` = a real
                reading that it points elsewhere or nowhere. `unknown` = we could not find out. ⛔ `unknown` is not
                `not_delegated` and `propagating` is not a failure.
            recheck_after_seconds (int | None): Roughly how long to wait before checking again, or `null` when there is
                nothing to wait for. A hint about our own interface, not a claim about DNS propagation.
    """

    fqdn: str
    slug: PublicNameserverCheckSlug
    registrar: None | str
    panel_url: None | str
    self_serve: bool
    locked: bool
    expected: list[str]
    observed: list[str]
    outcome: PublicNameserverCheckOutcome
    recheck_after_seconds: int | None

    def to_dict(self) -> dict[str, Any]:
        fqdn = self.fqdn

        slug = self.slug.value

        registrar: None | str
        registrar = self.registrar

        panel_url: None | str
        panel_url = self.panel_url

        self_serve = self.self_serve

        locked = self.locked

        expected = self.expected

        observed = self.observed

        outcome = self.outcome.value

        recheck_after_seconds: int | None
        recheck_after_seconds = self.recheck_after_seconds

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "fqdn": fqdn,
                "slug": slug,
                "registrar": registrar,
                "panel_url": panel_url,
                "self_serve": self_serve,
                "locked": locked,
                "expected": expected,
                "observed": observed,
                "outcome": outcome,
                "recheck_after_seconds": recheck_after_seconds,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        fqdn = d.pop("fqdn")

        slug = PublicNameserverCheckSlug(d.pop("slug"))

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

        observed = cast(list[str], d.pop("observed"))

        outcome = PublicNameserverCheckOutcome(d.pop("outcome"))

        def _parse_recheck_after_seconds(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        recheck_after_seconds = _parse_recheck_after_seconds(d.pop("recheck_after_seconds"))

        public_nameserver_check = cls(
            fqdn=fqdn,
            slug=slug,
            registrar=registrar,
            panel_url=panel_url,
            self_serve=self_serve,
            locked=locked,
            expected=expected,
            observed=observed,
            outcome=outcome,
            recheck_after_seconds=recheck_after_seconds,
        )

        return public_nameserver_check
