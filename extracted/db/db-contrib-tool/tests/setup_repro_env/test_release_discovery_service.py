from random import shuffle
from unittest.mock import MagicMock, patch

import botocore
import botocore.exceptions
import pytest

import db_contrib_tool.setup_repro_env.release_discovery_service as under_test
from db_contrib_tool.config import DownloadTarget
from db_contrib_tool.services.platform_service import PlatformService
from db_contrib_tool.setup_repro_env.release_models import (
    BuildMetadataKey,
    DownloadMetadata,
    Release,
    Releases,
    ReleaseUrls,
)
from db_contrib_tool.setup_repro_env.request_models import (
    ReleaseUrlsInfo,
    RequestTarget,
    RequestType,
)


@pytest.fixture()
def release_feed_provider():
    release_feed_provider = MagicMock(spec_set=under_test.ReleaseFeedProvider)
    return release_feed_provider


@pytest.fixture()
def platform_service():
    platform_service = MagicMock(spec_set=PlatformService)
    return platform_service


@pytest.fixture()
def release_discovery_service(release_feed_provider, platform_service):
    release_discovery_service = under_test.ReleaseDiscoveryService(
        release_feed_provider=release_feed_provider,
        platform_service=platform_service,
    )
    return release_discovery_service


class TestPublicReleaseFeedProvider:
    def test_fetch_uses_http(self):
        downloads_json = {"versions": []}
        with (
            patch.object(under_test, "requests") as requests_mock,
            patch.object(under_test, "boto3") as boto3_mock,
        ):
            requests_mock.get.return_value.status_code = 200
            requests_mock.get.return_value.json.return_value = downloads_json

            under_test.PublicReleaseFeedProvider().get_releases()

            requests_mock.get.assert_called_once_with(under_test.DOWNLOADS_JSON_URL)
            boto3_mock.client.assert_not_called()

    def test_get_releases_caches_result(self):
        with patch.object(under_test, "requests") as requests_mock:
            requests_mock.get.return_value.status_code = 200
            requests_mock.get.return_value.json.return_value = {"versions": []}

            provider = under_test.PublicReleaseFeedProvider()
            provider.get_releases()
            provider.get_releases()

            requests_mock.get.assert_called_once_with(under_test.DOWNLOADS_JSON_URL)


class TestAtlasReleaseFeedProvider:
    def test_fetch_uses_s3(self):
        with (
            patch.object(under_test, "boto3") as boto3_mock,
            patch.object(under_test, "requests") as requests_mock,
        ):
            s3_client = boto3_mock.client.return_value
            s3_client.get_object.return_value = {
                "Body": MagicMock(read=MagicMock(return_value=b'{"versions": []}'))
            }

            under_test.AtlasReleaseFeedProvider().get_releases()

            boto3_mock.client.assert_called_once_with("s3")
            s3_client.get_object.assert_called_once_with(
                Bucket=under_test.ATLAS_FEED_BUCKET, Key=under_test.ATLAS_FEED_KEY
            )
            requests_mock.get.assert_not_called()

    def test_get_releases_caches_result(self):
        with patch.object(under_test, "boto3") as boto3_mock:
            s3_client = boto3_mock.client.return_value
            s3_client.get_object.return_value = {
                "Body": MagicMock(read=MagicMock(return_value=b'{"versions": []}'))
            }

            provider = under_test.AtlasReleaseFeedProvider()
            provider.get_releases()
            provider.get_releases()

            s3_client.get_object.assert_called_once_with(
                Bucket=under_test.ATLAS_FEED_BUCKET, Key=under_test.ATLAS_FEED_KEY
            )


class TestReleaseFeedProviderFor:
    def test_public_feed_source(self):
        provider = under_test.release_feed_provider_for(under_test.ReleaseSource.PUBLIC_FEED)
        assert isinstance(provider, under_test.PublicReleaseFeedProvider)

    def test_atlas_feed_source(self):
        provider = under_test.release_feed_provider_for(under_test.ReleaseSource.ATLAS_FEED)
        assert isinstance(provider, under_test.AtlasReleaseFeedProvider)


class TestReleaseDiscoveryService:
    @pytest.mark.parametrize(
        "request_type", [RequestType.MONGO_PATCH_VERSION, RequestType.MONGO_LAST_PATCH_VERSION]
    )
    @pytest.mark.parametrize(
        "requested,published", [("enterprise", "atlas"), ("atlas", "enterprise")]
    )
    @pytest.mark.parametrize("private_feed", [True, False])
    def test_edition_aliases_only_apply_to_atlas_feed(
        self, platform_service, request_type, requested, published, private_feed
    ):
        provider = (
            under_test.AtlasReleaseFeedProvider()
            if private_feed
            else under_test.PublicReleaseFeedProvider()
        )
        releases = {}
        for version, edition in [("9.1.0-rc1024", published), ("9.1.0-rc1023", requested)]:
            urls = ReleaseUrls(
                binary=f"s3://bucket/{version}.tgz",
                debug_symbols=f"s3://bucket/{version}-debugsymbols.tgz",
            )
            key = BuildMetadataKey("aarch64", edition, "amazon2023")
            releases[version] = Release(version, version, {key: DownloadMetadata(*key, urls)})
        provider._cached_releases = Releases(versions=releases, git_hashes={})
        service = under_test.ReleaseDiscoveryService(provider, platform_service)
        request = RequestTarget(request_type=request_type, identifier="9.1.0-rc1024")
        target = DownloadTarget(architecture="aarch64", edition=requested, platform="amazon2023")
        with patch.object(service, "_is_url_reachable", return_value=True):
            result = service.find_release_urls(request, target)
        if private_feed:
            assert result.git_hash == "9.1.0-rc1024"
            assert result.urls.binary == "s3://bucket/9.1.0-rc1024.tgz"
            assert result.urls.debug_symbols == "s3://bucket/9.1.0-rc1024-debugsymbols.tgz"
        elif request_type == RequestType.MONGO_LAST_PATCH_VERSION:
            assert result.git_hash == "9.1.0-rc1023"
        else:
            assert result is None

    def test_atlas_feed_prefers_exact_edition(self, platform_service):
        service = under_test.ReleaseDiscoveryService(
            under_test.AtlasReleaseFeedProvider(), platform_service
        )
        builds = {
            BuildMetadataKey("aarch64", edition, "amazon2023"): DownloadMetadata(
                "aarch64", edition, "amazon2023", ReleaseUrls(binary=edition)
            )
            for edition in ("atlas", "enterprise")
        }
        release = Release("9.1.0-rc1024", "release", builds)
        for key, build in builds.items():
            assert service._find_build(release, key) == build
        assert (
            service._find_build(release, BuildMetadataKey("x86_64", "atlas", "amazon2023")) is None
        )
        assert (
            service._find_build(release, BuildMetadataKey("aarch64", "atlas", "ubuntu2204")) is None
        )
        assert (
            service._find_build(release, BuildMetadataKey("aarch64", "base", "amazon2023")) is None
        )

    @pytest.mark.parametrize(
        "download_target,expected_result",
        [
            (
                DownloadTarget(architecture="x86_64", edition="enterprise", platform="ubuntu1804"),
                ReleaseUrlsInfo(
                    urls=ReleaseUrls(
                        binary="ubuntu1804-binary", debug_symbols="ubuntu1804-symbols"
                    ),
                    git_hash="git-hash-0",
                ),
            ),
            (
                DownloadTarget(architecture="arm64", edition="base", platform="macos"),
                ReleaseUrlsInfo(
                    urls=ReleaseUrls(binary="macos-binary", debug_symbols="macos-symbols"),
                    git_hash="git-hash-0",
                ),
            ),
            (
                DownloadTarget(architecture="arm64", edition="enterprise", platform="macos"),
                None,
            ),
        ],
    )
    def test_find_release_urls_when_builds_exist(
        self,
        release_discovery_service,
        release_feed_provider,
        download_target,
        expected_result,
    ):
        request_target = RequestTarget(
            request_type=RequestType.MONGO_PATCH_VERSION, identifier="6.0.0"
        )
        releases_json = {
            "versions": [
                {
                    "version": "6.0.0",
                    "githash": "git-hash-0",
                    "downloads": [
                        {
                            "arch": "x86_64",
                            "edition": "enterprise",
                            "target": "ubuntu1804",
                            "archive": {
                                "url": "ubuntu1804-binary",
                                "debug_symbols": "ubuntu1804-symbols",
                            },
                        },
                        {
                            "arch": "arm64",
                            "edition": "base",
                            "target": "macos",
                            "archive": {
                                "url": "macos-binary",
                                "debug_symbols": "macos-symbols",
                            },
                        },
                    ],
                },
            ]
        }
        release_feed_provider.get_releases.return_value = Releases.from_json(releases_json)

        result = release_discovery_service.find_release_urls(request_target, download_target)

        if expected_result is None:
            assert result == expected_result
        else:
            assert result.urls.binary == expected_result.urls.binary
            assert result.urls.debug_symbols == expected_result.urls.debug_symbols
            assert result.git_hash == expected_result.git_hash

    @pytest.mark.parametrize(
        "download_target",
        [
            DownloadTarget(architecture="x86_64", edition="enterprise", platform="ubuntu1804"),
            DownloadTarget(architecture="arm64", edition="base", platform="macos"),
            DownloadTarget(architecture="arm64", edition="enterprise", platform="macos"),
        ],
    )
    def test_find_release_urls_when_builds_absent(
        self,
        release_discovery_service,
        release_feed_provider,
        download_target,
    ):
        request_target = RequestTarget(
            request_type=RequestType.MONGO_PATCH_VERSION, identifier="6.0.0"
        )
        releases_json = {
            "versions": [
                {
                    "version": "6.0.0",
                    "githash": "git-hash-0",
                    "downloads": [],
                },
            ]
        }
        release_feed_provider.get_releases.return_value = Releases.from_json(releases_json)

        result = release_discovery_service.find_release_urls(request_target, download_target)

        assert result is None

    @pytest.mark.parametrize(
        "download_target",
        [
            DownloadTarget(architecture="x86_64", edition="enterprise", platform="ubuntu1804"),
            DownloadTarget(architecture="arm64", edition="base", platform="macos"),
            DownloadTarget(architecture="arm64", edition="enterprise", platform="macos"),
        ],
    )
    def test_find_release_urls_when_releases_absent(
        self,
        release_discovery_service,
        release_feed_provider,
        download_target,
    ):
        request_target = RequestTarget(
            request_type=RequestType.MONGO_PATCH_VERSION, identifier="6.0.0"
        )
        releases_json = {"versions": []}
        release_feed_provider.get_releases.return_value = Releases.from_json(releases_json)

        result = release_discovery_service.find_release_urls(request_target, download_target)

        assert result is None

    @pytest.mark.parametrize(
        "download_target,inferred_platform,expected_result",
        [
            (
                DownloadTarget(architecture="x86_64", edition="enterprise", platform=None),
                "ubuntu1804",
                ReleaseUrlsInfo(
                    urls=ReleaseUrls(
                        binary="ubuntu1804-binary", debug_symbols="ubuntu1804-symbols"
                    ),
                    git_hash="git-hash-0",
                ),
            ),
            (
                DownloadTarget(architecture="arm64", edition="base", platform=None),
                "macos",
                ReleaseUrlsInfo(
                    urls=ReleaseUrls(binary="macos-binary", debug_symbols="macos-symbols"),
                    git_hash="git-hash-0",
                ),
            ),
            (
                DownloadTarget(architecture="arm64", edition="enterprise", platform=None),
                "macos",
                None,
            ),
        ],
    )
    def test_find_release_urls_while_inferring_platform(
        self,
        release_discovery_service,
        release_feed_provider,
        platform_service,
        download_target,
        inferred_platform,
        expected_result,
    ):
        request_target = RequestTarget(
            request_type=RequestType.MONGO_PATCH_VERSION, identifier="6.0.0"
        )
        releases_json = {
            "versions": [
                {
                    "version": "6.0.0",
                    "githash": "git-hash-0",
                    "downloads": [
                        {
                            "arch": "x86_64",
                            "edition": "enterprise",
                            "target": "ubuntu1804",
                            "archive": {
                                "url": "ubuntu1804-binary",
                                "debug_symbols": "ubuntu1804-symbols",
                            },
                        },
                        {
                            "arch": "arm64",
                            "edition": "base",
                            "target": "macos",
                            "archive": {
                                "url": "macos-binary",
                                "debug_symbols": "macos-symbols",
                            },
                        },
                    ],
                },
            ]
        }
        release_feed_provider.get_releases.return_value = Releases.from_json(releases_json)
        platform_service.infer_platform.return_value = inferred_platform

        result = release_discovery_service.find_release_urls(request_target, download_target)

        if expected_result is None:
            assert result == expected_result
        else:
            assert result.urls.binary == expected_result.urls.binary
            assert result.urls.debug_symbols == expected_result.urls.debug_symbols
            assert result.git_hash == expected_result.git_hash

    @pytest.mark.parametrize(
        "request_target,expected_result",
        [
            (
                RequestTarget(request_type=RequestType.MONGO_RELEASE_VERSION, identifier="6.0"),
                Release(version="6.0.1", git_hash="git-hash-1", builds={}),
            ),
            (
                RequestTarget(request_type=RequestType.MONGO_PATCH_VERSION, identifier="6.0.0"),
                Release(version="6.0.0", git_hash="git-hash-0", builds={}),
            ),
            (
                RequestTarget(request_type=RequestType.GIT_COMMIT, identifier="git-hash-0"),
                Release(version="6.0.0", git_hash="git-hash-0", builds={}),
            ),
            (
                RequestTarget(request_type=RequestType.GIT_BRANCH, identifier="n/a"),
                None,
            ),
            (
                RequestTarget(request_type=RequestType.EVG_VERSION, identifier="n/a"),
                None,
            ),
            (
                RequestTarget(request_type=RequestType.EVG_TASK, identifier="n/a"),
                None,
            ),
        ],
    )
    def test_find_release_when_versions_exist(
        self,
        release_discovery_service,
        release_feed_provider,
        request_target,
        expected_result,
    ):
        releases_json = {
            "versions": [
                {"version": "6.0.0", "githash": "git-hash-0", "downloads": []},
                {"version": "6.0.1", "githash": "git-hash-1", "downloads": []},
            ]
        }
        release_feed_provider.get_releases.return_value = Releases.from_json(releases_json)

        result = release_discovery_service.find_release(request_target)

        if expected_result is None:
            assert result == expected_result
        else:
            assert result.version == expected_result.version
            assert result.git_hash == expected_result.git_hash

    @pytest.mark.parametrize(
        "request_target",
        [
            RequestTarget(request_type=RequestType.MONGO_RELEASE_VERSION, identifier="6.0"),
            RequestTarget(request_type=RequestType.MONGO_PATCH_VERSION, identifier="6.0.0"),
            RequestTarget(request_type=RequestType.GIT_COMMIT, identifier="git-hash-0"),
            RequestTarget(request_type=RequestType.GIT_BRANCH, identifier="n/a"),
            RequestTarget(request_type=RequestType.EVG_VERSION, identifier="n/a"),
            RequestTarget(request_type=RequestType.EVG_TASK, identifier="n/a"),
        ],
    )
    def test_find_release_when_versions_absent(
        self,
        release_discovery_service,
        release_feed_provider,
        request_target,
    ):
        releases_json = {"versions": []}
        release_feed_provider.get_releases.return_value = Releases.from_json(releases_json)

        result = release_discovery_service.find_release(request_target)

        assert result is None

    @staticmethod
    def _last_patch_download_target():
        return DownloadTarget(architecture="x86_64", edition="enterprise", platform="rhel8")

    @staticmethod
    def _last_patch_downloads(version_suffix):
        return [
            {
                "arch": "x86_64",
                "edition": "enterprise",
                "target": "rhel8",
                "archive": {
                    "url": f"rhel8-binary-{version_suffix}",
                    "debug_symbols": f"rhel8-symbols-{version_suffix}",
                },
            }
        ]

    def _mock_reachable_urls(self, requests_mock, reachable_urls):
        def head(url, **kwargs):
            response = MagicMock()
            response.status_code = 200 if url in reachable_urls else 403
            return response

        requests_mock.head.side_effect = head

    def test_find_release_urls_last_patch_returns_exact_when_reachable(
        self,
        release_discovery_service,
        release_feed_provider,
    ):
        request_target = RequestTarget(
            request_type=RequestType.MONGO_LAST_PATCH_VERSION, identifier="8.0.28"
        )
        releases_json = {
            "versions": [
                {
                    "version": "8.0.28",
                    "githash": "git-hash-28",
                    "downloads": self._last_patch_downloads("28"),
                },
            ]
        }
        release_feed_provider.get_releases.return_value = Releases.from_json(releases_json)

        with patch.object(under_test, "requests") as requests_mock:
            self._mock_reachable_urls(requests_mock, {"rhel8-binary-28"})
            result = release_discovery_service.find_release_urls(
                request_target, self._last_patch_download_target()
            )

        assert result.urls.binary == "rhel8-binary-28"
        assert result.git_hash == "git-hash-28"

    def test_find_release_urls_last_patch_falls_back_to_latest_published_in_series(
        self,
        release_discovery_service,
        release_feed_provider,
    ):
        # 8.0.29 isn't published yet, so this falls back to 8.0.28.
        request_target = RequestTarget(
            request_type=RequestType.MONGO_LAST_PATCH_VERSION, identifier="8.0.29"
        )
        releases_json = {
            "versions": [
                {
                    "version": "8.0.27",
                    "githash": "git-hash-27",
                    "downloads": self._last_patch_downloads("27"),
                },
                {
                    "version": "8.0.28",
                    "githash": "git-hash-28",
                    "downloads": self._last_patch_downloads("28"),
                },
                {
                    "version": "7.0.15",
                    "githash": "git-hash-7015",
                    "downloads": self._last_patch_downloads("7015"),
                },
            ]
        }
        release_feed_provider.get_releases.return_value = Releases.from_json(releases_json)

        with patch.object(under_test, "requests") as requests_mock:
            self._mock_reachable_urls(requests_mock, {"rhel8-binary-27", "rhel8-binary-28"})
            result = release_discovery_service.find_release_urls(
                request_target, self._last_patch_download_target()
            )

        assert result.urls.binary == "rhel8-binary-28"
        assert result.git_hash == "git-hash-28"

    def test_find_release_urls_last_patch_skips_published_but_unreachable_binary(
        self,
        release_discovery_service,
        release_feed_provider,
    ):
        # 8.3.8 is published in the feed, but its binary isn't actually downloadable yet
        # (e.g. Atlas rollout ahead of the on-prem release), so this falls back to 8.3.7.
        request_target = RequestTarget(
            request_type=RequestType.MONGO_LAST_PATCH_VERSION, identifier="8.3.8"
        )
        releases_json = {
            "versions": [
                {
                    "version": "8.3.7",
                    "githash": "git-hash-37",
                    "downloads": self._last_patch_downloads("37"),
                },
                {
                    "version": "8.3.8",
                    "githash": "git-hash-38",
                    "downloads": self._last_patch_downloads("38"),
                },
            ]
        }
        release_feed_provider.get_releases.return_value = Releases.from_json(releases_json)

        with patch.object(under_test, "requests") as requests_mock:
            self._mock_reachable_urls(requests_mock, {"rhel8-binary-37"})
            result = release_discovery_service.find_release_urls(
                request_target, self._last_patch_download_target()
            )

        assert result.urls.binary == "rhel8-binary-37"
        assert result.git_hash == "git-hash-37"

    def test_find_release_urls_last_patch_fallback_ignores_versions_newer_than_requested(
        self,
        release_discovery_service,
        release_feed_provider,
    ):
        # 8.0.28 was published after the requested tag (8.0.27), so it must not be selected.
        request_target = RequestTarget(
            request_type=RequestType.MONGO_LAST_PATCH_VERSION, identifier="8.0.27"
        )
        releases_json = {
            "versions": [
                {
                    "version": "8.0.26",
                    "githash": "git-hash-26",
                    "downloads": self._last_patch_downloads("26"),
                },
                {
                    "version": "8.0.28",
                    "githash": "git-hash-28",
                    "downloads": self._last_patch_downloads("28"),
                },
            ]
        }
        release_feed_provider.get_releases.return_value = Releases.from_json(releases_json)

        with patch.object(under_test, "requests") as requests_mock:
            self._mock_reachable_urls(requests_mock, {"rhel8-binary-26", "rhel8-binary-28"})
            result = release_discovery_service.find_release_urls(
                request_target, self._last_patch_download_target()
            )

        assert result.urls.binary == "rhel8-binary-26"
        assert result.git_hash == "git-hash-26"

    def test_find_release_urls_last_patch_no_fallback_available(
        self,
        release_discovery_service,
        release_feed_provider,
    ):
        # Nothing published in the requested series to fall back to.
        request_target = RequestTarget(
            request_type=RequestType.MONGO_LAST_PATCH_VERSION, identifier="8.0.29"
        )
        releases_json = {
            "versions": [
                {
                    "version": "7.0.15",
                    "githash": "git-hash-7015",
                    "downloads": self._last_patch_downloads("7015"),
                },
            ]
        }
        release_feed_provider.get_releases.return_value = Releases.from_json(releases_json)

        with patch.object(under_test, "requests") as requests_mock:
            self._mock_reachable_urls(requests_mock, {"rhel8-binary-7015"})
            result = release_discovery_service.find_release_urls(
                request_target, self._last_patch_download_target()
            )

        assert result is None

    def test_find_release_urls_last_patch_no_reachable_candidate_in_series(
        self,
        release_discovery_service,
        release_feed_provider,
    ):
        # Every published candidate in the series is unreachable.
        request_target = RequestTarget(
            request_type=RequestType.MONGO_LAST_PATCH_VERSION, identifier="8.3.8"
        )
        releases_json = {
            "versions": [
                {
                    "version": "8.3.7",
                    "githash": "git-hash-37",
                    "downloads": self._last_patch_downloads("37"),
                },
                {
                    "version": "8.3.8",
                    "githash": "git-hash-38",
                    "downloads": self._last_patch_downloads("38"),
                },
            ]
        }
        release_feed_provider.get_releases.return_value = Releases.from_json(releases_json)

        with patch.object(under_test, "requests") as requests_mock:
            self._mock_reachable_urls(requests_mock, set())
            result = release_discovery_service.find_release_urls(
                request_target, self._last_patch_download_target()
            )

        assert result is None

    def test_find_release_mongo_patch_version_does_not_fall_back(
        self,
        release_discovery_service,
        release_feed_provider,
    ):
        # Exact request must fail, not substitute an older published patch.
        request_target = RequestTarget(
            request_type=RequestType.MONGO_PATCH_VERSION, identifier="8.0.29"
        )
        releases_json = {
            "versions": [
                {"version": "8.0.28", "githash": "git-hash-28", "downloads": []},
            ]
        }
        release_feed_provider.get_releases.return_value = Releases.from_json(releases_json)

        result = release_discovery_service.find_release(request_target)

        assert result is None

    @pytest.mark.parametrize(
        "versions,expected_result",
        [
            ([], None),
            (["6.3.9-alpha9"], "6.3.9-alpha9"),
            (["6.3.9-alpha10", "6.3.9-alpha9"], "6.3.9-alpha10"),
            (["6.3.9-rc9", "6.3.9-alpha10", "6.3.9-alpha9"], "6.3.9-rc9"),
            (["6.3.9-rc10", "6.3.9-rc9", "6.3.9-alpha10", "6.3.9-alpha9"], "6.3.9-rc10"),
            (["6.3.9", "6.3.9-rc10", "6.3.9-rc9", "6.3.9-alpha10", "6.3.9-alpha9"], "6.3.9"),
            (
                [
                    "6.3.10-alpha9",
                    "6.3.9",
                    "6.3.9-rc10",
                    "6.3.9-rc9",
                    "6.3.9-alpha10",
                    "6.3.9-alpha9",
                ],
                "6.3.10-alpha9",
            ),
        ],
    )
    def test_get_latest_version(self, release_discovery_service, versions, expected_result):
        for _ in range(5):
            shuffle(versions)
            result = release_discovery_service.get_latest_version(versions)
            assert result == expected_result

    @pytest.mark.parametrize(
        "version_1,version_2,expected_result",
        [
            ("6.0.8", "6.0.8", 0),
            ("6.0.8", "6.0.8-rc8", 1),
            ("6.0.8-rc8", "6.0.8", -1),
            ("6.0.8", "6.0.8-rc11", 1),
            ("6.0.8-rc11", "6.0.8", -1),
            ("6.0.8-rc11", "6.0.8-rc8", 1),
            ("6.0.8-rc8", "6.0.8-rc11", -1),
            ("6.0.8", "6.0.8-alpha8", 1),
            ("6.0.8-alpha8", "6.0.8", -1),
            ("6.0.8", "6.0.8-alpha11", 1),
            ("6.0.8-alpha11", "6.0.8", -1),
            ("6.0.8-alpha11", "6.0.8-alpha8", 1),
            ("6.0.8-alpha8", "6.0.8-alpha11", -1),
            ("6.0.8-rc8", "6.0.8-alpha8", 1),
            ("6.0.8-alpha8", "6.0.8-rc8", -1),
            ("6.0.11", "6.0.8", 1),
            ("6.0.8", "6.0.11", -1),
        ],
    )
    def test_compare_versions(
        self, release_discovery_service, version_1, version_2, expected_result
    ):
        result = release_discovery_service.compare_versions(version_1, version_2)
        assert result == expected_result


class TestIsUrlReachable:
    """The feed serves both https:// URLs and native s3:// URIs, and `requests`
    raises InvalidSchema for s3. See DEVPROD-41372."""

    S3_URI = "s3://origin-mongodb-server-atlas/server-atlas/mongodb-linux-aarch64-atlas-amazon2023-9.0.0-rc1018.tgz"
    PUBLIC_S3_URL = "https://mdb-build-public.s3.amazonaws.com/some/artifact.tgz"
    PLAIN_URL = "https://downloads.mongodb.org/linux/mongodb-linux-x86_64-8.0.26.tgz"

    def test_s3_uri_is_probed_with_boto_not_requests(self):
        with (
            patch.object(under_test, "boto3") as boto3_mock,
            patch.object(under_test, "requests") as requests_mock,
        ):
            assert under_test.ReleaseDiscoveryService._is_url_reachable(self.S3_URI) is True

            # The regression: an s3:// URI must not be probed over HTTP.
            requests_mock.head.assert_not_called()
            boto3_mock.client.return_value.head_object.assert_called_once_with(
                Bucket="origin-mongodb-server-atlas",
                Key="server-atlas/mongodb-linux-aarch64-atlas-amazon2023-9.0.0-rc1018.tgz",
            )

    def test_s3_uri_is_probed_with_credentials(self):
        with patch.object(under_test, "boto3") as boto3_mock:
            under_test.ReleaseDiscoveryService._is_url_reachable(self.S3_URI)
            # Atlas artifacts are private, so the probe must be signed.
            boto3_mock.client.assert_called_once_with("s3")

    def test_missing_s3_object_is_not_reachable(self):
        client_error = botocore.exceptions.ClientError(
            {"Error": {"Code": "404", "Message": "Not Found"}}, "HeadObject"
        )
        with patch.object(under_test, "boto3") as boto3_mock:
            boto3_mock.client.return_value.head_object.side_effect = client_error
            assert under_test.ReleaseDiscoveryService._is_url_reachable(self.S3_URI) is False

    def test_public_s3_url_is_probed_unsigned(self):
        with patch.object(under_test, "boto3") as boto3_mock:
            assert under_test.ReleaseDiscoveryService._is_url_reachable(self.PUBLIC_S3_URL) is True
            _, kwargs = boto3_mock.client.call_args
            assert kwargs["config"].signature_version is botocore.UNSIGNED

    def test_https_url_uses_requests_head(self):
        with patch.object(under_test, "requests") as requests_mock:
            requests_mock.head.return_value.status_code = 200
            assert under_test.ReleaseDiscoveryService._is_url_reachable(self.PLAIN_URL) is True
            requests_mock.head.assert_called_once()

    def test_https_url_with_error_status_is_not_reachable(self):
        with patch.object(under_test, "requests") as requests_mock:
            requests_mock.head.return_value.status_code = 403
            assert under_test.ReleaseDiscoveryService._is_url_reachable(self.PLAIN_URL) is False

    def test_unexpected_error_is_reported_as_unreachable(self):
        # An exception here would abort the whole setup request.
        with patch.object(under_test, "requests") as requests_mock:
            requests_mock.head.side_effect = ValueError("no connection adapters found")
            assert under_test.ReleaseDiscoveryService._is_url_reachable(self.PLAIN_URL) is False
