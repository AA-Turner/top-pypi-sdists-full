from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.mail_routing_catch_all_state import MailRoutingCatchAllState
from ..models.mail_routing_dns_authority import MailRoutingDnsAuthority
from ..models.mail_routing_mechanism import MailRoutingMechanism
from ..models.mail_routing_status import MailRoutingStatus
from ..types import UNSET, Unset

T = TypeVar("T", bound="MailRouting")


@_attrs_define
class MailRouting:
    """How one domain's mail is served. **Derived, never chosen by a customer**: it is a function of the customer's own
    mail connection, the plan's mailbox allowance and the zone's live DNS delegation, all three of which move — so it is
    recomputed on every convergence pass rather than read back.

        Attributes:
            fqdn (str): The domain this routing is for.
            mechanism (MailRoutingMechanism): Which mechanism serves this domain's inbound mail. `zinn_mailbox` stores it;
                `zinn_forward` and `cloudflare_routing` pass it on and store nothing; `external` means the customer's own
                provider; `none` is a deliberate choice, not an absence.
            mechanism_label (str): Why this mechanism was chosen, in a sentence a person can act on.
            forwards (bool): Whether mail is passed on rather than stored.
            stores (bool): Whether this domain has real mailboxes on our relay.
            status (MailRoutingStatus): The last convergence pass's outcome. `held` is distinct from `failed` and means the
                zone could not be read, so nothing was changed — which is correct behaviour, not a fault. `refused` means the
                domain is not ours to change — we hold no zone for it, or its mail already arrives through another provider — so
                nothing was changed on purpose. Only `failed` is a fault.
            dns_authority (MailRoutingDnsAuthority): Whose nameservers the zone was delegated to when last measured.
                `unknown` means the lookup did not answer — never that it is delegated elsewhere.
            catch_all (str): Where mail to any address on this domain is delivered. Empty when no forwarding alias exists —
                a domain with no deliverable destination gets **no** alias rather than one pointing nowhere, because an alias
                that forwards to nothing is a black hole that looks configured.
            catch_all_state (MailRoutingCatchAllState | Unset): Whether that catch-all is actually in force, measured by
                reading it back from the mail server on every convergence pass. `live` is the only working value; `not_live`
                means it was applied and the server does not return it (an operator is alerted); `pending` means not applied
                yet; `vendor` means the DNS provider's own forwarding serves it; `disabled` means it is switched off. Empty when
                there is no catch-all.
            catch_all_checked_at (datetime.datetime | None | Unset): When the catch-all was last read back from the mail
                server.
            last_converged_at (datetime.datetime | None | Unset): When the world last agreed with the intended state.
    """

    fqdn: str
    mechanism: MailRoutingMechanism
    mechanism_label: str
    forwards: bool
    stores: bool
    status: MailRoutingStatus
    dns_authority: MailRoutingDnsAuthority
    catch_all: str
    catch_all_state: MailRoutingCatchAllState | Unset = UNSET
    catch_all_checked_at: datetime.datetime | None | Unset = UNSET
    last_converged_at: datetime.datetime | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        fqdn = self.fqdn

        mechanism = self.mechanism.value

        mechanism_label = self.mechanism_label

        forwards = self.forwards

        stores = self.stores

        status = self.status.value

        dns_authority = self.dns_authority.value

        catch_all = self.catch_all

        catch_all_state: str | Unset = UNSET
        if not isinstance(self.catch_all_state, Unset):
            catch_all_state = self.catch_all_state.value

        catch_all_checked_at: None | str | Unset
        if isinstance(self.catch_all_checked_at, Unset):
            catch_all_checked_at = UNSET
        elif isinstance(self.catch_all_checked_at, datetime.datetime):
            catch_all_checked_at = self.catch_all_checked_at.isoformat()
        else:
            catch_all_checked_at = self.catch_all_checked_at

        last_converged_at: None | str | Unset
        if isinstance(self.last_converged_at, Unset):
            last_converged_at = UNSET
        elif isinstance(self.last_converged_at, datetime.datetime):
            last_converged_at = self.last_converged_at.isoformat()
        else:
            last_converged_at = self.last_converged_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "fqdn": fqdn,
                "mechanism": mechanism,
                "mechanism_label": mechanism_label,
                "forwards": forwards,
                "stores": stores,
                "status": status,
                "dns_authority": dns_authority,
                "catch_all": catch_all,
            }
        )
        if catch_all_state is not UNSET:
            field_dict["catch_all_state"] = catch_all_state
        if catch_all_checked_at is not UNSET:
            field_dict["catch_all_checked_at"] = catch_all_checked_at
        if last_converged_at is not UNSET:
            field_dict["last_converged_at"] = last_converged_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        fqdn = d.pop("fqdn")

        mechanism = MailRoutingMechanism(d.pop("mechanism"))

        mechanism_label = d.pop("mechanism_label")

        forwards = d.pop("forwards")

        stores = d.pop("stores")

        status = MailRoutingStatus(d.pop("status"))

        dns_authority = MailRoutingDnsAuthority(d.pop("dns_authority"))

        catch_all = d.pop("catch_all")

        _catch_all_state = d.pop("catch_all_state", UNSET)
        catch_all_state: MailRoutingCatchAllState | Unset
        if isinstance(_catch_all_state, Unset):
            catch_all_state = UNSET
        else:
            catch_all_state = MailRoutingCatchAllState(_catch_all_state)

        def _parse_catch_all_checked_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                catch_all_checked_at_type_0 = datetime.datetime.fromisoformat(data)

                return catch_all_checked_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        catch_all_checked_at = _parse_catch_all_checked_at(d.pop("catch_all_checked_at", UNSET))

        def _parse_last_converged_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_converged_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_converged_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        last_converged_at = _parse_last_converged_at(d.pop("last_converged_at", UNSET))

        mail_routing = cls(
            fqdn=fqdn,
            mechanism=mechanism,
            mechanism_label=mechanism_label,
            forwards=forwards,
            stores=stores,
            status=status,
            dns_authority=dns_authority,
            catch_all=catch_all,
            catch_all_state=catch_all_state,
            catch_all_checked_at=catch_all_checked_at,
            last_converged_at=last_converged_at,
        )

        mail_routing.additional_properties = d
        return mail_routing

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
