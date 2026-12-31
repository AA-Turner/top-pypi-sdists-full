from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.notification_connection_health import NotificationConnectionHealth
from ..models.notification_connection_kind import NotificationConnectionKind
from ..models.notification_connection_last_delivery_error_code import NotificationConnectionLastDeliveryErrorCode
from ..models.notification_connection_verify_error_code import NotificationConnectionVerifyErrorCode
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.notification_connection_routes import NotificationConnectionRoutes


T = TypeVar("T", bound="NotificationConnection")


@_attrs_define
class NotificationConnection:
    """
    Attributes:
        id (UUID | Unset):
        kind (NotificationConnectionKind | Unset):
        label (str | Unset): Its name. Empty when the name repeats an address that `target` does not show you.
        target (str | Unset): Where it points. For a destination of the whole organisation the full value is returned
            only to those with `org.update`; others get the host of a web address, or an empty value. A phone's push token
            is never returned.
        personal (bool | Unset):
        can_change (bool | Unset): Whether you may change, test or remove this destination.
        verified (bool | Unset): Until this is true nothing is routed here. For a machine destination it becomes true
            when a real test message has been delivered; for an e-mail address it becomes true only when the RECIPIENT
            clicks the confirmation link, because any address we can type will accept our mail and that proves nothing about
            consent.
        verified_at (datetime.datetime | None | Unset):
        checked_at (datetime.datetime | None | Unset): When we last managed to LOOK, as against `verified_at` which is
            when we last PROVED it works. One field cannot answer both: without the pair, "we have not been able to reach
            your Slack for a week" renders as "verified a week ago".
        awaiting_confirmation (bool | Unset): An e-mail destination that has been sent its confirmation link and is
            waiting for the recipient. Neither verified nor failed - a third state, and showing it as "not verified" makes
            the customer press Test again instead of the recipient pressing Confirm.
        verify_error (str | Unset):
        verify_error_code (NotificationConnectionVerifyErrorCode | Unset): The TRANSLATABLE half of `verify_error`. That
            sentence is authored English and this payload is rendered in 57 other languages, so a German customer was shown
            a translated wrapper around an untranslated reason.

            ⭐ A code, never a redaction. CodeQL asked for LESS engine text on that screen and asks for the SAME information
            in the reader's language, and those pull in opposite directions: "something went wrong" would satisfy the first
            and make the second worse, because `their_endpoint_refused` is exactly the case where the customer must know it
            was their endpoint and not us.

            ⛔ Empty means no failure to describe, which includes a refusal to SPEND - a refusal is not an error and must not
            borrow an error's copy. A consumer renders its own copy per code and falls back to `verify_error` for a code it
            has never heard of, so a newer engine cannot blank an older console.
        health (NotificationConnectionHealth | Unset): `Verified` answers *did this EVER work*; this answers *is it
            working NOW*, which until W39-AM nothing on the estate could: every delivery outcome was written to the
            notification history and nothing was written back here, so a webhook that had been answering `500` for a week
            still rendered a green tick.

            ⛔ FOUR states, not two. `idle` is *proved, and nothing has been sent here yet* - forcing that into "working"
            asserts a delivery that never happened, and into "broken" alarms a customer whose destination is fine.
            `unverified` is *never proved*, which has a different remedy from `failing` (press Verify, versus go and look at
            your own server).
        last_delivery_at (datetime.datetime | None | Unset): When a real notification was last DELIVERED here, as
            against verified.
        last_failure_at (datetime.datetime | None | Unset):
        last_delivery_error (str | Unset): Why the last delivery failed, in copy WE authored, chosen from a closed table
            by what failed and where it was going (`engine.notifications.failure_copy`). It is never the provider's own
            error text. That is enforced by the code rather than promised by it - the sentence is a literal and the
            classifier never receives the exception - because the previous arrangement passed `str(exc)` straight through
            and our mail supplier's adapter names the supplier and its API URL, which then rendered verbatim on the
            customer's screen (CodeQL `py/stack-trace-exposure` alert 315). A destination the customer CHOSE may be named,
            because they can go and look at it; a supplier they never chose may not. The provider's own words go to the log
            with their chain, so support loses nothing.
        last_delivery_error_code (NotificationConnectionLastDeliveryErrorCode | Unset): The translatable half of
            `last_delivery_error`, on the same contract as `verify_error_code`. Classified by the adapter at the seam that
            knew what happened, never re-derived downstream.
        consecutive_failures (int | Unset): Reset to 0 by any success, so a destination that recovers stops reporting
            itself broken with nobody pressing anything. `failing` is three in a row - one `502` from somebody's own server
            is a bad minute, and a screen that shouts on the first one is a screen customers learn to ignore.
        signing_secret (str | Unset): Webhook destinations only, and returned ONCE on create. Use it to verify the
            `X-Zinn-Signature` header. There is no endpoint that will show it again - one would turn a read of the
            connection list into a credential disclosure.
        signing_secret_notice (str | Unset):
        routes (NotificationConnectionRoutes | Unset): The FULL grid for this connection, one boolean per notification
            topic.
        us_ca_limited (bool | Unset): An SMS/WhatsApp destination on a +1 (US/Canada) number. Its grid lists only the
            account-notice topics (payments, orders, mail DNS action needed); SEO, uptime and marketplace texts are not sent
            to it (they still come by e-mail and in the app).
    """

    id: UUID | Unset = UNSET
    kind: NotificationConnectionKind | Unset = UNSET
    label: str | Unset = UNSET
    target: str | Unset = UNSET
    personal: bool | Unset = UNSET
    can_change: bool | Unset = UNSET
    verified: bool | Unset = UNSET
    verified_at: datetime.datetime | None | Unset = UNSET
    checked_at: datetime.datetime | None | Unset = UNSET
    awaiting_confirmation: bool | Unset = UNSET
    verify_error: str | Unset = UNSET
    verify_error_code: NotificationConnectionVerifyErrorCode | Unset = UNSET
    health: NotificationConnectionHealth | Unset = UNSET
    last_delivery_at: datetime.datetime | None | Unset = UNSET
    last_failure_at: datetime.datetime | None | Unset = UNSET
    last_delivery_error: str | Unset = UNSET
    last_delivery_error_code: NotificationConnectionLastDeliveryErrorCode | Unset = UNSET
    consecutive_failures: int | Unset = UNSET
    signing_secret: str | Unset = UNSET
    signing_secret_notice: str | Unset = UNSET
    routes: NotificationConnectionRoutes | Unset = UNSET
    us_ca_limited: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id: str | Unset = UNSET
        if not isinstance(self.id, Unset):
            id = str(self.id)

        kind: str | Unset = UNSET
        if not isinstance(self.kind, Unset):
            kind = self.kind.value

        label = self.label

        target = self.target

        personal = self.personal

        can_change = self.can_change

        verified = self.verified

        verified_at: None | str | Unset
        if isinstance(self.verified_at, Unset):
            verified_at = UNSET
        elif isinstance(self.verified_at, datetime.datetime):
            verified_at = self.verified_at.isoformat()
        else:
            verified_at = self.verified_at

        checked_at: None | str | Unset
        if isinstance(self.checked_at, Unset):
            checked_at = UNSET
        elif isinstance(self.checked_at, datetime.datetime):
            checked_at = self.checked_at.isoformat()
        else:
            checked_at = self.checked_at

        awaiting_confirmation = self.awaiting_confirmation

        verify_error = self.verify_error

        verify_error_code: str | Unset = UNSET
        if not isinstance(self.verify_error_code, Unset):
            verify_error_code = self.verify_error_code.value

        health: str | Unset = UNSET
        if not isinstance(self.health, Unset):
            health = self.health.value

        last_delivery_at: None | str | Unset
        if isinstance(self.last_delivery_at, Unset):
            last_delivery_at = UNSET
        elif isinstance(self.last_delivery_at, datetime.datetime):
            last_delivery_at = self.last_delivery_at.isoformat()
        else:
            last_delivery_at = self.last_delivery_at

        last_failure_at: None | str | Unset
        if isinstance(self.last_failure_at, Unset):
            last_failure_at = UNSET
        elif isinstance(self.last_failure_at, datetime.datetime):
            last_failure_at = self.last_failure_at.isoformat()
        else:
            last_failure_at = self.last_failure_at

        last_delivery_error = self.last_delivery_error

        last_delivery_error_code: str | Unset = UNSET
        if not isinstance(self.last_delivery_error_code, Unset):
            last_delivery_error_code = self.last_delivery_error_code.value

        consecutive_failures = self.consecutive_failures

        signing_secret = self.signing_secret

        signing_secret_notice = self.signing_secret_notice

        routes: dict[str, Any] | Unset = UNSET
        if not isinstance(self.routes, Unset):
            routes = self.routes.to_dict()

        us_ca_limited = self.us_ca_limited

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if id is not UNSET:
            field_dict["id"] = id
        if kind is not UNSET:
            field_dict["kind"] = kind
        if label is not UNSET:
            field_dict["label"] = label
        if target is not UNSET:
            field_dict["target"] = target
        if personal is not UNSET:
            field_dict["personal"] = personal
        if can_change is not UNSET:
            field_dict["can_change"] = can_change
        if verified is not UNSET:
            field_dict["verified"] = verified
        if verified_at is not UNSET:
            field_dict["verified_at"] = verified_at
        if checked_at is not UNSET:
            field_dict["checked_at"] = checked_at
        if awaiting_confirmation is not UNSET:
            field_dict["awaiting_confirmation"] = awaiting_confirmation
        if verify_error is not UNSET:
            field_dict["verify_error"] = verify_error
        if verify_error_code is not UNSET:
            field_dict["verify_error_code"] = verify_error_code
        if health is not UNSET:
            field_dict["health"] = health
        if last_delivery_at is not UNSET:
            field_dict["last_delivery_at"] = last_delivery_at
        if last_failure_at is not UNSET:
            field_dict["last_failure_at"] = last_failure_at
        if last_delivery_error is not UNSET:
            field_dict["last_delivery_error"] = last_delivery_error
        if last_delivery_error_code is not UNSET:
            field_dict["last_delivery_error_code"] = last_delivery_error_code
        if consecutive_failures is not UNSET:
            field_dict["consecutive_failures"] = consecutive_failures
        if signing_secret is not UNSET:
            field_dict["signing_secret"] = signing_secret
        if signing_secret_notice is not UNSET:
            field_dict["signing_secret_notice"] = signing_secret_notice
        if routes is not UNSET:
            field_dict["routes"] = routes
        if us_ca_limited is not UNSET:
            field_dict["us_ca_limited"] = us_ca_limited

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.notification_connection_routes import NotificationConnectionRoutes  # noqa: PLC0415

        d = dict(src_dict)
        _id = d.pop("id", UNSET)
        id: UUID | Unset
        if isinstance(_id, Unset):
            id = UNSET
        else:
            id = UUID(_id)

        _kind = d.pop("kind", UNSET)
        kind: NotificationConnectionKind | Unset
        if isinstance(_kind, Unset):
            kind = UNSET
        else:
            kind = NotificationConnectionKind(_kind)

        label = d.pop("label", UNSET)

        target = d.pop("target", UNSET)

        personal = d.pop("personal", UNSET)

        can_change = d.pop("can_change", UNSET)

        verified = d.pop("verified", UNSET)

        def _parse_verified_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                verified_at_type_0 = datetime.datetime.fromisoformat(data)

                return verified_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        verified_at = _parse_verified_at(d.pop("verified_at", UNSET))

        def _parse_checked_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                checked_at_type_0 = datetime.datetime.fromisoformat(data)

                return checked_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        checked_at = _parse_checked_at(d.pop("checked_at", UNSET))

        awaiting_confirmation = d.pop("awaiting_confirmation", UNSET)

        verify_error = d.pop("verify_error", UNSET)

        _verify_error_code = d.pop("verify_error_code", UNSET)
        verify_error_code: NotificationConnectionVerifyErrorCode | Unset
        if isinstance(_verify_error_code, Unset):
            verify_error_code = UNSET
        else:
            verify_error_code = NotificationConnectionVerifyErrorCode(_verify_error_code)

        _health = d.pop("health", UNSET)
        health: NotificationConnectionHealth | Unset
        if isinstance(_health, Unset):
            health = UNSET
        else:
            health = NotificationConnectionHealth(_health)

        def _parse_last_delivery_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_delivery_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_delivery_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        last_delivery_at = _parse_last_delivery_at(d.pop("last_delivery_at", UNSET))

        def _parse_last_failure_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_failure_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_failure_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        last_failure_at = _parse_last_failure_at(d.pop("last_failure_at", UNSET))

        last_delivery_error = d.pop("last_delivery_error", UNSET)

        _last_delivery_error_code = d.pop("last_delivery_error_code", UNSET)
        last_delivery_error_code: NotificationConnectionLastDeliveryErrorCode | Unset
        if isinstance(_last_delivery_error_code, Unset):
            last_delivery_error_code = UNSET
        else:
            last_delivery_error_code = NotificationConnectionLastDeliveryErrorCode(_last_delivery_error_code)

        consecutive_failures = d.pop("consecutive_failures", UNSET)

        signing_secret = d.pop("signing_secret", UNSET)

        signing_secret_notice = d.pop("signing_secret_notice", UNSET)

        _routes = d.pop("routes", UNSET)
        routes: NotificationConnectionRoutes | Unset
        if isinstance(_routes, Unset):
            routes = UNSET
        else:
            routes = NotificationConnectionRoutes.from_dict(_routes)

        us_ca_limited = d.pop("us_ca_limited", UNSET)

        notification_connection = cls(
            id=id,
            kind=kind,
            label=label,
            target=target,
            personal=personal,
            can_change=can_change,
            verified=verified,
            verified_at=verified_at,
            checked_at=checked_at,
            awaiting_confirmation=awaiting_confirmation,
            verify_error=verify_error,
            verify_error_code=verify_error_code,
            health=health,
            last_delivery_at=last_delivery_at,
            last_failure_at=last_failure_at,
            last_delivery_error=last_delivery_error,
            last_delivery_error_code=last_delivery_error_code,
            consecutive_failures=consecutive_failures,
            signing_secret=signing_secret,
            signing_secret_notice=signing_secret_notice,
            routes=routes,
            us_ca_limited=us_ca_limited,
        )

        notification_connection.additional_properties = d
        return notification_connection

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
