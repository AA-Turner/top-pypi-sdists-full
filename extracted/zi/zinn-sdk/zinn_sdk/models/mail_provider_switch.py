from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define

from ..models.mail_provider import MailProvider
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.mail_provider_config import MailProviderConfig


T = TypeVar("T", bound="MailProviderSwitch")


@_attrs_define
class MailProviderSwitch:
    """
    Attributes:
        provider (MailProvider): Which provider serves a domain's mail. `custom` is **the reseller's own provider**
            (W40-MAIL, owner ruling 2026-09-06): a white-label reseller sells mail they buy elsewhere, declares its MX / SPF
            / DKIM / autodiscover / client hostnames in `MailProviderConfig`, and we publish exactly that. Nothing is
            defaulted for it.
        provider_config (MailProviderConfig | None | Unset): Required in effect when `provider` is `custom` (an empty MX
            list is refused); ignored otherwise. A `custom` → `custom` call with **different** values is a re-declaration —
            the corrected records are published — rather than the no-op.
        confirm_fqdn (str | Unset): The domain, typed back by the customer. **Required when the switch destroys
            mailboxes we host** — i.e. when moving away from `zinn` on a domain that has any — and ignored otherwise.

            ⛔ Deliberately not a boolean "I am sure": a checkbox is answered by muscle memory, and this is the one
            irreversible action on the mail surface. Equally deliberately **not** demanded when nothing of ours is
            destroyed, because friction that protects nothing is friction people learn to type through.
    """

    provider: MailProvider
    provider_config: MailProviderConfig | None | Unset = UNSET
    confirm_fqdn: str | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        from ..models.mail_provider_config import MailProviderConfig  # noqa: PLC0415

        provider = self.provider.value

        provider_config: dict[str, Any] | None | Unset
        if isinstance(self.provider_config, Unset):
            provider_config = UNSET
        elif isinstance(self.provider_config, MailProviderConfig):
            provider_config = self.provider_config.to_dict()
        else:
            provider_config = self.provider_config

        confirm_fqdn = self.confirm_fqdn

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "provider": provider,
            }
        )
        if provider_config is not UNSET:
            field_dict["provider_config"] = provider_config
        if confirm_fqdn is not UNSET:
            field_dict["confirm_fqdn"] = confirm_fqdn

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.mail_provider_config import MailProviderConfig  # noqa: PLC0415

        d = dict(src_dict)
        provider = MailProvider(d.pop("provider"))

        def _parse_provider_config(data: object) -> MailProviderConfig | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                provider_config_type_0 = MailProviderConfig.from_dict(data)

                return provider_config_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(MailProviderConfig | None | Unset, data)

        provider_config = _parse_provider_config(d.pop("provider_config", UNSET))

        confirm_fqdn = d.pop("confirm_fqdn", UNSET)

        mail_provider_switch = cls(
            provider=provider,
            provider_config=provider_config,
            confirm_fqdn=confirm_fqdn,
        )

        return mail_provider_switch
