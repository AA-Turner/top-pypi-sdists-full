from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.site_certificate_status_scope import SiteCertificateStatusScope
from ..models.site_certificate_status_source import SiteCertificateStatusSource
from ..models.site_certificate_status_state import SiteCertificateStatusState
from ..types import UNSET, Unset

T = TypeVar("T", bound="SiteCertificateStatus")


@_attrs_define
class SiteCertificateStatus:
    """The TLS certificate serving one site.

    Attributes:
        site_id (UUID):
        state (SiteCertificateStatusState): ⛔ `none` means nothing has been attempted, which is a DIFFERENT fact from
            `failed`. Collapsing them would leave a screen unable to tell a new site from a broken one.
        scope (SiteCertificateStatusScope): `shared` when one platform certificate for a registrable domain we own
            covers this site — the ordinary case for a preview hostname.
        hostnames (list[str]): Read back off the ISSUED artefact, never from what was requested — a CA that trimmed a
            name must not be reported as covering it.
        covered (bool): A certificate authority has signed a certificate for this site.
        serving (bool): ⛔ The box actually presents it. DIFFERENT from `covered`: a certificate that exists in Vault and
            is not installed serves nobody.
        shared_suffix (str | Unset): The registrable domain a shared certificate covers. Empty when `scope` is `site`.
        failure_reason (str | Unset):
        failure_detail (str | Unset):
        not_after (datetime.datetime | None | Unset):
        installed_at (datetime.datetime | None | Unset):
        environment (str | Unset): ⛔ Travels because a `staging` certificate is trusted by NO browser. A screen showing
            one as simply "issued" would report green for a site every visitor sees a warning on.
        source (SiteCertificateStatusSource | Unset): P4-021. Who issued the certificate: `uploaded` is the customer's
            own certificate (`POST .../certificate/upload`), which they renew; they are e-mailed 30, 14 and 7 days before it
            expires, and once it lapses the site falls back to a free certificate we issue. Empty when `state` is `none`.
        publicly_trusted (bool | None | Unset): P4-021. For an `uploaded` certificate: whether its chain verified
            against the public root store browsers use when it was uploaded. `false` (self-signed or a private CA) means
            visitors may see a browser warning unless a proxy in front of the site presents its own certificate. `null` for
            a certificate we issued.
        wildcard_covered (bool | Unset): Whether subdomains are covered. A wildcard needs DNS-01, which needs a TXT
            record in the zone, so a domain whose DNS we do not manage cannot have one.
        hsts_enabled (bool | Unset): The site's "Always use HTTPS" switch (HSTS, P4-018). When on, the site sends
            `Strict-Transport-Security` with the policy below (by default `max-age=86400`: one day, no `includeSubDomains`,
            no `preload`), and only while its own certificate is in date. On by default for sites created from 2026-11-28;
            sites that existed before keep it off until changed. P6e-014: a CDN in front of the site that writes its own
            header (Cloudflare, on a zone the site owns) sends the same policy; on a zone other names share, the site's own
            header passes through the CDN unchanged.
        hsts_max_age (int | Unset): The `max-age` the header sends, in seconds (one of `hsts_max_age_choices`).
        hsts_include_subdomains (bool | Unset): Whether the header carries `includeSubDomains` (every name under the
            site).
        hsts_preload (bool | Unset): Whether the header carries `preload`. ⚠️ Off by default: a preloaded name is hard-
            coded into browsers and takes months to remove. Needs `includeSubDomains` and a `max-age` of at least a year.
        hsts_max_age_choices (list[int] | Unset): The `max-age` values a customer may choose, in seconds, shortest
            first.
    """

    site_id: UUID
    state: SiteCertificateStatusState
    scope: SiteCertificateStatusScope
    hostnames: list[str]
    covered: bool
    serving: bool
    shared_suffix: str | Unset = UNSET
    failure_reason: str | Unset = UNSET
    failure_detail: str | Unset = UNSET
    not_after: datetime.datetime | None | Unset = UNSET
    installed_at: datetime.datetime | None | Unset = UNSET
    environment: str | Unset = UNSET
    source: SiteCertificateStatusSource | Unset = UNSET
    publicly_trusted: bool | None | Unset = UNSET
    wildcard_covered: bool | Unset = UNSET
    hsts_enabled: bool | Unset = UNSET
    hsts_max_age: int | Unset = UNSET
    hsts_include_subdomains: bool | Unset = UNSET
    hsts_preload: bool | Unset = UNSET
    hsts_max_age_choices: list[int] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        site_id = str(self.site_id)

        state = self.state.value

        scope = self.scope.value

        hostnames = self.hostnames

        covered = self.covered

        serving = self.serving

        shared_suffix = self.shared_suffix

        failure_reason = self.failure_reason

        failure_detail = self.failure_detail

        not_after: None | str | Unset
        if isinstance(self.not_after, Unset):
            not_after = UNSET
        elif isinstance(self.not_after, datetime.datetime):
            not_after = self.not_after.isoformat()
        else:
            not_after = self.not_after

        installed_at: None | str | Unset
        if isinstance(self.installed_at, Unset):
            installed_at = UNSET
        elif isinstance(self.installed_at, datetime.datetime):
            installed_at = self.installed_at.isoformat()
        else:
            installed_at = self.installed_at

        environment = self.environment

        source: str | Unset = UNSET
        if not isinstance(self.source, Unset):
            source = self.source.value

        publicly_trusted: bool | None | Unset
        if isinstance(self.publicly_trusted, Unset):
            publicly_trusted = UNSET
        else:
            publicly_trusted = self.publicly_trusted

        wildcard_covered = self.wildcard_covered

        hsts_enabled = self.hsts_enabled

        hsts_max_age = self.hsts_max_age

        hsts_include_subdomains = self.hsts_include_subdomains

        hsts_preload = self.hsts_preload

        hsts_max_age_choices: list[int] | Unset = UNSET
        if not isinstance(self.hsts_max_age_choices, Unset):
            hsts_max_age_choices = self.hsts_max_age_choices

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "site_id": site_id,
                "state": state,
                "scope": scope,
                "hostnames": hostnames,
                "covered": covered,
                "serving": serving,
            }
        )
        if shared_suffix is not UNSET:
            field_dict["shared_suffix"] = shared_suffix
        if failure_reason is not UNSET:
            field_dict["failure_reason"] = failure_reason
        if failure_detail is not UNSET:
            field_dict["failure_detail"] = failure_detail
        if not_after is not UNSET:
            field_dict["not_after"] = not_after
        if installed_at is not UNSET:
            field_dict["installed_at"] = installed_at
        if environment is not UNSET:
            field_dict["environment"] = environment
        if source is not UNSET:
            field_dict["source"] = source
        if publicly_trusted is not UNSET:
            field_dict["publicly_trusted"] = publicly_trusted
        if wildcard_covered is not UNSET:
            field_dict["wildcard_covered"] = wildcard_covered
        if hsts_enabled is not UNSET:
            field_dict["hsts_enabled"] = hsts_enabled
        if hsts_max_age is not UNSET:
            field_dict["hsts_max_age"] = hsts_max_age
        if hsts_include_subdomains is not UNSET:
            field_dict["hsts_include_subdomains"] = hsts_include_subdomains
        if hsts_preload is not UNSET:
            field_dict["hsts_preload"] = hsts_preload
        if hsts_max_age_choices is not UNSET:
            field_dict["hsts_max_age_choices"] = hsts_max_age_choices

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        site_id = UUID(d.pop("site_id"))

        state = SiteCertificateStatusState(d.pop("state"))

        scope = SiteCertificateStatusScope(d.pop("scope"))

        hostnames = cast(list[str], d.pop("hostnames"))

        covered = d.pop("covered")

        serving = d.pop("serving")

        shared_suffix = d.pop("shared_suffix", UNSET)

        failure_reason = d.pop("failure_reason", UNSET)

        failure_detail = d.pop("failure_detail", UNSET)

        def _parse_not_after(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                not_after_type_0 = datetime.datetime.fromisoformat(data)

                return not_after_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        not_after = _parse_not_after(d.pop("not_after", UNSET))

        def _parse_installed_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                installed_at_type_0 = datetime.datetime.fromisoformat(data)

                return installed_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        installed_at = _parse_installed_at(d.pop("installed_at", UNSET))

        environment = d.pop("environment", UNSET)

        _source = d.pop("source", UNSET)
        source: SiteCertificateStatusSource | Unset
        if isinstance(_source, Unset):
            source = UNSET
        else:
            source = SiteCertificateStatusSource(_source)

        def _parse_publicly_trusted(data: object) -> bool | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(bool | None | Unset, data)

        publicly_trusted = _parse_publicly_trusted(d.pop("publicly_trusted", UNSET))

        wildcard_covered = d.pop("wildcard_covered", UNSET)

        hsts_enabled = d.pop("hsts_enabled", UNSET)

        hsts_max_age = d.pop("hsts_max_age", UNSET)

        hsts_include_subdomains = d.pop("hsts_include_subdomains", UNSET)

        hsts_preload = d.pop("hsts_preload", UNSET)

        hsts_max_age_choices = cast(list[int], d.pop("hsts_max_age_choices", UNSET))

        site_certificate_status = cls(
            site_id=site_id,
            state=state,
            scope=scope,
            hostnames=hostnames,
            covered=covered,
            serving=serving,
            shared_suffix=shared_suffix,
            failure_reason=failure_reason,
            failure_detail=failure_detail,
            not_after=not_after,
            installed_at=installed_at,
            environment=environment,
            source=source,
            publicly_trusted=publicly_trusted,
            wildcard_covered=wildcard_covered,
            hsts_enabled=hsts_enabled,
            hsts_max_age=hsts_max_age,
            hsts_include_subdomains=hsts_include_subdomains,
            hsts_preload=hsts_preload,
            hsts_max_age_choices=hsts_max_age_choices,
        )

        site_certificate_status.additional_properties = d
        return site_certificate_status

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
