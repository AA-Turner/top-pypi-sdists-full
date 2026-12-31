from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.domain_attach_state import DomainAttachState
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.rename_dns_record import RenameDnsRecord
    from ..models.site_rename_failure import SiteRenameFailure
    from ..models.site_rename_retrying import SiteRenameRetrying


T = TypeVar("T", bound="SiteRenameStatus")


@_attrs_define
class SiteRenameStatus:
    """
    Attributes:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        waiting_for (None | str): The domain the change is waiting for, or null.
        waiting_for_certificate (None | str): The domain whose certificate the change is securing before it switches, or
            null. The site still answers on its current domain while this is set. Only ever set when the domain resolves to
            us (`domain_state` is `getting_certificate`); a run whose name does not reach us reports it in `waiting_for`
            instead.
        dns_record (None | RenameDnsRecord):
        failed (None | SiteRenameFailure): Set when the site's latest domain change ended without moving the site (its
            primary domain is still the current one; the saga's undo is best effort); null otherwise. `reason` is a machine
            key the client explains: `dns_never_pointed` (the new name was not pointed at the site within the waiting
            period: the customer can fix their DNS and try again), `certificate_not_issued` (no certificate for the new name
            could be issued, so the site never switched: the customer can check the name's DNS and try again),
            `domain_in_other_dns_account` (the domain is held in a DNS account that is not ours and its nameservers do not
            point at us: the customer keeps their own DNS, adds `failed.dns_record` there and tries again; not a platform
            fault), `account_on_hold` (the account has no active plan or is on hold, so no certificate is ordered for it:
            the customer starts the change again once the account is active), `domain_in_use` (another site took the name
            while the change ran; never says whose), `domain_ending_not_real` (the name's ending is not a real top-level
            domain, a typo like `.cim`: read from the name, so a change still waiting on such a name reads as failed; the
            customer checks the spelling; new changes onto such a name are refused with `422
            refusal.rename.notARealDomainEnding` before any run starts) or `our_side` (any other failure: contact support).
        retrying (None | SiteRenameRetrying | Unset): Set while the change failed on our side and is paused before it
            tries again by itself (the site is still on its current domain; nothing has switched). The change can still be
            cancelled, or a different domain chosen, during this pause. Null otherwise.
        domain_state (DomainAttachState | None | Unset): The live state of the domain the change is attaching
            (`waiting_for` or `waiting_for_certificate`), read from public DNS (cached 60 s); null when no change is in
            progress. `nameservers_elsewhere` and `no_address_record` name the customer's next step; `not_attached` never
            appears here (the change is the attach).
        pointed_by_us (bool | Unset): True when the platform writes `dns_record` itself once the domain's delegation is
            live: the domain is registered with us, we hold its DNS zone, its DNS is not managed externally, and it is
            delegated to that zone (or its registrar nameservers are already our expected pair while the delegation goes
            live). False for a name whose DNS is hosted elsewhere (for example its own Cloudflare account) even when it is
            registered with us: the customer adds the record there. Always false when nothing is waiting.
    """

    site_id: UUID
    waiting_for: None | str
    waiting_for_certificate: None | str
    dns_record: None | RenameDnsRecord
    failed: None | SiteRenameFailure
    retrying: None | SiteRenameRetrying | Unset = UNSET
    domain_state: DomainAttachState | None | Unset = UNSET
    pointed_by_us: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.rename_dns_record import RenameDnsRecord  # noqa: PLC0415
        from ..models.site_rename_failure import SiteRenameFailure  # noqa: PLC0415
        from ..models.site_rename_retrying import SiteRenameRetrying  # noqa: PLC0415

        site_id = str(self.site_id)

        waiting_for: None | str
        waiting_for = self.waiting_for

        waiting_for_certificate: None | str
        waiting_for_certificate = self.waiting_for_certificate

        dns_record: dict[str, Any] | None
        if isinstance(self.dns_record, RenameDnsRecord):
            dns_record = self.dns_record.to_dict()
        else:
            dns_record = self.dns_record

        failed: dict[str, Any] | None
        if isinstance(self.failed, SiteRenameFailure):
            failed = self.failed.to_dict()
        else:
            failed = self.failed

        retrying: dict[str, Any] | None | Unset
        if isinstance(self.retrying, Unset):
            retrying = UNSET
        elif isinstance(self.retrying, SiteRenameRetrying):
            retrying = self.retrying.to_dict()
        else:
            retrying = self.retrying

        domain_state: None | str | Unset
        if isinstance(self.domain_state, Unset):
            domain_state = UNSET
        elif isinstance(self.domain_state, DomainAttachState):
            domain_state = self.domain_state.value
        else:
            domain_state = self.domain_state

        pointed_by_us = self.pointed_by_us

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "site_id": site_id,
                "waiting_for": waiting_for,
                "waiting_for_certificate": waiting_for_certificate,
                "dns_record": dns_record,
                "failed": failed,
            }
        )
        if retrying is not UNSET:
            field_dict["retrying"] = retrying
        if domain_state is not UNSET:
            field_dict["domain_state"] = domain_state
        if pointed_by_us is not UNSET:
            field_dict["pointed_by_us"] = pointed_by_us

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.rename_dns_record import RenameDnsRecord  # noqa: PLC0415
        from ..models.site_rename_failure import SiteRenameFailure  # noqa: PLC0415
        from ..models.site_rename_retrying import SiteRenameRetrying  # noqa: PLC0415

        d = dict(src_dict)
        site_id = UUID(d.pop("site_id"))

        def _parse_waiting_for(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        waiting_for = _parse_waiting_for(d.pop("waiting_for"))

        def _parse_waiting_for_certificate(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        waiting_for_certificate = _parse_waiting_for_certificate(d.pop("waiting_for_certificate"))

        def _parse_dns_record(data: object) -> None | RenameDnsRecord:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                dns_record_type_0 = RenameDnsRecord.from_dict(data)

                return dns_record_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | RenameDnsRecord, data)

        dns_record = _parse_dns_record(d.pop("dns_record"))

        def _parse_failed(data: object) -> None | SiteRenameFailure:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                failed_type_0 = SiteRenameFailure.from_dict(data)

                return failed_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | SiteRenameFailure, data)

        failed = _parse_failed(d.pop("failed"))

        def _parse_retrying(data: object) -> None | SiteRenameRetrying | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                retrying_type_0 = SiteRenameRetrying.from_dict(data)

                return retrying_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | SiteRenameRetrying | Unset, data)

        retrying = _parse_retrying(d.pop("retrying", UNSET))

        def _parse_domain_state(data: object) -> DomainAttachState | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                domain_state_type_0 = DomainAttachState(data)

                return domain_state_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(DomainAttachState | None | Unset, data)

        domain_state = _parse_domain_state(d.pop("domain_state", UNSET))

        pointed_by_us = d.pop("pointed_by_us", UNSET)

        site_rename_status = cls(
            site_id=site_id,
            waiting_for=waiting_for,
            waiting_for_certificate=waiting_for_certificate,
            dns_record=dns_record,
            failed=failed,
            retrying=retrying,
            domain_state=domain_state,
            pointed_by_us=pointed_by_us,
        )

        site_rename_status.additional_properties = d
        return site_rename_status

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
