"""Unit tests for cli.py."""

import pytest

import db_contrib_tool.setup_mongot_repro_env.cli as under_test


class TestUrlPath:
    @pytest.mark.parametrize(
        "version,architecture,platform,expected_url_path",
        [
            (
                "latest",
                "x86_64",
                "linux",
                "https://internal-downloads.mongodb.com/search/atlas-search-localdev/mongot_latest_linux_x86_64.tgz",
            ),
            (
                "latest",
                "aarch64",
                "linux",
                "https://internal-downloads.mongodb.com/search/atlas-search-localdev/mongot_latest_linux_aarch64.tgz",
            ),
            (
                "release",
                "x86_64",
                "linux",
                "https://internal-downloads.mongodb.com/search/release/mongot_latest_localdev_linux_x86_64.tgz",
            ),
            (
                "release",
                "aarch64",
                "linux",
                "https://internal-downloads.mongodb.com/search/release/mongot_latest_localdev_linux_aarch64.tgz",
            ),
        ],
    )
    def test_massage_url_path(self, version, architecture, platform, expected_url_path):
        generated_url_path = under_test.massage_url_path(
            version=version,
            architecture=architecture,
            platform=platform,
        )
        assert generated_url_path == expected_url_path

    # Mongot doesn't support macos
    @pytest.mark.parametrize(
        "version,architecture,platform",
        [
            ("latest", "x86_64", "macos"),
            ("latest", "aarch64", "macos"),
            ("release", "x86_64", "macos"),
            ("release", "aarch64", "macos"),
        ],
    )
    def test_massage_url_path_raises_error(self, version, architecture, platform):
        with pytest.raises(ValueError):
            under_test.massage_url_path(
                version,
                architecture,
                platform,
            )
