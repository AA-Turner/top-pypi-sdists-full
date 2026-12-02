from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define

T = TypeVar("T", bound="SiteSecurityFixesResponseDataPluginAutoUpdates")


@_attrs_define
class SiteSecurityFixesResponseDataPluginAutoUpdates:
    """What the site's plugin auto-update policy really covers. `site_wide` is the site-wide switch; `except` names the
    plugins whose own setting differs from it (on when the site is off, off when the site is on).

        Attributes:
            site_wide (bool):
            except_ (list[str]):
    """

    site_wide: bool
    except_: list[str]

    def to_dict(self) -> dict[str, Any]:
        site_wide = self.site_wide

        except_ = self.except_

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "site_wide": site_wide,
                "except": except_,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        site_wide = d.pop("site_wide")

        except_ = cast(list[str], d.pop("except"))

        site_security_fixes_response_data_plugin_auto_updates = cls(
            site_wide=site_wide,
            except_=except_,
        )

        return site_security_fixes_response_data_plugin_auto_updates
