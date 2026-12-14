from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.site_domain_pointing_next_action import SiteDomainPointingNextAction
from ..models.site_domain_pointing_site_state_type_1 import SiteDomainPointingSiteStateType1
from ..models.site_domain_pointing_site_state_type_2_type_1 import SiteDomainPointingSiteStateType2Type1
from ..models.site_domain_pointing_site_state_type_3_type_1 import SiteDomainPointingSiteStateType3Type1
from ..models.site_domain_pointing_state import SiteDomainPointingState
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.site_domain_pointing_holder_mix_type_0 import SiteDomainPointingHolderMixType0
    from ..models.site_domain_pointing_move import SiteDomainPointingMove
    from ..models.site_domain_pointing_observed_type_0 import SiteDomainPointingObservedType0
    from ..models.site_domain_pointing_set import SiteDomainPointingSet
    from ..models.site_domain_pointing_www_type_0 import SiteDomainPointingWwwType0
    from ..models.site_own_domain_diagnosis import SiteOwnDomainDiagnosis
    from ..models.site_own_domain_progress import SiteOwnDomainProgress


T = TypeVar("T", bound="SiteDomainPointing")


@_attrs_define
class SiteDomainPointing:
    """Where a site's domain actually sends traffic, as measured.

    Attributes:
        hostname (str):  Example: example.com.
        state (SiteDomainPointingState): `serving` reaches us on our nameservers. `serving_via_other_dns` is PROVEN to
            reach us through DNS the customer runs — never show it a nameserver instruction, that would take a live site
            down. `propagating` points at us and is not answering yet. `awaiting_record` has working nameservers and
            publishes nothing at the apex — the remedy is a record, not a nameserver change. `awaiting_pointing` does not
            reach us and we host a site for it. `pointed_elsewhere` answers elsewhere and we host no site there, so it is
            informational only. `zone_expired` means the zone we assigned was deleted and the old nameservers are dead.
            `not_registered` means the parent zone answers NXDOMAIN: the name is registered nowhere (or lapsed or on hold),
            so no record or nameserver can fix it (P4-013). `unknown` means we could not measure — never green, never an
            accusation. `moving_in` means a partner is moving the site in: the zone stays where it is and `move` says who
            switches it.
        reason (str): A stable machine code for the leg that decided the state. Example:
            answers_elsewhere_site_unreachable.
        next_action (SiteDomainPointingNextAction): The step the customer takes, or empty when there is none. A stable
            code, never a sentence — the words are localized on the surface. Q464: `set_nameservers_at_registrar` is sent
            only when our copy of the zone can take the domain over (a record that serves it, and the same mail it publishes
            today) and no partner site move holds it; otherwise an `awaiting_pointing` site gets an empty `next_action`, no
            `set.nameservers`, and the own-DNS option (`set.own_dns`) is the way to go live.
        measured_at (datetime.datetime | None): When the VERDICT was reached. Null means never measured. Deliberately
            not the delegation row's `checked_at`, which moves on every reading including one that established nothing.
        observed (None | SiteDomainPointingObservedType0): Null means no DNS reading is taken for this name (a name we
            hold no zone for, judged by visiting the site); clients show no observed block.
        set_ (SiteDomainPointingSet): What the customer must set. Empty lists mean "not applicable".
        move (SiteDomainPointingMove | Unset): Present when a partner moved (or is moving) the site in: who holds the
            zone, the records pointing at us, proxied or not, the SSL mode and the certificate state.
        progress (SiteOwnDomainProgress | Unset): Where the site is on the "Attach your own domain" ladder (SITEDOMAIN
            1108#21): `waiting` (DNS does not reach us yet) -> `found` (it does; confirming) -> `ssl` (reached; certificate
            being issued) -> `live`. `no_domain` = the site is on its free preview address only. `checked_at` is the last
            DNS reading, `next_check_at` when the fast ladder looks next (every 30 s for 10 min, every 2 min to an hour,
            then backing off; null when it is not watching).
        diagnosis (SiteOwnDomainDiagnosis | Unset): What is set, what is expected, what is wrong and the exact fix, for
            a person or an AI. `fix` is plain English for the assistant and the support-ticket AI to relay; screens render
            `problem` through their own catalogue. `registrar` and the registry nameservers are filled only by the live
            check (POST .../check).
        site_state (None | SiteDomainPointingSiteStateType1 | SiteDomainPointingSiteStateType2Type1 |
            SiteDomainPointingSiteStateType3Type1 | Unset): The customer's OWN state that keeps visitors out, measured by
            the serving sweep (s1014 DNSSTATE): `maintenance_mode` (a maintenance page the site itself serves) or
            `access_rule_denies` (a 403 the worker proved is the site's own `.htaccess` rule, for example `Deny from all`
            with one allowed address — the server log names the refusal AND the rule is in the file). Null when there is
            none. It is never our outage and never "propagating"; the remedy is the customer's, on their site.
        holder_mix (None | SiteDomainPointingHolderMixType0 | Unset): Hostnames that publish the parking holder's
            addresses AND the site's own target, so some visitors get the holder page (s1014 DNSSTATE). Null when none.
            `POST /v1/domains/{domainId}/dns/holder-rows/remove` deletes the holder rows.
        domain_id (None | Unset | UUID): The domain row behind this hostname (P4-033), so the screen can offer the one-
            click nameserver update (`GET|POST /v1/domains/{domainId}/nameservers/resync`) when we, or a registrar the
            customer connected, can move the delegation. Null when the hostname has no domain row.
        www (None | SiteDomainPointingWwwType0 | Unset): Whether `www.<apex>` answers (P4-030 www hint). The apex alone
            decides "live"; this is the hint beside it. `ok` resolves; `missing` resolves nowhere and the customer adds
            `record` at their DNS provider; `adding` resolves nowhere and the zone is delegated to us, so the serving sweep
            publishes `record` itself; `unknown` has no reading yet; `elsewhere` resolves, but not where the apex does
            (straight at a box past the CDN the apex uses, or off the box the apex is on), so the customer replaces it with
            `record` (a CNAME to the apex, never a box address); `correcting` is `elsewhere` in a zone delegated to us where
            `www` answers only our own origin box, so the serving sweep replaces it with `record` itself (RECOVER r36).
            `dns_at_zinn` says whether that change is made in our DNS editor (the zone is delegated to us) or at the
            customer's DNS provider. Null when the name has no `www.` partner (a subdomain, or a `www.` primary).
    """

    hostname: str
    state: SiteDomainPointingState
    reason: str
    next_action: SiteDomainPointingNextAction
    measured_at: datetime.datetime | None
    observed: None | SiteDomainPointingObservedType0
    set_: SiteDomainPointingSet
    move: SiteDomainPointingMove | Unset = UNSET
    progress: SiteOwnDomainProgress | Unset = UNSET
    diagnosis: SiteOwnDomainDiagnosis | Unset = UNSET
    site_state: (
        None
        | SiteDomainPointingSiteStateType1
        | SiteDomainPointingSiteStateType2Type1
        | SiteDomainPointingSiteStateType3Type1
        | Unset
    ) = UNSET
    holder_mix: None | SiteDomainPointingHolderMixType0 | Unset = UNSET
    domain_id: None | Unset | UUID = UNSET
    www: None | SiteDomainPointingWwwType0 | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.site_domain_pointing_holder_mix_type_0 import SiteDomainPointingHolderMixType0  # noqa: PLC0415
        from ..models.site_domain_pointing_observed_type_0 import SiteDomainPointingObservedType0  # noqa: PLC0415
        from ..models.site_domain_pointing_www_type_0 import SiteDomainPointingWwwType0  # noqa: PLC0415

        hostname = self.hostname

        state = self.state.value

        reason = self.reason

        next_action = self.next_action.value

        measured_at: None | str
        if isinstance(self.measured_at, datetime.datetime):
            measured_at = self.measured_at.isoformat()
        else:
            measured_at = self.measured_at

        observed: dict[str, Any] | None
        if isinstance(self.observed, SiteDomainPointingObservedType0):
            observed = self.observed.to_dict()
        else:
            observed = self.observed

        set_ = self.set_.to_dict()

        move: dict[str, Any] | Unset = UNSET
        if not isinstance(self.move, Unset):
            move = self.move.to_dict()

        progress: dict[str, Any] | Unset = UNSET
        if not isinstance(self.progress, Unset):
            progress = self.progress.to_dict()

        diagnosis: dict[str, Any] | Unset = UNSET
        if not isinstance(self.diagnosis, Unset):
            diagnosis = self.diagnosis.to_dict()

        site_state: None | str | Unset
        if isinstance(self.site_state, Unset):
            site_state = UNSET
        elif isinstance(self.site_state, SiteDomainPointingSiteStateType1):
            site_state = self.site_state.value
        elif isinstance(self.site_state, SiteDomainPointingSiteStateType2Type1):
            site_state = self.site_state.value
        elif isinstance(self.site_state, SiteDomainPointingSiteStateType3Type1):
            site_state = self.site_state.value
        else:
            site_state = self.site_state

        holder_mix: dict[str, Any] | None | Unset
        if isinstance(self.holder_mix, Unset):
            holder_mix = UNSET
        elif isinstance(self.holder_mix, SiteDomainPointingHolderMixType0):
            holder_mix = self.holder_mix.to_dict()
        else:
            holder_mix = self.holder_mix

        domain_id: None | str | Unset
        if isinstance(self.domain_id, Unset):
            domain_id = UNSET
        elif isinstance(self.domain_id, UUID):
            domain_id = str(self.domain_id)
        else:
            domain_id = self.domain_id

        www: dict[str, Any] | None | Unset
        if isinstance(self.www, Unset):
            www = UNSET
        elif isinstance(self.www, SiteDomainPointingWwwType0):
            www = self.www.to_dict()
        else:
            www = self.www

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "hostname": hostname,
                "state": state,
                "reason": reason,
                "next_action": next_action,
                "measured_at": measured_at,
                "observed": observed,
                "set": set_,
            }
        )
        if move is not UNSET:
            field_dict["move"] = move
        if progress is not UNSET:
            field_dict["progress"] = progress
        if diagnosis is not UNSET:
            field_dict["diagnosis"] = diagnosis
        if site_state is not UNSET:
            field_dict["site_state"] = site_state
        if holder_mix is not UNSET:
            field_dict["holder_mix"] = holder_mix
        if domain_id is not UNSET:
            field_dict["domain_id"] = domain_id
        if www is not UNSET:
            field_dict["www"] = www

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.site_domain_pointing_holder_mix_type_0 import SiteDomainPointingHolderMixType0  # noqa: PLC0415
        from ..models.site_domain_pointing_move import SiteDomainPointingMove  # noqa: PLC0415
        from ..models.site_domain_pointing_observed_type_0 import SiteDomainPointingObservedType0  # noqa: PLC0415
        from ..models.site_domain_pointing_set import SiteDomainPointingSet  # noqa: PLC0415
        from ..models.site_domain_pointing_www_type_0 import SiteDomainPointingWwwType0  # noqa: PLC0415
        from ..models.site_own_domain_diagnosis import SiteOwnDomainDiagnosis  # noqa: PLC0415
        from ..models.site_own_domain_progress import SiteOwnDomainProgress  # noqa: PLC0415

        d = dict(src_dict)
        hostname = d.pop("hostname")

        state = SiteDomainPointingState(d.pop("state"))

        reason = d.pop("reason")

        next_action = SiteDomainPointingNextAction(d.pop("next_action"))

        def _parse_measured_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                measured_at_type_0 = datetime.datetime.fromisoformat(data)

                return measured_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        measured_at = _parse_measured_at(d.pop("measured_at"))

        def _parse_observed(data: object) -> None | SiteDomainPointingObservedType0:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                observed_type_0 = SiteDomainPointingObservedType0.from_dict(data)

                return observed_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | SiteDomainPointingObservedType0, data)

        observed = _parse_observed(d.pop("observed"))

        set_ = SiteDomainPointingSet.from_dict(d.pop("set"))

        _move = d.pop("move", UNSET)
        move: SiteDomainPointingMove | Unset
        if isinstance(_move, Unset):
            move = UNSET
        else:
            move = SiteDomainPointingMove.from_dict(_move)

        _progress = d.pop("progress", UNSET)
        progress: SiteOwnDomainProgress | Unset
        if isinstance(_progress, Unset):
            progress = UNSET
        else:
            progress = SiteOwnDomainProgress.from_dict(_progress)

        _diagnosis = d.pop("diagnosis", UNSET)
        diagnosis: SiteOwnDomainDiagnosis | Unset
        if isinstance(_diagnosis, Unset):
            diagnosis = UNSET
        else:
            diagnosis = SiteOwnDomainDiagnosis.from_dict(_diagnosis)

        def _parse_site_state(
            data: object,
        ) -> (
            None
            | SiteDomainPointingSiteStateType1
            | SiteDomainPointingSiteStateType2Type1
            | SiteDomainPointingSiteStateType3Type1
            | Unset
        ):
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                site_state_type_1 = SiteDomainPointingSiteStateType1(data)

                return site_state_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                site_state_type_2_type_1 = SiteDomainPointingSiteStateType2Type1(data)

                return site_state_type_2_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                site_state_type_3_type_1 = SiteDomainPointingSiteStateType3Type1(data)

                return site_state_type_3_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(
                None
                | SiteDomainPointingSiteStateType1
                | SiteDomainPointingSiteStateType2Type1
                | SiteDomainPointingSiteStateType3Type1
                | Unset,
                data,
            )

        site_state = _parse_site_state(d.pop("site_state", UNSET))

        def _parse_holder_mix(data: object) -> None | SiteDomainPointingHolderMixType0 | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                holder_mix_type_0 = SiteDomainPointingHolderMixType0.from_dict(data)

                return holder_mix_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | SiteDomainPointingHolderMixType0 | Unset, data)

        holder_mix = _parse_holder_mix(d.pop("holder_mix", UNSET))

        def _parse_domain_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                domain_id_type_0 = UUID(data)

                return domain_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        domain_id = _parse_domain_id(d.pop("domain_id", UNSET))

        def _parse_www(data: object) -> None | SiteDomainPointingWwwType0 | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                www_type_0 = SiteDomainPointingWwwType0.from_dict(data)

                return www_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | SiteDomainPointingWwwType0 | Unset, data)

        www = _parse_www(d.pop("www", UNSET))

        site_domain_pointing = cls(
            hostname=hostname,
            state=state,
            reason=reason,
            next_action=next_action,
            measured_at=measured_at,
            observed=observed,
            set_=set_,
            move=move,
            progress=progress,
            diagnosis=diagnosis,
            site_state=site_state,
            holder_mix=holder_mix,
            domain_id=domain_id,
            www=www,
        )

        site_domain_pointing.additional_properties = d
        return site_domain_pointing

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
