from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.mailbox_archive_state import MailboxArchiveState
from ..models.mailbox_status import MailboxStatus
from ..types import UNSET, Unset

T = TypeVar("T", bound="Mailbox")


@_attrs_define
class Mailbox:
    """One mailbox. Never carries a password — see `MailboxCreated`.

    Attributes:
        id (UUID): UUIDv7 identifier — sortable by creation time. Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        address (str): The full address.
        local (str): The part before the `@`.
        quota_mb (int): This mailbox's size in MB. `0` means no cap.
        quota_ceiling_mb (int): The largest size, in MB, `updateMailbox` will accept for this mailbox: the plan's size,
            lifted by a 25 GB or 50 GB size bought for this mailbox while it is paid for. `0` means no cap. A larger
            `quota_mb` is refused.
        used_mb (int): How much of it is used, as the mail backend last reported it. Refreshed by the hourly reconcile,
            so it is a recent figure rather than a live one.
        percent_used (int): How full, 0-100. Always `0` for an uncapped mailbox — a percentage of "no limit" is
            meaningless, not zero-ish. Read `usage_checked_at` before showing it: this is also `0` for a mailbox that has
            never been measured, and rendering "0% full" for "not measured yet" would be a confident lie.
        send_enabled (bool):
        receive_enabled (bool):
        status (MailboxStatus): One mailbox's state.
        system_managed (bool): **We** created this mailbox when the domain was provisioned; the customer did not ask for
            it. It is the address the site itself sends from, so `deleteMailbox` and `renameMailbox` refuse it with a `422`
            — and **nothing else about it is restricted**. Its owner opens webmail, resets its password, resizes it and sets
            an auto-reply exactly like any other mailbox.

            A client should hide those two actions on a `system_managed` mailbox rather than offer them and report the
            refusal, and should explain why the mailbox is there.
        archive_available (bool): Whether this mailbox's mail server can keep a mail archive. The archive extra
            (`mailbox_archive`) is offered only when this is `true`; buying it for a mailbox where it is `false` is refused.
        archive_state (MailboxArchiveState): The mailbox's archive. `on`: a read-only copy of every message the mailbox
            receives is being kept. `stopped`: the extra ended, nothing new is copied and the copy is kept read-only until
            `archive_kept_until`, then deleted; buying it again before then resumes the same archive. `off`: no archive.
        created_at (datetime.datetime):
        usage_checked_at (datetime.datetime | None | Unset): When the backend was last asked. `null` until the first
            sweep sees it.
        send_suspended_at (datetime.datetime | None | Unset): When we paused this mailbox's sending because most of its
            recent mail was permanently refused (W43-72). null = not paused.
        send_suspended_reason (str | Unset): The counts that decided the pause, in plain words. Empty when not paused.
        credential_changed_at (datetime.datetime | None | Unset): When the mailbox's password was last set through us —
            chosen or generated in the dashboard, or changed from webmail. Never the password itself. `null` = not changed
            since this was recorded.
        recovery_email (str | Unset): The opt-in recovery address a forgotten password can be reset through (empty when
            none). Set with `setMailboxRecovery`.
        recovery_verified (bool | Unset): Whether the recovery address has opened its verification link.
        self_reset_available (bool | Unset): Whether forgotten-password self-reset is switched on for this deployment.
            While it is off, `setMailboxRecovery` answers `422`.
        migration_access_until (datetime.datetime | None | Unset): A move may copy mail INTO this mailbox until then (an
            import credential our team issued); `null` when there is none. Never who, never the credential.
        archive_kept_until (datetime.datetime | None | Unset): When a `stopped` archive is deleted; `null` otherwise.
    """

    id: UUID
    address: str
    local: str
    quota_mb: int
    quota_ceiling_mb: int
    used_mb: int
    percent_used: int
    send_enabled: bool
    receive_enabled: bool
    status: MailboxStatus
    system_managed: bool
    archive_available: bool
    archive_state: MailboxArchiveState
    created_at: datetime.datetime
    usage_checked_at: datetime.datetime | None | Unset = UNSET
    send_suspended_at: datetime.datetime | None | Unset = UNSET
    send_suspended_reason: str | Unset = UNSET
    credential_changed_at: datetime.datetime | None | Unset = UNSET
    recovery_email: str | Unset = UNSET
    recovery_verified: bool | Unset = UNSET
    self_reset_available: bool | Unset = UNSET
    migration_access_until: datetime.datetime | None | Unset = UNSET
    archive_kept_until: datetime.datetime | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        address = self.address

        local = self.local

        quota_mb = self.quota_mb

        quota_ceiling_mb = self.quota_ceiling_mb

        used_mb = self.used_mb

        percent_used = self.percent_used

        send_enabled = self.send_enabled

        receive_enabled = self.receive_enabled

        status = self.status.value

        system_managed = self.system_managed

        archive_available = self.archive_available

        archive_state = self.archive_state.value

        created_at = self.created_at.isoformat()

        usage_checked_at: None | str | Unset
        if isinstance(self.usage_checked_at, Unset):
            usage_checked_at = UNSET
        elif isinstance(self.usage_checked_at, datetime.datetime):
            usage_checked_at = self.usage_checked_at.isoformat()
        else:
            usage_checked_at = self.usage_checked_at

        send_suspended_at: None | str | Unset
        if isinstance(self.send_suspended_at, Unset):
            send_suspended_at = UNSET
        elif isinstance(self.send_suspended_at, datetime.datetime):
            send_suspended_at = self.send_suspended_at.isoformat()
        else:
            send_suspended_at = self.send_suspended_at

        send_suspended_reason = self.send_suspended_reason

        credential_changed_at: None | str | Unset
        if isinstance(self.credential_changed_at, Unset):
            credential_changed_at = UNSET
        elif isinstance(self.credential_changed_at, datetime.datetime):
            credential_changed_at = self.credential_changed_at.isoformat()
        else:
            credential_changed_at = self.credential_changed_at

        recovery_email = self.recovery_email

        recovery_verified = self.recovery_verified

        self_reset_available = self.self_reset_available

        migration_access_until: None | str | Unset
        if isinstance(self.migration_access_until, Unset):
            migration_access_until = UNSET
        elif isinstance(self.migration_access_until, datetime.datetime):
            migration_access_until = self.migration_access_until.isoformat()
        else:
            migration_access_until = self.migration_access_until

        archive_kept_until: None | str | Unset
        if isinstance(self.archive_kept_until, Unset):
            archive_kept_until = UNSET
        elif isinstance(self.archive_kept_until, datetime.datetime):
            archive_kept_until = self.archive_kept_until.isoformat()
        else:
            archive_kept_until = self.archive_kept_until

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "address": address,
                "local": local,
                "quota_mb": quota_mb,
                "quota_ceiling_mb": quota_ceiling_mb,
                "used_mb": used_mb,
                "percent_used": percent_used,
                "send_enabled": send_enabled,
                "receive_enabled": receive_enabled,
                "status": status,
                "system_managed": system_managed,
                "archive_available": archive_available,
                "archive_state": archive_state,
                "created_at": created_at,
            }
        )
        if usage_checked_at is not UNSET:
            field_dict["usage_checked_at"] = usage_checked_at
        if send_suspended_at is not UNSET:
            field_dict["send_suspended_at"] = send_suspended_at
        if send_suspended_reason is not UNSET:
            field_dict["send_suspended_reason"] = send_suspended_reason
        if credential_changed_at is not UNSET:
            field_dict["credential_changed_at"] = credential_changed_at
        if recovery_email is not UNSET:
            field_dict["recovery_email"] = recovery_email
        if recovery_verified is not UNSET:
            field_dict["recovery_verified"] = recovery_verified
        if self_reset_available is not UNSET:
            field_dict["self_reset_available"] = self_reset_available
        if migration_access_until is not UNSET:
            field_dict["migration_access_until"] = migration_access_until
        if archive_kept_until is not UNSET:
            field_dict["archive_kept_until"] = archive_kept_until

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        address = d.pop("address")

        local = d.pop("local")

        quota_mb = d.pop("quota_mb")

        quota_ceiling_mb = d.pop("quota_ceiling_mb")

        used_mb = d.pop("used_mb")

        percent_used = d.pop("percent_used")

        send_enabled = d.pop("send_enabled")

        receive_enabled = d.pop("receive_enabled")

        status = MailboxStatus(d.pop("status"))

        system_managed = d.pop("system_managed")

        archive_available = d.pop("archive_available")

        archive_state = MailboxArchiveState(d.pop("archive_state"))

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        def _parse_usage_checked_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                usage_checked_at_type_0 = datetime.datetime.fromisoformat(data)

                return usage_checked_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        usage_checked_at = _parse_usage_checked_at(d.pop("usage_checked_at", UNSET))

        def _parse_send_suspended_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                send_suspended_at_type_0 = datetime.datetime.fromisoformat(data)

                return send_suspended_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        send_suspended_at = _parse_send_suspended_at(d.pop("send_suspended_at", UNSET))

        send_suspended_reason = d.pop("send_suspended_reason", UNSET)

        def _parse_credential_changed_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                credential_changed_at_type_0 = datetime.datetime.fromisoformat(data)

                return credential_changed_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        credential_changed_at = _parse_credential_changed_at(d.pop("credential_changed_at", UNSET))

        recovery_email = d.pop("recovery_email", UNSET)

        recovery_verified = d.pop("recovery_verified", UNSET)

        self_reset_available = d.pop("self_reset_available", UNSET)

        def _parse_migration_access_until(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                migration_access_until_type_0 = datetime.datetime.fromisoformat(data)

                return migration_access_until_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        migration_access_until = _parse_migration_access_until(d.pop("migration_access_until", UNSET))

        def _parse_archive_kept_until(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                archive_kept_until_type_0 = datetime.datetime.fromisoformat(data)

                return archive_kept_until_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        archive_kept_until = _parse_archive_kept_until(d.pop("archive_kept_until", UNSET))

        mailbox = cls(
            id=id,
            address=address,
            local=local,
            quota_mb=quota_mb,
            quota_ceiling_mb=quota_ceiling_mb,
            used_mb=used_mb,
            percent_used=percent_used,
            send_enabled=send_enabled,
            receive_enabled=receive_enabled,
            status=status,
            system_managed=system_managed,
            archive_available=archive_available,
            archive_state=archive_state,
            created_at=created_at,
            usage_checked_at=usage_checked_at,
            send_suspended_at=send_suspended_at,
            send_suspended_reason=send_suspended_reason,
            credential_changed_at=credential_changed_at,
            recovery_email=recovery_email,
            recovery_verified=recovery_verified,
            self_reset_available=self_reset_available,
            migration_access_until=migration_access_until,
            archive_kept_until=archive_kept_until,
        )

        mailbox.additional_properties = d
        return mailbox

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
