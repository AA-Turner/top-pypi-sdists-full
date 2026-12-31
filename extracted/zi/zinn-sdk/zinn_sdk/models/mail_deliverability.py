from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.mail_deliverability_required_records_item import MailDeliverabilityRequiredRecordsItem
    from ..models.mail_deliverability_wrong_records_item import MailDeliverabilityWrongRecordsItem


T = TypeVar("T", bound="MailDeliverability")


@_attrs_define
class MailDeliverability:
    """SPF/DKIM/DMARC as they stand for a domain that already has email. The three booleans are derived from the same
    report as `would_delete`, so they cannot disagree with the record list beside them.

        Attributes:
            domain (str):
            healthy (bool): All three mechanisms present and ours - nothing to publish.
            spf_ok (bool):
            dkim_ok (bool):
            dmarc_ok (bool):
            fixable (bool): Whether a one-click apply is offered. **False** over a foreign apex MX or an unreadable zone -
                the panel shows the reason instead of a button.
            needs_confirmation (bool): True when applying would replace published records, so `confirm` is required.
            existing_apex_mx (list[str]):
            foreign_mx (list[str]): Apex MX targets that are not ours - the reason a fix is refused.
            foreign_spf_includes (list[str]):
            would_delete (list[str]): Records an apply would remove or replace, as `NAME TYPE VALUE`. Listed verbatim rather
                than counted: a customer must not be able to destroy mail records without seeing which ones. A published record
                identical to one the apply would write is not listed - rewriting it with its own value changes nothing.
            zone_unreadable (bool):
            reason (str): Customer-grade English. Never a driver message.
            warnings (list[str]):
            live_mx (list[str]): The domain's MX hosts as PUBLIC DNS answers them right now (W43-09) - not our record of the
                zone. Empty when the domain publishes no MX, or when it could not be read (see `mx_readable`).
            mx_readable (bool): False when the public MX lookup failed. A failed lookup is never read as "action needed".
            mx_ok (bool): Every live MX host is one this preset publishes, and there is at least one.
            action_needed (bool): The customer's OWN DNS must change: we cannot publish to this zone and either its live MX
                does not point where this preset sends mail, or its own nameservers do not answer with the DKIM keys our relay
                signs with (`dkim_missing`). The panel then lists `required_records` with copy buttons.
            required_records (list[MailDeliverabilityRequiredRecordsItem]): The exact records to publish, as our preset
                would write them into a zone we host.
            dkim_missing (list[str] | Unset): For a domain whose DNS the customer runs: the DKIM records (`TXT <name>`) its
                own authoritative nameservers do NOT answer with. Without them mail we send for the domain is unsigned for it
                and fails DKIM alignment. Empty when all are published or when the nameservers could not be asked.
            wrong_records (list[MailDeliverabilityWrongRecordsItem] | Unset): Records in public DNS that stop the domain's
                mail although every name in them is right: a brand's MX name on an address that is not one of our mail servers
                (`change`: `found` is published, `value` is right), or our own MTA-STS policy announced beside an MX it does not
                cover (`remove`). Empty when none was seen.
    """

    domain: str
    healthy: bool
    spf_ok: bool
    dkim_ok: bool
    dmarc_ok: bool
    fixable: bool
    needs_confirmation: bool
    existing_apex_mx: list[str]
    foreign_mx: list[str]
    foreign_spf_includes: list[str]
    would_delete: list[str]
    zone_unreadable: bool
    reason: str
    warnings: list[str]
    live_mx: list[str]
    mx_readable: bool
    mx_ok: bool
    action_needed: bool
    required_records: list[MailDeliverabilityRequiredRecordsItem]
    dkim_missing: list[str] | Unset = UNSET
    wrong_records: list[MailDeliverabilityWrongRecordsItem] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        domain = self.domain

        healthy = self.healthy

        spf_ok = self.spf_ok

        dkim_ok = self.dkim_ok

        dmarc_ok = self.dmarc_ok

        fixable = self.fixable

        needs_confirmation = self.needs_confirmation

        existing_apex_mx = self.existing_apex_mx

        foreign_mx = self.foreign_mx

        foreign_spf_includes = self.foreign_spf_includes

        would_delete = self.would_delete

        zone_unreadable = self.zone_unreadable

        reason = self.reason

        warnings = self.warnings

        live_mx = self.live_mx

        mx_readable = self.mx_readable

        mx_ok = self.mx_ok

        action_needed = self.action_needed

        required_records = []
        for required_records_item_data in self.required_records:
            required_records_item = required_records_item_data.to_dict()
            required_records.append(required_records_item)

        dkim_missing: list[str] | Unset = UNSET
        if not isinstance(self.dkim_missing, Unset):
            dkim_missing = self.dkim_missing

        wrong_records: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.wrong_records, Unset):
            wrong_records = []
            for wrong_records_item_data in self.wrong_records:
                wrong_records_item = wrong_records_item_data.to_dict()
                wrong_records.append(wrong_records_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "domain": domain,
                "healthy": healthy,
                "spf_ok": spf_ok,
                "dkim_ok": dkim_ok,
                "dmarc_ok": dmarc_ok,
                "fixable": fixable,
                "needs_confirmation": needs_confirmation,
                "existing_apex_mx": existing_apex_mx,
                "foreign_mx": foreign_mx,
                "foreign_spf_includes": foreign_spf_includes,
                "would_delete": would_delete,
                "zone_unreadable": zone_unreadable,
                "reason": reason,
                "warnings": warnings,
                "live_mx": live_mx,
                "mx_readable": mx_readable,
                "mx_ok": mx_ok,
                "action_needed": action_needed,
                "required_records": required_records,
            }
        )
        if dkim_missing is not UNSET:
            field_dict["dkim_missing"] = dkim_missing
        if wrong_records is not UNSET:
            field_dict["wrong_records"] = wrong_records

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.mail_deliverability_required_records_item import MailDeliverabilityRequiredRecordsItem  # noqa: PLC0415
        from ..models.mail_deliverability_wrong_records_item import MailDeliverabilityWrongRecordsItem  # noqa: PLC0415

        d = dict(src_dict)
        domain = d.pop("domain")

        healthy = d.pop("healthy")

        spf_ok = d.pop("spf_ok")

        dkim_ok = d.pop("dkim_ok")

        dmarc_ok = d.pop("dmarc_ok")

        fixable = d.pop("fixable")

        needs_confirmation = d.pop("needs_confirmation")

        existing_apex_mx = cast(list[str], d.pop("existing_apex_mx"))

        foreign_mx = cast(list[str], d.pop("foreign_mx"))

        foreign_spf_includes = cast(list[str], d.pop("foreign_spf_includes"))

        would_delete = cast(list[str], d.pop("would_delete"))

        zone_unreadable = d.pop("zone_unreadable")

        reason = d.pop("reason")

        warnings = cast(list[str], d.pop("warnings"))

        live_mx = cast(list[str], d.pop("live_mx"))

        mx_readable = d.pop("mx_readable")

        mx_ok = d.pop("mx_ok")

        action_needed = d.pop("action_needed")

        required_records = []
        _required_records = d.pop("required_records")
        for required_records_item_data in _required_records:
            required_records_item = MailDeliverabilityRequiredRecordsItem.from_dict(required_records_item_data)

            required_records.append(required_records_item)

        dkim_missing = cast(list[str], d.pop("dkim_missing", UNSET))

        _wrong_records = d.pop("wrong_records", UNSET)
        wrong_records: list[MailDeliverabilityWrongRecordsItem] | Unset = UNSET
        if _wrong_records is not UNSET:
            wrong_records = []
            for wrong_records_item_data in _wrong_records:
                wrong_records_item = MailDeliverabilityWrongRecordsItem.from_dict(wrong_records_item_data)

                wrong_records.append(wrong_records_item)

        mail_deliverability = cls(
            domain=domain,
            healthy=healthy,
            spf_ok=spf_ok,
            dkim_ok=dkim_ok,
            dmarc_ok=dmarc_ok,
            fixable=fixable,
            needs_confirmation=needs_confirmation,
            existing_apex_mx=existing_apex_mx,
            foreign_mx=foreign_mx,
            foreign_spf_includes=foreign_spf_includes,
            would_delete=would_delete,
            zone_unreadable=zone_unreadable,
            reason=reason,
            warnings=warnings,
            live_mx=live_mx,
            mx_readable=mx_readable,
            mx_ok=mx_ok,
            action_needed=action_needed,
            required_records=required_records,
            dkim_missing=dkim_missing,
            wrong_records=wrong_records,
        )

        mail_deliverability.additional_properties = d
        return mail_deliverability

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
