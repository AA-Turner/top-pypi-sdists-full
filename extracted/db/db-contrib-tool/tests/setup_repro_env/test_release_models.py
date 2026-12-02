import pytest

import db_contrib_tool.setup_repro_env.release_models as under_test


class TestReleasesFromJson:
    def test_versions_are_absent(self):
        downloads_json = {}
        result = under_test.Releases.from_json(downloads_json)

        assert result.versions == {}
        assert result.git_hashes == {}

    def test_versions_are_not_parsable(self):
        downloads_json = {
            "versions": [
                {"random-key": "random-value"},
                {"version": "version-value"},
                {"githash": "githash-value"},
                {"downloads": []},
                {"version": "version-value", "githash": "githash-value"},
                {"version": "version-value", "downloads": []},
                {"githash": "githash-value", "downloads": []},
            ]
        }

        result = under_test.Releases.from_json(downloads_json)

        assert result.versions == {}
        assert result.git_hashes == {}

    def test_versions_partially_parsable(self):
        downloads_json = {
            "versions": [
                {"version": "version-value", "githash": "githash-value", "downloads": []},
                {"random-key": "random-value"},
                {"version": "version-value-1"},
                {"githash": "githash-value-2"},
                {"downloads": []},
                {"version": "version-value-3", "githash": "githash-value-3"},
                {"version": "version-value-4", "downloads": []},
                {"githash": "githash-value-5", "downloads": []},
            ]
        }

        result = under_test.Releases.from_json(downloads_json)

        assert len(result.versions) == 1
        assert "version-value" in result.versions
        assert result.versions["version-value"].version == "version-value"
        assert result.versions["version-value"].git_hash == "githash-value"
        assert result.versions["version-value"].builds == {}

        assert len(result.git_hashes) == 1
        assert "githash-value" in result.git_hashes
        assert result.git_hashes["githash-value"].version == "version-value"
        assert result.git_hashes["githash-value"].git_hash == "githash-value"
        assert result.git_hashes["githash-value"].builds == {}

    def test_download_metadata_not_parsable(self):
        downloads_json = {
            "versions": [
                {
                    "version": "version-value",
                    "githash": "githash-value",
                    "downloads": [
                        {"random-key": "random-value"},
                        {
                            "arch": "arch-value",
                            "edition": "edition-value",
                            "target": "target-value",
                        },
                        {
                            "arch": "arch-value",
                            "edition": "edition-value",
                            "archive": {"url": "url-value", "debug_symbols": "debug-symbols-value"},
                        },
                        {
                            "arch": "arch-value",
                            "target": "target-value",
                            "archive": {"url": "url-value", "debug_symbols": "debug-symbols-value"},
                        },
                        {
                            "edition": "edition-value",
                            "target": "target-value",
                            "archive": {"url": "url-value", "debug_symbols": "debug-symbols-value"},
                        },
                    ],
                }
            ]
        }

        result = under_test.Releases.from_json(downloads_json)

        assert len(result.versions) == 1
        assert "version-value" in result.versions
        assert result.versions["version-value"].version == "version-value"
        assert result.versions["version-value"].git_hash == "githash-value"
        assert result.versions["version-value"].builds == {}

        assert len(result.git_hashes) == 1
        assert "githash-value" in result.git_hashes
        assert result.git_hashes["githash-value"].version == "version-value"
        assert result.git_hashes["githash-value"].git_hash == "githash-value"
        assert result.git_hashes["githash-value"].builds == {}

    def test_download_metadata_partially_parsable(self):
        downloads_json = {
            "versions": [
                {
                    "version": "version-value",
                    "githash": "githash-value",
                    "downloads": [
                        {
                            "arch": "arch-value",
                            "edition": "edition-value",
                            "target": "target-value",
                            "archive": {"url": "url-value", "debug_symbols": "debug-symbols-value"},
                        },
                        {"random-key": "random-value"},
                        {
                            "arch": "arch-value-1",
                            "edition": "edition-value-1",
                            "target": "target-value-1",
                        },
                        {
                            "arch": "arch-value-5",
                            "edition": "edition-value-5",
                            "archive": {
                                "url": "url-value-5",
                                "debug_symbols": "debug-symbols-value-5",
                            },
                        },
                        {
                            "arch": "arch-value-6",
                            "target": "target-value-6",
                            "archive": {
                                "url": "url-value-6",
                                "debug_symbols": "debug-symbols-value-6",
                            },
                        },
                        {
                            "edition": "edition-value-7",
                            "target": "target-value-7",
                            "archive": {
                                "url": "url-value-7",
                                "debug_symbols": "debug-symbols-value-7",
                            },
                        },
                    ],
                }
            ]
        }

        result = under_test.Releases.from_json(downloads_json)

        assert len(result.versions) == 1
        assert "version-value" in result.versions
        assert len(result.versions["version-value"].builds) == 1
        build = result.versions["version-value"].builds.get(
            under_test.BuildMetadataKey(
                arch="arch-value", edition="edition-value", target="target-value"
            )
        )
        assert build is not None
        assert build.arch == "arch-value"
        assert build.edition == "edition-value"
        assert build.target == "target-value"
        assert build.urls.binary == "url-value"
        assert build.urls.debug_symbols == "debug-symbols-value"

        assert len(result.git_hashes) == 1
        assert "githash-value" in result.git_hashes
        assert len(result.git_hashes["githash-value"].builds) == 1
        build = result.git_hashes["githash-value"].builds.get(
            under_test.BuildMetadataKey(
                arch="arch-value", edition="edition-value", target="target-value"
            )
        )
        assert build is not None
        assert build.arch == "arch-value"
        assert build.edition == "edition-value"
        assert build.target == "target-value"
        assert build.urls.binary == "url-value"
        assert build.urls.debug_symbols == "debug-symbols-value"

    @pytest.mark.parametrize(
        "builds_json,expected_result",
        [
            (
                [
                    {
                        "arch": "arch-value",
                        "edition": "edition-value",
                        "target": "target-value",
                        "archive": {"url": "url-value", "debug_symbols": "debug-symbols-value"},
                    },
                ],
                under_test.DownloadMetadata(
                    arch="arch-value",
                    edition="edition-value",
                    target="target-value",
                    urls=under_test.ReleaseUrls(
                        binary="url-value", debug_symbols="debug-symbols-value"
                    ),
                ),
            ),
            (
                [
                    {
                        "arch": "arch-value",
                        "edition": "edition-value",
                        "target": "target-value",
                        "archive": {"url": "url-value"},
                    },
                ],
                under_test.DownloadMetadata(
                    arch="arch-value",
                    edition="edition-value",
                    target="target-value",
                    urls=under_test.ReleaseUrls(binary="url-value", debug_symbols=None),
                ),
            ),
            (
                [
                    {
                        "arch": "arch-value",
                        "edition": "edition-value",
                        "target": "target-value",
                        "archive": {"debug_symbols": "debug-symbols-value"},
                    },
                ],
                under_test.DownloadMetadata(
                    arch="arch-value",
                    edition="edition-value",
                    target="target-value",
                    urls=under_test.ReleaseUrls(binary=None, debug_symbols="debug-symbols-value"),
                ),
            ),
            (
                [
                    {
                        "arch": "arch-value",
                        "edition": "edition-value",
                        "target": "target-value",
                        "archive": {},
                    },
                ],
                under_test.DownloadMetadata(
                    arch="arch-value",
                    edition="edition-value",
                    target="target-value",
                    urls=under_test.ReleaseUrls(binary=None, debug_symbols=None),
                ),
            ),
        ],
    )
    def test_download_metadata_fully_parsable(self, builds_json, expected_result):
        downloads_json = {
            "versions": [
                {"version": "version-value", "githash": "githash-value", "downloads": builds_json}
            ]
        }

        result = under_test.Releases.from_json(downloads_json)

        assert len(result.versions) == 1
        assert "version-value" in result.versions
        assert len(result.versions["version-value"].builds) == 1
        build = result.versions["version-value"].builds.get(
            under_test.BuildMetadataKey(
                arch="arch-value", edition="edition-value", target="target-value"
            )
        )
        assert build is not None
        assert build.arch == expected_result.arch
        assert build.edition == expected_result.edition
        assert build.target == expected_result.target
        assert build.urls.binary == expected_result.urls.binary
        assert build.urls.debug_symbols == expected_result.urls.debug_symbols

        assert len(result.git_hashes) == 1
        assert "githash-value" in result.git_hashes
        assert len(result.git_hashes["githash-value"].builds) == 1
        build = result.git_hashes["githash-value"].builds.get(
            under_test.BuildMetadataKey(
                arch="arch-value", edition="edition-value", target="target-value"
            )
        )
        assert build is not None
        assert build.arch == expected_result.arch
        assert build.edition == expected_result.edition
        assert build.target == expected_result.target
        assert build.urls.binary == expected_result.urls.binary
        assert build.urls.debug_symbols == expected_result.urls.debug_symbols
