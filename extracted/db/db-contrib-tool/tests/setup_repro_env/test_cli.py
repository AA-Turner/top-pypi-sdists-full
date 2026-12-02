"""Unit tests for cli.py."""

import pytest

import db_contrib_tool.setup_repro_env.cli as under_test


def test_edition_option_accepts_atlas():
    option = next(param for param in under_test.setup_repro_env.params if param.name == "edition")
    assert option.type.convert("atlas", option, None) == "atlas"


class TestMassageVersions:
    @pytest.mark.parametrize(
        "input_versions,install_last_continuous,install_last_lts,install_last_patch,expected_versions",
        [
            (
                tuple(),
                False,
                False,
                False,
                ["last-continuous=last-continuous", "last-lts=last-lts"],
            ),
            (
                tuple(),
                True,
                False,
                False,
                ["last-continuous=last-continuous"],
            ),
            (
                tuple(),
                False,
                True,
                False,
                ["last-lts=last-lts"],
            ),
            (
                tuple(),
                True,
                True,
                False,
                ["last-continuous=last-continuous", "last-lts=last-lts"],
            ),
            (
                ("5.0",),
                False,
                False,
                False,
                ["5.0"],
            ),
            (
                ("5.0",),
                True,
                False,
                False,
                ["5.0", "last-continuous=last-continuous"],
            ),
            (
                ("5.0",),
                False,
                True,
                False,
                ["5.0", "last-lts=last-lts"],
            ),
            (
                ("5.0",),
                True,
                True,
                False,
                ["5.0", "last-continuous=last-continuous", "last-lts=last-lts"],
            ),
            (
                ("last-continuous",),
                False,
                False,
                False,
                ["last-continuous=last-continuous"],
            ),
            (
                ("last-continuous",),
                True,
                False,
                False,
                ["last-continuous=last-continuous"],
            ),
            (
                ("last-continuous",),
                False,
                True,
                False,
                ["last-continuous=last-continuous", "last-lts=last-lts"],
            ),
            (
                ("last-continuous",),
                True,
                True,
                False,
                ["last-continuous=last-continuous", "last-lts=last-lts"],
            ),
            (
                ("last-lts",),
                False,
                False,
                False,
                ["last-lts=last-lts"],
            ),
            (
                ("last-lts",),
                True,
                False,
                False,
                ["last-continuous=last-continuous", "last-lts=last-lts"],
            ),
            (
                ("last-lts",),
                False,
                True,
                False,
                ["last-lts=last-lts"],
            ),
            (
                ("last-lts",),
                True,
                True,
                False,
                ["last-continuous=last-continuous", "last-lts=last-lts"],
            ),
            (
                ("last-continuous", "last-lts"),
                False,
                False,
                False,
                ["last-continuous=last-continuous", "last-lts=last-lts"],
            ),
            (
                ("last-continuous", "last-lts"),
                True,
                False,
                False,
                ["last-continuous=last-continuous", "last-lts=last-lts"],
            ),
            (
                ("last-continuous", "last-lts"),
                False,
                True,
                False,
                ["last-continuous=last-continuous", "last-lts=last-lts"],
            ),
            (
                ("last-continuous", "last-lts"),
                True,
                True,
                False,
                ["last-continuous=last-continuous", "last-lts=last-lts"],
            ),
            # last-patch coverage: not part of the no-arg default.
            (
                ("last-patch",),
                False,
                False,
                False,
                ["last-patch=last-patch"],
            ),
            (
                tuple(),
                False,
                False,
                True,
                ["last-patch=last-patch"],
            ),
            (
                ("5.0",),
                False,
                False,
                True,
                ["5.0", "last-patch=last-patch"],
            ),
            (
                ("last-patch",),
                False,
                False,
                True,
                ["last-patch=last-patch"],
            ),
            (
                tuple(),
                True,
                True,
                True,
                [
                    "last-continuous=last-continuous",
                    "last-lts=last-lts",
                    "last-patch=last-patch",
                ],
            ),
        ],
    )
    def test_massage_versions(
        self,
        input_versions,
        install_last_continuous,
        install_last_lts,
        install_last_patch,
        expected_versions,
    ):
        versions = under_test.massage_versions(
            install_last_continuous=install_last_continuous,
            install_last_lts=install_last_lts,
            install_last_patch=install_last_patch,
            input_versions=input_versions,
        )

        assert len(versions) == len(expected_versions)
        assert all(version in expected_versions for version in versions)
