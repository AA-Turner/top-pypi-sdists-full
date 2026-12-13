from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define

T = TypeVar("T", bound="CdnSettingsCarryPlan")


@_attrs_define
class CdnSettingsCarryPlan:
    """P6e-033. A CDN move's settings plan, from each network's settable zone settings. Keys only (the client names each in
    its language): a zone setting (`cache_level`, `always_online`, `brotli`, `ssl_mode`, `http3`, …), `country_rule`
    (the country lock at the edge; where the new network cannot filter by country, the site's server keeps enforcing
    it), and rule sets no move copies yet (`firewall_rules`, `rate_limit_rules`, `page_rules`).

        Attributes:
            from_vendor (str):
            to_vendor (str):
            moves (list[str]):
            cannot_move (list[str]):
    """

    from_vendor: str
    to_vendor: str
    moves: list[str]
    cannot_move: list[str]

    def to_dict(self) -> dict[str, Any]:
        from_vendor = self.from_vendor

        to_vendor = self.to_vendor

        moves = self.moves

        cannot_move = self.cannot_move

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "from_vendor": from_vendor,
                "to_vendor": to_vendor,
                "moves": moves,
                "cannot_move": cannot_move,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        from_vendor = d.pop("from_vendor")

        to_vendor = d.pop("to_vendor")

        moves = cast(list[str], d.pop("moves"))

        cannot_move = cast(list[str], d.pop("cannot_move"))

        cdn_settings_carry_plan = cls(
            from_vendor=from_vendor,
            to_vendor=to_vendor,
            moves=moves,
            cannot_move=cannot_move,
        )

        return cdn_settings_carry_plan
