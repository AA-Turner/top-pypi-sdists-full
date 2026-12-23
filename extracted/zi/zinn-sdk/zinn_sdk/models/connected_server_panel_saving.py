from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define

T = TypeVar("T", bound="ConnectedServerPanelSaving")


@_attrs_define
class ConnectedServerPanelSaving:
    """ "save at least" offer. Money is integer minor units in `currency`. `saving_minor` = other panel licence + billed
    Watch fee - our panel price. `source_url` and `read_on` name where and when the licence price was read.

        Attributes:
            panel (str):
            tier (str):
            accounts (int | None):
            currency (str):
            licence_minor (int):
            watch_minor (int):
            our_panel_minor (int):
            saving_minor (int):
            source_url (str):
            read_on (datetime.date):
    """

    panel: str
    tier: str
    accounts: int | None
    currency: str
    licence_minor: int
    watch_minor: int
    our_panel_minor: int
    saving_minor: int
    source_url: str
    read_on: datetime.date

    def to_dict(self) -> dict[str, Any]:
        panel = self.panel

        tier = self.tier

        accounts: int | None
        accounts = self.accounts

        currency = self.currency

        licence_minor = self.licence_minor

        watch_minor = self.watch_minor

        our_panel_minor = self.our_panel_minor

        saving_minor = self.saving_minor

        source_url = self.source_url

        read_on = self.read_on.isoformat()

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "panel": panel,
                "tier": tier,
                "accounts": accounts,
                "currency": currency,
                "licence_minor": licence_minor,
                "watch_minor": watch_minor,
                "our_panel_minor": our_panel_minor,
                "saving_minor": saving_minor,
                "source_url": source_url,
                "read_on": read_on,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        panel = d.pop("panel")

        tier = d.pop("tier")

        def _parse_accounts(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        accounts = _parse_accounts(d.pop("accounts"))

        currency = d.pop("currency")

        licence_minor = d.pop("licence_minor")

        watch_minor = d.pop("watch_minor")

        our_panel_minor = d.pop("our_panel_minor")

        saving_minor = d.pop("saving_minor")

        source_url = d.pop("source_url")

        read_on = datetime.date.fromisoformat(d.pop("read_on"))

        connected_server_panel_saving = cls(
            panel=panel,
            tier=tier,
            accounts=accounts,
            currency=currency,
            licence_minor=licence_minor,
            watch_minor=watch_minor,
            our_panel_minor=our_panel_minor,
            saving_minor=saving_minor,
            source_url=source_url,
            read_on=read_on,
        )

        return connected_server_panel_saving
