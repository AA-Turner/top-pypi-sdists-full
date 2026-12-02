from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.compute_install_media import ComputeInstallMedia


T = TypeVar("T", bound="ComputeServerRecovery")


@_attrs_define
class ComputeServerRecovery:
    """
    Attributes:
        rescue_supported (bool):
        install_media_supported (bool):
        rescue_enabled (bool):
        install_media (ComputeInstallMedia | None):
        available_install_media (list[ComputeInstallMedia]):
    """

    rescue_supported: bool
    install_media_supported: bool
    rescue_enabled: bool
    install_media: ComputeInstallMedia | None
    available_install_media: list[ComputeInstallMedia]

    def to_dict(self) -> dict[str, Any]:
        from ..models.compute_install_media import ComputeInstallMedia  # noqa: PLC0415

        rescue_supported = self.rescue_supported

        install_media_supported = self.install_media_supported

        rescue_enabled = self.rescue_enabled

        install_media: dict[str, Any] | None
        if isinstance(self.install_media, ComputeInstallMedia):
            install_media = self.install_media.to_dict()
        else:
            install_media = self.install_media

        available_install_media = []
        for available_install_media_item_data in self.available_install_media:
            available_install_media_item = available_install_media_item_data.to_dict()
            available_install_media.append(available_install_media_item)

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "rescue_supported": rescue_supported,
                "install_media_supported": install_media_supported,
                "rescue_enabled": rescue_enabled,
                "install_media": install_media,
                "available_install_media": available_install_media,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.compute_install_media import ComputeInstallMedia  # noqa: PLC0415

        d = dict(src_dict)
        rescue_supported = d.pop("rescue_supported")

        install_media_supported = d.pop("install_media_supported")

        rescue_enabled = d.pop("rescue_enabled")

        def _parse_install_media(data: object) -> ComputeInstallMedia | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                install_media_type_0 = ComputeInstallMedia.from_dict(data)

                return install_media_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(ComputeInstallMedia | None, data)

        install_media = _parse_install_media(d.pop("install_media"))

        available_install_media = []
        _available_install_media = d.pop("available_install_media")
        for available_install_media_item_data in _available_install_media:
            available_install_media_item = ComputeInstallMedia.from_dict(available_install_media_item_data)

            available_install_media.append(available_install_media_item)

        compute_server_recovery = cls(
            rescue_supported=rescue_supported,
            install_media_supported=install_media_supported,
            rescue_enabled=rescue_enabled,
            install_media=install_media,
            available_install_media=available_install_media,
        )

        return compute_server_recovery
