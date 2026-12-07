from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define

from ..models.site_app_auto_update_app_key_type_1 import SiteAppAutoUpdateAppKeyType1
from ..models.site_app_auto_update_app_key_type_2_type_1 import SiteAppAutoUpdateAppKeyType2Type1
from ..models.site_app_auto_update_app_key_type_3_type_1 import SiteAppAutoUpdateAppKeyType3Type1
from ..models.site_app_auto_update_last_outcome_type_1 import SiteAppAutoUpdateLastOutcomeType1
from ..models.site_app_auto_update_last_outcome_type_2_type_1 import SiteAppAutoUpdateLastOutcomeType2Type1
from ..models.site_app_auto_update_last_outcome_type_3_type_1 import SiteAppAutoUpdateLastOutcomeType3Type1
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.money_amount import MoneyAmount
    from ..models.site_app_auto_update_update_now import SiteAppAutoUpdateUpdateNow
    from ..models.site_app_auto_update_version import SiteAppAutoUpdateVersion


T = TypeVar("T", bound="SiteAppAutoUpdate")


@_attrs_define
class SiteAppAutoUpdate:
    """The paid automatic app updates add-on for one site (s1014 row 41): the code that applies (`wordpress_auto_updates`,
    `woocommerce_auto_updates`, `joomla_auto_updates`, `nextcloud_auto_updates`, `drupal_auto_updates`,
    `mediawiki_auto_updates`, `phpbb_auto_updates`, `owncloud_auto_updates`, `matomo_auto_updates`,
    `typo3_auto_updates`, `concretecms_auto_updates`, `prestashop_auto_updates`, `magento_auto_updates`,
    `strapi_auto_updates`, `payload_auto_updates`, `oscommerce_auto_updates`, `dolibarr_auto_updates`,
    `silverstripe_auto_updates`, `craft_auto_updates`, `osticket_auto_updates`, `piwigo_auto_updates`,
    `modx_auto_updates`, `suitecrm_auto_updates`, `zenphoto_auto_updates`, `opencart_auto_updates`,
    `abantecart_auto_updates` or `mautic_auto_updates`), the window and the last run's outcome.

        Attributes:
            site_id (UUID):
            app_key (None | SiteAppAutoUpdateAppKeyType1 | SiteAppAutoUpdateAppKeyType2Type1 |
                SiteAppAutoUpdateAppKeyType3Type1): The app the add-on serves on this site, or null when none is sold for it.
            code (None | str): The catalogue code to buy (`<app_key>_auto_updates`).
            offered (bool): Whether the add-on is on sale to this organisation.
            active (bool): Whether the add-on is on and in good standing now.
            can_buy (bool):
            refusal (None | str): Why it cannot be bought right now, or null.
            price (MoneyAmount | None): The yearly price in the caller's currency, or null when not on sale.
            purchase_id (None | UUID):
            renews_on (datetime.date | None):
            ends_on (datetime.date | None):
            enabled (bool):
            window_weekday (int | None): 0 = Monday to 6 = Sunday; null = every day.
            window_hour (int):
            timezone (str):
            next_window_at (datetime.datetime | None):
            last_run_at (datetime.datetime | None):
            last_outcome (None | SiteAppAutoUpdateLastOutcomeType1 | SiteAppAutoUpdateLastOutcomeType2Type1 |
                SiteAppAutoUpdateLastOutcomeType3Type1):
            last_detail (None | str): What the last run changed, or why it was rolled back.
            update_now (SiteAppAutoUpdateUpdateNow): The FREE manual update (`runSiteAppUpdateNow`), offered whether or not
                the paid add-on is bought. Not offered for WordPress or WooCommerce.
            version (SiteAppAutoUpdateVersion | Unset): P3-111: the app's installed release and whether a newer one is out,
                from the last `checkSiteAppVersion` run on the site's own server.
    """

    site_id: UUID
    app_key: None | SiteAppAutoUpdateAppKeyType1 | SiteAppAutoUpdateAppKeyType2Type1 | SiteAppAutoUpdateAppKeyType3Type1
    code: None | str
    offered: bool
    active: bool
    can_buy: bool
    refusal: None | str
    price: MoneyAmount | None
    purchase_id: None | UUID
    renews_on: datetime.date | None
    ends_on: datetime.date | None
    enabled: bool
    window_weekday: int | None
    window_hour: int
    timezone: str
    next_window_at: datetime.datetime | None
    last_run_at: datetime.datetime | None
    last_outcome: (
        None
        | SiteAppAutoUpdateLastOutcomeType1
        | SiteAppAutoUpdateLastOutcomeType2Type1
        | SiteAppAutoUpdateLastOutcomeType3Type1
    )
    last_detail: None | str
    update_now: SiteAppAutoUpdateUpdateNow
    version: SiteAppAutoUpdateVersion | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        from ..models.money_amount import MoneyAmount  # noqa: PLC0415

        site_id = str(self.site_id)

        app_key: None | str
        if isinstance(self.app_key, SiteAppAutoUpdateAppKeyType1):
            app_key = self.app_key.value
        elif isinstance(self.app_key, SiteAppAutoUpdateAppKeyType2Type1):
            app_key = self.app_key.value
        elif isinstance(self.app_key, SiteAppAutoUpdateAppKeyType3Type1):
            app_key = self.app_key.value
        else:
            app_key = self.app_key

        code: None | str
        code = self.code

        offered = self.offered

        active = self.active

        can_buy = self.can_buy

        refusal: None | str
        refusal = self.refusal

        price: dict[str, Any] | None
        if isinstance(self.price, MoneyAmount):
            price = self.price.to_dict()
        else:
            price = self.price

        purchase_id: None | str
        if isinstance(self.purchase_id, UUID):
            purchase_id = str(self.purchase_id)
        else:
            purchase_id = self.purchase_id

        renews_on: None | str
        if isinstance(self.renews_on, datetime.date):
            renews_on = self.renews_on.isoformat()
        else:
            renews_on = self.renews_on

        ends_on: None | str
        if isinstance(self.ends_on, datetime.date):
            ends_on = self.ends_on.isoformat()
        else:
            ends_on = self.ends_on

        enabled = self.enabled

        window_weekday: int | None
        window_weekday = self.window_weekday

        window_hour = self.window_hour

        timezone = self.timezone

        next_window_at: None | str
        if isinstance(self.next_window_at, datetime.datetime):
            next_window_at = self.next_window_at.isoformat()
        else:
            next_window_at = self.next_window_at

        last_run_at: None | str
        if isinstance(self.last_run_at, datetime.datetime):
            last_run_at = self.last_run_at.isoformat()
        else:
            last_run_at = self.last_run_at

        last_outcome: None | str
        if isinstance(self.last_outcome, SiteAppAutoUpdateLastOutcomeType1):
            last_outcome = self.last_outcome.value
        elif isinstance(self.last_outcome, SiteAppAutoUpdateLastOutcomeType2Type1):
            last_outcome = self.last_outcome.value
        elif isinstance(self.last_outcome, SiteAppAutoUpdateLastOutcomeType3Type1):
            last_outcome = self.last_outcome.value
        else:
            last_outcome = self.last_outcome

        last_detail: None | str
        last_detail = self.last_detail

        update_now = self.update_now.to_dict()

        version: dict[str, Any] | Unset = UNSET
        if not isinstance(self.version, Unset):
            version = self.version.to_dict()

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "site_id": site_id,
                "app_key": app_key,
                "code": code,
                "offered": offered,
                "active": active,
                "can_buy": can_buy,
                "refusal": refusal,
                "price": price,
                "purchase_id": purchase_id,
                "renews_on": renews_on,
                "ends_on": ends_on,
                "enabled": enabled,
                "window_weekday": window_weekday,
                "window_hour": window_hour,
                "timezone": timezone,
                "next_window_at": next_window_at,
                "last_run_at": last_run_at,
                "last_outcome": last_outcome,
                "last_detail": last_detail,
                "update_now": update_now,
            }
        )
        if version is not UNSET:
            field_dict["version"] = version

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.money_amount import MoneyAmount  # noqa: PLC0415
        from ..models.site_app_auto_update_update_now import SiteAppAutoUpdateUpdateNow  # noqa: PLC0415
        from ..models.site_app_auto_update_version import SiteAppAutoUpdateVersion  # noqa: PLC0415

        d = dict(src_dict)
        site_id = UUID(d.pop("site_id"))

        def _parse_app_key(
            data: object,
        ) -> (
            None | SiteAppAutoUpdateAppKeyType1 | SiteAppAutoUpdateAppKeyType2Type1 | SiteAppAutoUpdateAppKeyType3Type1
        ):
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                app_key_type_1 = SiteAppAutoUpdateAppKeyType1(data)

                return app_key_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                app_key_type_2_type_1 = SiteAppAutoUpdateAppKeyType2Type1(data)

                return app_key_type_2_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                app_key_type_3_type_1 = SiteAppAutoUpdateAppKeyType3Type1(data)

                return app_key_type_3_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(
                None
                | SiteAppAutoUpdateAppKeyType1
                | SiteAppAutoUpdateAppKeyType2Type1
                | SiteAppAutoUpdateAppKeyType3Type1,
                data,
            )

        app_key = _parse_app_key(d.pop("app_key"))

        def _parse_code(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        code = _parse_code(d.pop("code"))

        offered = d.pop("offered")

        active = d.pop("active")

        can_buy = d.pop("can_buy")

        def _parse_refusal(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        refusal = _parse_refusal(d.pop("refusal"))

        def _parse_price(data: object) -> MoneyAmount | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                price_type_1 = MoneyAmount.from_dict(data)

                return price_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(MoneyAmount | None, data)

        price = _parse_price(d.pop("price"))

        def _parse_purchase_id(data: object) -> None | UUID:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                purchase_id_type_0 = UUID(data)

                return purchase_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | UUID, data)

        purchase_id = _parse_purchase_id(d.pop("purchase_id"))

        def _parse_renews_on(data: object) -> datetime.date | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                renews_on_type_0 = datetime.date.fromisoformat(data)

                return renews_on_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.date | None, data)

        renews_on = _parse_renews_on(d.pop("renews_on"))

        def _parse_ends_on(data: object) -> datetime.date | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                ends_on_type_0 = datetime.date.fromisoformat(data)

                return ends_on_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.date | None, data)

        ends_on = _parse_ends_on(d.pop("ends_on"))

        enabled = d.pop("enabled")

        def _parse_window_weekday(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        window_weekday = _parse_window_weekday(d.pop("window_weekday"))

        window_hour = d.pop("window_hour")

        timezone = d.pop("timezone")

        def _parse_next_window_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                next_window_at_type_0 = datetime.datetime.fromisoformat(data)

                return next_window_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        next_window_at = _parse_next_window_at(d.pop("next_window_at"))

        def _parse_last_run_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_run_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_run_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        last_run_at = _parse_last_run_at(d.pop("last_run_at"))

        def _parse_last_outcome(
            data: object,
        ) -> (
            None
            | SiteAppAutoUpdateLastOutcomeType1
            | SiteAppAutoUpdateLastOutcomeType2Type1
            | SiteAppAutoUpdateLastOutcomeType3Type1
        ):
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_outcome_type_1 = SiteAppAutoUpdateLastOutcomeType1(data)

                return last_outcome_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_outcome_type_2_type_1 = SiteAppAutoUpdateLastOutcomeType2Type1(data)

                return last_outcome_type_2_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_outcome_type_3_type_1 = SiteAppAutoUpdateLastOutcomeType3Type1(data)

                return last_outcome_type_3_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(
                None
                | SiteAppAutoUpdateLastOutcomeType1
                | SiteAppAutoUpdateLastOutcomeType2Type1
                | SiteAppAutoUpdateLastOutcomeType3Type1,
                data,
            )

        last_outcome = _parse_last_outcome(d.pop("last_outcome"))

        def _parse_last_detail(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        last_detail = _parse_last_detail(d.pop("last_detail"))

        update_now = SiteAppAutoUpdateUpdateNow.from_dict(d.pop("update_now"))

        _version = d.pop("version", UNSET)
        version: SiteAppAutoUpdateVersion | Unset
        if isinstance(_version, Unset):
            version = UNSET
        else:
            version = SiteAppAutoUpdateVersion.from_dict(_version)

        site_app_auto_update = cls(
            site_id=site_id,
            app_key=app_key,
            code=code,
            offered=offered,
            active=active,
            can_buy=can_buy,
            refusal=refusal,
            price=price,
            purchase_id=purchase_id,
            renews_on=renews_on,
            ends_on=ends_on,
            enabled=enabled,
            window_weekday=window_weekday,
            window_hour=window_hour,
            timezone=timezone,
            next_window_at=next_window_at,
            last_run_at=last_run_at,
            last_outcome=last_outcome,
            last_detail=last_detail,
            update_now=update_now,
            version=version,
        )

        return site_app_auto_update
