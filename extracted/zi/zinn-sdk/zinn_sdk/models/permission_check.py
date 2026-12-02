from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.permission_state import PermissionState

T = TypeVar("T", bound="PermissionCheck")


@_attrs_define
class PermissionCheck:
    """
    Attributes:
        key (str): The machine identifier for the permission. The client owns the human-readable label and the vendor's
            own name for the grant (i18n — CLAUDE.md §2.7).
        state (PermissionState): The verdict for one permission. Three values, and the third is load-bearing: `unknown`
            is what an honest check returns when it could not reach the question — no zone on the account yet, the vendor
            down or rate-limiting, or a well-formed request refused on its content. ⛔ Collapsing it into either neighbour is
            a defect: into `pass` it becomes a green tick that lies, and into `fail` it shows a red panel for a credential
            that is completely fine.
        detail (str): What happened, in English, for an **operator** — a log line, the admin view, a support ticket.
            Composed from the HTTP status alone and never from the vendor's exception text, which can carry the request URL
            and its authorization header.

            ⛔ Not for a customer's screen. It is built in the driver layer, where there is no i18n layer to build it
            through, so a client that renders it is shipping English prose to every locale. Render `reason` instead.
        reason (str): The machine reason, for the client to translate. One of `credential_rejected`,
            `permission_denied`, `request_refused`, `not_found`, `rate_limited`, `unreachable`, `no_zone`,
            `zone_not_on_account`, `zone_vanished`, `proved`, `proved_with_leftover`, `declared_not_exercised`,
            `not_declared`, `cannot_enumerate`. Empty means no specific reason — render nothing.
        http_status (int | None): The status the check saw, when there was one. `null` means the vendor was never
            reached — which is not a verdict on the permission.
    """

    key: str
    state: PermissionState
    detail: str
    reason: str
    http_status: int | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        key = self.key

        state = self.state.value

        detail = self.detail

        reason = self.reason

        http_status: int | None
        http_status = self.http_status

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "key": key,
                "state": state,
                "detail": detail,
                "reason": reason,
                "http_status": http_status,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        key = d.pop("key")

        state = PermissionState(d.pop("state"))

        detail = d.pop("detail")

        reason = d.pop("reason")

        def _parse_http_status(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        http_status = _parse_http_status(d.pop("http_status"))

        permission_check = cls(
            key=key,
            state=state,
            detail=detail,
            reason=reason,
            http_status=http_status,
        )

        permission_check.additional_properties = d
        return permission_check

    @property
    def additional_keys(self) -> list[str]:
        return list(self.additional_properties.keys())

    def __getitem__(self, key: str) -> Any:
        return self.additional_properties[key]

    def __setitem__(self, key: str, value: Any) -> None:
        self.additional_properties[key] = value

    def __delitem__(self, key: str) -> None:
        del self.additional_properties[key]

    def __contains__(self, key: str) -> bool:
        return key in self.additional_properties
