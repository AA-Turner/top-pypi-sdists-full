from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define

from ..models.compute_add_on_assignment_applies_at import ComputeAddOnAssignmentAppliesAt
from ..models.compute_add_on_assignment_kind import ComputeAddOnAssignmentKind
from ..models.compute_add_on_assignment_state import ComputeAddOnAssignmentState

T = TypeVar("T", bound="ComputeAddOnAssignment")


@_attrs_define
class ComputeAddOnAssignment:
    """One machine's add-on — what was bought, what it costs, and where it has got to.

    ⛔ **Never carries the licence key or the vendor's reference.** Key material belongs in Vault; a serial on a tenant-
    facing payload is a serial in every log line, every backup and every support screenshot.

        Attributes:
            code (str):
            panel_login_step (str): PLESK-SSO self-serve (`docs/1112` §6): `""` idle, `enabling` while a customer-consented
                enable run holds their one-time access, otherwise the reason token the last run stopped on (`panel_unreachable`,
                `panel_key_refused`, `egress_not_pinned`, …). A token the client translates, never a sentence.
            panel_connection_id (None | UUID): PLESK-SSO (`docs/1112`): the panel connection behind **Open Plesk** on this
                machine. `null` until the platform's Plesk key is enrolled and the panel has proved it can mint a one-time
                login. The click calls `POST /v1/panels/connections/{id}/login-link` — single-use, audited. ⛔ An id, never a URL
                or a credential.
            kind (ComputeAddOnAssignmentKind):
            applies_at (ComputeAddOnAssignmentAppliesAt): ⭐ Sent so the screen can say what *happened* rather than inferring
                it from `state`: an add-on that restarted the machine and one that did not are different promises, and the
                customer needs the difference after the fact as well as before.
            state (ComputeAddOnAssignmentState): ⭐ `pending` is a real state and not a spinner: an IP-bound licence cannot
                be bought until the machine has an address, so a freshly ordered add-on is genuinely waiting for the build.
                `failed` means the vendor refused, or the install did not succeed — the machine is unaffected and `message` says
                why in a sentence the customer reads.

                `queued` means it is bought and **waiting for a licence** somebody has to free. ⚖️ Owner ruling 2026-08-31: an
                empty seat pool queues the order rather than refusing it, so the customer keeps their place. Nothing is charged
                in this state.

                `installing` means the install is running **on the machine right now**. A real state and not a spinner: a Plesk
                install is around fifteen minutes and a CloudLinux conversion restarts the box, so a customer refreshing the
                page must be told what is happening to their server. Cancelling is refused while this is true.
            install_step (str): Where the install run has got to — `preflight`, `licence`, `waiting_for_licence`, `install`,
                `reboot`, `verify`, `done`, or the reason it stopped (`panel_present`, `conflicting_stack`, `not_enough_memory`,
                `not_enough_disk`, `unsupported_os`, `no_network`, `install_failed`, `reboot_no_return`, `not_installed`,
                `unestablished`, `vendor_refused`, `refused`, `vendor_unavailable`, `error`). Empty before an install starts.

                ⛔ **A machine-readable token, never a sentence.** The dashboard owns the wording in every locale it ships
                (§2.19); an English string here would reach a customer untranslated at the exact moment we are refusing them
                something they tried to buy.

                ⛔ `unestablished` means the preflight ran and its answer could not be parsed — deliberately **not** collapsed
                into the nearest real reason. A refusal we cannot name has established nothing (§2.44).
            install_started_at (datetime.datetime | None): When the install run began on the box. ⛔ Distinct from when it
                was bought and from `activated_at`: a queued order has been bought and has neither of the others, which is
                exactly the state a customer needs to see.
            install_finished_at (datetime.datetime | None):
            price_minor (int): What the customer is charged, in integer minor units, **frozen at purchase**. ⛔ A copy rather
                than a join: the catalogue price is editable in admin and a customer's bill must not move because an operator
                repriced the range.
            currency (str):
            message (str): Why it failed, in a sentence the customer reads, when `state` is `failed`.

                ⛔⛤ **It is NOT empty on every other state, and a client that assumes so will hide the one thing a customer needs
                to act on.** On an **`active`** row it may carry a machine-readable NOTE about something that is not as good as
                it should be while the add-on still works — today `licence_key_unavailable` or `licence_key_refused` (#4645: the
                panel is installed and running on its own trial key because the licence we bought could not be applied). That is
                deliberately not a failure: the customer is being served, so it renders as a warning beside a working add-on
                rather than as an error. Render an unrecognised value as nothing rather than as raw text.
            activated_at (datetime.datetime | None):
    """

    code: str
    panel_login_step: str
    panel_connection_id: None | UUID
    kind: ComputeAddOnAssignmentKind
    applies_at: ComputeAddOnAssignmentAppliesAt
    state: ComputeAddOnAssignmentState
    install_step: str
    install_started_at: datetime.datetime | None
    install_finished_at: datetime.datetime | None
    price_minor: int
    currency: str
    message: str
    activated_at: datetime.datetime | None

    def to_dict(self) -> dict[str, Any]:
        code = self.code

        panel_login_step = self.panel_login_step

        panel_connection_id: None | str
        if isinstance(self.panel_connection_id, UUID):
            panel_connection_id = str(self.panel_connection_id)
        else:
            panel_connection_id = self.panel_connection_id

        kind = self.kind.value

        applies_at = self.applies_at.value

        state = self.state.value

        install_step = self.install_step

        install_started_at: None | str
        if isinstance(self.install_started_at, datetime.datetime):
            install_started_at = self.install_started_at.isoformat()
        else:
            install_started_at = self.install_started_at

        install_finished_at: None | str
        if isinstance(self.install_finished_at, datetime.datetime):
            install_finished_at = self.install_finished_at.isoformat()
        else:
            install_finished_at = self.install_finished_at

        price_minor = self.price_minor

        currency = self.currency

        message = self.message

        activated_at: None | str
        if isinstance(self.activated_at, datetime.datetime):
            activated_at = self.activated_at.isoformat()
        else:
            activated_at = self.activated_at

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "code": code,
                "panel_login_step": panel_login_step,
                "panel_connection_id": panel_connection_id,
                "kind": kind,
                "applies_at": applies_at,
                "state": state,
                "install_step": install_step,
                "install_started_at": install_started_at,
                "install_finished_at": install_finished_at,
                "price_minor": price_minor,
                "currency": currency,
                "message": message,
                "activated_at": activated_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        code = d.pop("code")

        panel_login_step = d.pop("panel_login_step")

        def _parse_panel_connection_id(data: object) -> None | UUID:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                panel_connection_id_type_0 = UUID(data)

                return panel_connection_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | UUID, data)

        panel_connection_id = _parse_panel_connection_id(d.pop("panel_connection_id"))

        kind = ComputeAddOnAssignmentKind(d.pop("kind"))

        applies_at = ComputeAddOnAssignmentAppliesAt(d.pop("applies_at"))

        state = ComputeAddOnAssignmentState(d.pop("state"))

        install_step = d.pop("install_step")

        def _parse_install_started_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                install_started_at_type_0 = datetime.datetime.fromisoformat(data)

                return install_started_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        install_started_at = _parse_install_started_at(d.pop("install_started_at"))

        def _parse_install_finished_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                install_finished_at_type_0 = datetime.datetime.fromisoformat(data)

                return install_finished_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        install_finished_at = _parse_install_finished_at(d.pop("install_finished_at"))

        price_minor = d.pop("price_minor")

        currency = d.pop("currency")

        message = d.pop("message")

        def _parse_activated_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                activated_at_type_0 = datetime.datetime.fromisoformat(data)

                return activated_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        activated_at = _parse_activated_at(d.pop("activated_at"))

        compute_add_on_assignment = cls(
            code=code,
            panel_login_step=panel_login_step,
            panel_connection_id=panel_connection_id,
            kind=kind,
            applies_at=applies_at,
            state=state,
            install_step=install_step,
            install_started_at=install_started_at,
            install_finished_at=install_finished_at,
            price_minor=price_minor,
            currency=currency,
            message=message,
            activated_at=activated_at,
        )

        return compute_add_on_assignment
