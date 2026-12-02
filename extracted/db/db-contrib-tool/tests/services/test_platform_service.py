"""Unit tests for platform_service.py."""

from typing import Optional
from unittest.mock import MagicMock

import pytest

import db_contrib_tool.services.platform_service as under_test
from db_contrib_tool.clients.platform_details import PlatformDetailsClient


@pytest.fixture()
def platform_details():
    platform_details = MagicMock(spec_set=PlatformDetailsClient)
    return platform_details


@pytest.fixture()
def platform_service(platform_details):
    platform_service = under_test.PlatformService(platform_details_client=platform_details)
    return platform_service


class TestInferPlatform:
    @pytest.mark.parametrize(
        "edition,version",
        [
            ("base", "4.2"),
            ("enterprise", "4.2"),
            ("base", "4.0"),
            (None, "4.2"),
            ("base", None),
            (None, None),
        ],
    )
    def test_infer_platform_darwin(
        self,
        edition: Optional[str],
        version: Optional[str],
        platform_service: under_test.PlatformService,
        platform_details: PlatformDetailsClient,
    ):
        platform_details.get_platform_system.return_value = "Darwin"

        platform = platform_service.infer_platform(edition, version)

        assert platform == "macos"

    @pytest.mark.parametrize(
        "edition,version,suffix",
        [
            ("base", "4.2", "_x86_64-2012plus"),
            ("enterprise", "4.2", ""),
            ("base", "4.0", ""),
            (None, "4.2", ""),
            ("base", None, ""),
            (None, None, ""),
        ],
    )
    def test_infer_platform_windows(
        self,
        edition: Optional[str],
        version: Optional[str],
        suffix: str,
        platform_service: under_test.PlatformService,
        platform_details: PlatformDetailsClient,
    ):
        platform_details.get_platform_system.return_value = "Windows"

        platform = platform_service.infer_platform(edition, version)

        assert platform == f"windows{suffix}"

    @pytest.mark.parametrize(
        "edition,version,distro_id,major_version,minor_version,expected_platform",
        [
            ("base", "4.2", "ubuntu", "18", "04", "ubuntu1804"),
            ("enterprise", "4.2", "ubuntu", "18", "04", "ubuntu1804"),
            ("base", "4.0", "ubuntu", "18", "04", "ubuntu1804"),
            (None, "4.2", "ubuntu", "18", "04", "ubuntu1804"),
            ("base", None, "ubuntu", "18", "04", "ubuntu1804"),
            (None, None, "ubuntu", "18", "04", "ubuntu1804"),
            ("base", "4.2", "rhel", "8", "0", "rhel80"),
            ("enterprise", "4.2", "rhel", "8", "0", "rhel80"),
            ("base", "4.0", "rhel", "8", "0", "rhel80"),
            (None, "4.2", "rhel", "8", "0", "rhel80"),
            ("base", None, "rhel", "8", "0", "rhel80"),
            (None, None, "rhel", "8", "0", "rhel80"),
        ],
    )
    def test_infer_platform_linux(
        self,
        edition: Optional[str],
        version: Optional[str],
        distro_id: str,
        major_version: str,
        minor_version: str,
        expected_platform: str,
        platform_service: under_test.PlatformService,
        platform_details: PlatformDetailsClient,
    ):
        platform_details.get_platform_system.return_value = "Linux"
        platform_details.get_distro_id.return_value = distro_id
        platform_details.get_distro_major_version.return_value = major_version
        platform_details.get_distro_minor_version.return_value = minor_version

        platform = platform_service.infer_platform(edition, version)

        assert platform == expected_platform

    @pytest.mark.parametrize(
        "edition,version",
        [
            ("base", "4.2"),
            ("enterprise", "4.2"),
            ("base", "4.0"),
            (None, "4.2"),
            ("base", None),
            (None, None),
        ],
    )
    def test_infer_platform_others(
        self,
        edition: Optional[str],
        version: Optional[str],
        platform_service: under_test.PlatformService,
        platform_details: PlatformDetailsClient,
    ):
        platform_details.get_platform_system.return_value = "Java"

        with pytest.raises(ValueError):
            platform_service.infer_platform(edition, version)

    @pytest.mark.parametrize(
        "edition,version,distro_id,distro_like,major_version,minor_version,expected_platform",
        [
            ("base", "4.2", "pop", "ubuntu debian", "22", "04", "ubuntu2204"),
            ("enterprise", "4.2", "pop", "ubuntu debian", "22", "04", "ubuntu2204"),
            ("base", "4.0", "linuxmint", "ubuntu debian", "20", "04", "ubuntu2004"),
            (None, "4.2", "pop", "ubuntu debian", "22", "04", "ubuntu2204"),
            ("base", None, "pop", "ubuntu debian", "22", "04", "ubuntu2204"),
            (None, None, "pop", "ubuntu debian", "22", "04", "ubuntu2204"),
        ],
    )
    def test_infer_platform_ubuntu_based_distros(
        self,
        edition: Optional[str],
        version: Optional[str],
        distro_id: str,
        distro_like: str,
        major_version: str,
        minor_version: str,
        expected_platform: str,
        platform_service: under_test.PlatformService,
        platform_details: PlatformDetailsClient,
    ):
        platform_details.get_platform_system.return_value = "Linux"
        platform_details.get_distro_id.return_value = distro_id
        platform_details.get_distro_like.return_value = distro_like
        platform_details.get_distro_major_version.return_value = major_version
        platform_details.get_distro_minor_version.return_value = minor_version

        platform = platform_service.infer_platform(edition, version)

        assert platform == expected_platform

    @pytest.mark.parametrize(
        "edition,version",
        [
            ("base", "4.2"),
            ("enterprise", "4.2"),
            ("base", "4.0"),
            (None, "4.2"),
            ("base", None),
            (None, None),
        ],
    )
    def test_infer_platform_other_linux(
        self,
        edition: Optional[str],
        version: Optional[str],
        platform_service: under_test.PlatformService,
        platform_details: PlatformDetailsClient,
    ):
        platform_details.get_platform_system.return_value = "Linux"
        platform_details.get_distro_id.return_value = "debian"
        platform_details.get_distro_like.return_value = ""

        with pytest.raises(ValueError):
            platform_service.infer_platform(edition, version)
