"""Unit tests for setup_repro_env.py."""

from typing import List
from unittest import mock
from unittest.mock import MagicMock

import json
import pytest

import db_contrib_tool.setup_repro_env.setup_repro_env as under_test

from db_contrib_tool.clients.file_service import FileService
from db_contrib_tool.clients.resmoke_proxy import MultiversionConfig, ResmokeProxy
from db_contrib_tool.config import (
    CONTINUOUS_RELEASE_ALIAS,
    LTS_RELEASE_ALIAS,
    LAST_PATCH_RELEASE_ALIAS,
)
from db_contrib_tool.services.evergreen_service import EvergreenService
from db_contrib_tool.setup_repro_env.artifact_discovery_service import ArtifactDiscoveryService
from db_contrib_tool.setup_repro_env.download_service import (
    ArtifactDownloadService,
    DownloadOptions,
)
from db_contrib_tool.setup_repro_env.release_discovery_service import ReleaseDiscoveryService
from db_contrib_tool.setup_repro_env.request_models import (
    DownloadRequest,
    RequestTarget,
    RequestType,
    EvgUrlsInfo,
    ReleaseUrlsInfo,
    ReleaseUrls,
)


@pytest.fixture()
def evergreen_service():
    evergreen_service = MagicMock(spec_set=EvergreenService)
    evergreen_service.query_task_existence.return_value = False
    evergreen_service.query_version_existence.return_value = False
    return evergreen_service


@pytest.fixture()
def resmoke_proxy():
    multiversion_constants = MultiversionConfig(
        last_lts_fcv="255.0",
        last_continuous_fcv="255.255",
        last_patch_version="256.0.1",
    )
    resmoke_proxy = MagicMock(spec_set=ResmokeProxy)
    resmoke_proxy.get_multiversion_constants.return_value = multiversion_constants
    return resmoke_proxy


@pytest.fixture()
def artifact_download_service():
    artifact_download_service = MagicMock(spec_set=ArtifactDownloadService)
    return artifact_download_service


@pytest.fixture()
def artifact_discovery_service():
    artifact_discovery_service = MagicMock(spec_set=ArtifactDiscoveryService)
    return artifact_discovery_service


@pytest.fixture()
def release_discovery_service():
    release_discovery_service = MagicMock(spec_set=ReleaseDiscoveryService)
    return release_discovery_service


@pytest.fixture()
def file_service():
    file_service = MagicMock(spec_set=FileService)
    return file_service


@pytest.fixture()
def setup_repro_service(
    evergreen_service,
    resmoke_proxy,
    artifact_download_service,
    artifact_discovery_service,
    release_discovery_service,
    file_service,
):
    setup_repro_service = under_test.SetupReproOrchestrator(
        evg_service=evergreen_service,
        resmoke_proxy=resmoke_proxy,
        artifact_download_service=artifact_download_service,
        artifact_discovery_service=artifact_discovery_service,
        release_discovery_service=release_discovery_service,
        file_service=file_service,
    )
    return setup_repro_service


class TestInterpretRequest:
    @pytest.mark.parametrize("name", ["master", "v6.0", "v5.3", "v4.4"])
    def test_interpret_request_should_detect_branch_names(
        self, name: str, setup_repro_service: under_test.SetupReproOrchestrator
    ):
        request = setup_repro_service.interpret_discovery_request(name)

        assert request.request_type == RequestType.GIT_BRANCH
        assert request.identifier == name
        assert request.bin_suffix is None

    @pytest.mark.parametrize("name", ["6.0", "5.3", "4.4"])
    def test_interpret_request_should_detect_mongo_release_versions(
        self, name: str, setup_repro_service: under_test.SetupReproOrchestrator
    ):
        request = setup_repro_service.interpret_discovery_request(name)

        assert request.request_type == RequestType.MONGO_RELEASE_VERSION
        assert request.identifier == name
        assert request.bin_suffix is None

    @pytest.mark.parametrize("name", ["4.2.18", "6.0.0-rc4", "6.1.0-alpha"])
    def test_interpret_request_should_detect_mongo_patch_versions(
        self, name: str, setup_repro_service: under_test.SetupReproOrchestrator
    ):
        request = setup_repro_service.interpret_discovery_request(name)

        assert request.request_type == RequestType.MONGO_PATCH_VERSION
        assert request.identifier == name
        assert request.bin_suffix is None

    def test_interpret_request_should_detect_evergreen_tasks(
        self,
        setup_repro_service: under_test.SetupReproOrchestrator,
        evergreen_service: EvergreenService,
    ):
        evergreen_service.query_task_existence.return_value = True
        name = "task_id"

        request = setup_repro_service.interpret_discovery_request(name)

        assert request.request_type == RequestType.EVG_TASK
        assert request.identifier == name
        assert request.bin_suffix is None

    def test_interpret_request_should_detect_evergreen_versions(
        self,
        setup_repro_service: under_test.SetupReproOrchestrator,
        evergreen_service: EvergreenService,
    ):
        evergreen_service.query_version_existence.return_value = True
        name = "version_id"

        request = setup_repro_service.interpret_discovery_request(name)

        assert request.request_type == RequestType.EVG_VERSION
        assert request.identifier == name
        assert request.bin_suffix is None

    @pytest.mark.parametrize(
        "name",
        [
            "abc123",
            "task_id",
            "version_id",
            "05c2482",
            "vvvvv",
            "v.v",
            "vv.v",
        ],
    )
    def test_interpret_request_should_fallback_to_commit_hash(
        self,
        name: str,
        setup_repro_service: under_test.SetupReproOrchestrator,
    ):
        request = setup_repro_service.interpret_discovery_request(name)

        assert request.request_type == RequestType.GIT_COMMIT
        assert request.identifier == name
        assert request.bin_suffix is None

    @pytest.mark.parametrize(
        "name,version,expected_request_type",
        [
            (LTS_RELEASE_ALIAS, "255.0", RequestType.MONGO_RELEASE_VERSION),
            (CONTINUOUS_RELEASE_ALIAS, "255.255", RequestType.MONGO_RELEASE_VERSION),
            (LAST_PATCH_RELEASE_ALIAS, "256.0.1", RequestType.MONGO_LAST_PATCH_VERSION),
        ],
    )
    def test_interpret_request_should_detect_alias_versions(
        self,
        name: str,
        version: str,
        expected_request_type: RequestType,
        setup_repro_service: under_test.SetupReproOrchestrator,
    ):
        request = setup_repro_service.interpret_discovery_request(name)

        assert request.request_type == expected_request_type
        assert request.identifier == version
        assert request.bin_suffix is None

    @pytest.mark.parametrize(
        "name,bin_suffix",
        [
            ("version123=6.0", "6.0"),
            ("version123=weird=suffix", "weird=suffix"),
            (f"version123={LTS_RELEASE_ALIAS}", "255.0"),
            (f"version123={CONTINUOUS_RELEASE_ALIAS}", "255.255"),
            (f"version123={LAST_PATCH_RELEASE_ALIAS}", "256.0"),
        ],
    )
    def test_interpret_request_should_detect_bin_suffix(
        self,
        name: str,
        bin_suffix: str,
        setup_repro_service: under_test.SetupReproOrchestrator,
    ):
        request = setup_repro_service.interpret_discovery_request(name)

        assert request.bin_suffix == bin_suffix

    @pytest.mark.parametrize(
        "name,bin_suffix", [("9.1.0-rc1020=last-patch", "9.1"), ("9.1.0=last-patch", "9.1")]
    )
    def test_interpret_request_should_understand_last_patch_version(
        self, name: str, bin_suffix: str, setup_repro_service: under_test.SetupReproOrchestrator
    ):
        request = setup_repro_service.interpret_discovery_request(name)

        assert request.request_type == RequestType.MONGO_LAST_PATCH_VERSION
        assert request.bin_suffix == bin_suffix


class TestGetReleaseVersion:
    def test_last_lts_should_multiversion_last_lts(
        self, setup_repro_service: under_test.SetupReproOrchestrator
    ):
        version = setup_repro_service._get_release_version(LTS_RELEASE_ALIAS)
        assert version == "255.0"

    def test_last_continuous_should_multiversion_last_continuous(
        self, setup_repro_service: under_test.SetupReproOrchestrator
    ):
        version = setup_repro_service._get_release_version(CONTINUOUS_RELEASE_ALIAS)
        assert version == "255.255"

    def test_last_patch_should_multiversion_last_patch(
        self, setup_repro_service: under_test.SetupReproOrchestrator, resmoke_proxy
    ):
        version = setup_repro_service._get_release_version(LAST_PATCH_RELEASE_ALIAS)
        assert version == "256.0.1"
        resmoke_proxy.enable_last_patch.assert_called_once()


class TestGetBinSuffix:
    @pytest.mark.parametrize(
        "request_target,evg_project_id,bin_suffix",
        [
            (
                RequestTarget(request_type=RequestType.MONGO_RELEASE_VERSION, identifier="6.0"),
                "project123",
                "6.0",
            ),
            (
                RequestTarget(request_type=RequestType.EVG_VERSION, identifier="version123"),
                "mongodb-mongo-v6.0",
                "6.0",
            ),
            (
                RequestTarget(request_type=RequestType.EVG_VERSION, identifier="version123"),
                "mongodb-mongo-master",
                "",
            ),
            (
                RequestTarget(request_type=RequestType.EVG_VERSION, identifier="version123"),
                "mongodb-mongo-master-nightly",
                "",
            ),
            (
                RequestTarget(request_type=RequestType.EVG_VERSION, identifier="version123"),
                "project123",
                "",
            ),
            (
                RequestTarget(
                    request_type=RequestType.EVG_VERSION, identifier="version123", bin_suffix="6.0"
                ),
                "mongodb-mongo-master",
                "6.0",
            ),
            (
                RequestTarget(request_type=RequestType.GIT_BRANCH, identifier="v8.3-staging"),
                "mongodb-mongo-v8.3-staging",
                "8.3",
            ),
            (
                RequestTarget(request_type=RequestType.GIT_BRANCH, identifier="v7.3-staging"),
                "mongodb-mongo-v7.3-staging",
                "7.3",
            ),
        ],
    )
    def test_get_bin_suffix(
        self,
        setup_repro_service: under_test.SetupReproOrchestrator,
        request_target,
        evg_project_id,
        bin_suffix,
    ):
        result = setup_repro_service._get_bin_suffix(request_target, evg_project_id)
        assert result == bin_suffix


class TestVersionsFile:
    @pytest.mark.parametrize(
        "versions",
        [
            ["master"],
            ["v8.0"],
            ["v8.0=my-8.0"],
        ],
    )
    def test_roundtrip_versions_file(
        self,
        versions: List[str],
        setup_repro_service: under_test.SetupReproOrchestrator,
        artifact_discovery_service: ArtifactDiscoveryService,
        tmpdir,
    ):
        versions_file = str(tmpdir.join("versions_file.json"))
        round_tripped_file = str(tmpdir.join("round_tripped.json"))
        setup_repro_service.file_service = FileService()
        setup_repro_service.artifact_download_service.download_and_extract.return_value = ""
        release_urls = ReleaseUrlsInfo(urls=ReleaseUrls(), git_hash="")
        setup_repro_service.release_discovery_service.find_release_urls.return_value = release_urls

        urls = EvgUrlsInfo(
            urls={"Binaries": "binaries.tgz", "Artifacts": "artifacts.tgz"},
            evg_version_id="evg_version_id",
            project_identifier="mongodb-mongo-v8.0",
            evg_build_variant="dummy_variant",
            evg_revision="evg_revision",
            is_patch=False,
        )
        artifact_discovery_service.find_artifacts.return_value = urls
        # When the versions file is used as input, the Evergreen URLs are re-discovered
        # from the recorded version id / build variant since the stored pre-signed URLs
        # expire after 15 minutes.
        artifact_discovery_service.find_artifact_urls_for_version.return_value = urls

        download_options = DownloadOptions(
            download_binaries=False,
            download_symbols=False,
            download_artifacts=False,
            download_python_venv=False,
            install_dir="",
            link_dir="",
            extract_downloads=False,
        )

        setup_repro_params1 = under_test.SetupReproParameters(
            edition="enterprise",
            platform="amazon2023",
            architecture="aarch64",
            variant=None,
            versions=versions,
            ignore_failed_push=True,
            fallback_to_master=False,
            download_options=download_options,
            evg_versions_file=versions_file,
        )

        assert setup_repro_service.execute(setup_repro_params1)

        setup_repro_params2 = under_test.SetupReproParameters(
            edition="enterprise",
            platform="amazon2023",
            architecture="aarch64",
            variant=None,
            versions=[versions_file],
            ignore_failed_push=True,
            fallback_to_master=False,
            download_options=download_options,
            evg_versions_file=round_tripped_file,
        )

        assert setup_repro_service.execute(setup_repro_params2)

        with open(versions_file, "r") as fh:
            versions = json.load(fh)
            print(versions)
        with open(round_tripped_file, "r") as fh:
            round_tripped = json.load(fh)
            print(round_tripped)
        assert versions == round_tripped

    def test_versions_file_input_refreshes_evergreen_urls(
        self,
        setup_repro_service: under_test.SetupReproOrchestrator,
        artifact_discovery_service: ArtifactDiscoveryService,
        tmpdir,
    ):
        versions_file = str(tmpdir.join("versions_file.json"))
        setup_repro_service.file_service = FileService()
        setup_repro_service.artifact_download_service.download_and_extract.return_value = ""

        # A download entry as it would have been written to the versions file, with a stale
        # (expired) pre-signed URL.
        stale_download = DownloadRequest(
            bin_suffix="8.0",
            discovery_request=RequestTarget(
                request_type=RequestType.MONGO_RELEASE_VERSION, identifier="8.0"
            ),
            evg_urls_info=EvgUrlsInfo(
                # Pre-signed URL signed in the past with a 15-minute expiry -> expired.
                urls={
                    "Binaries": "https://s3/expired.tgz?X-Amz-Date=20200101T000000Z"
                    "&X-Amz-Expires=900"
                },
                evg_version_id="evg_version_id",
                project_identifier="mongodb-mongo-v8.0",
                evg_build_variant="dummy_variant",
                evg_revision="evg_revision",
                is_patch=False,
            ),
            release_urls_info=None,
        )
        FileService.append_downloads_to_json_file(versions_file, {stale_download})

        fresh_urls = EvgUrlsInfo(
            urls={"Binaries": "https://s3/fresh.tgz"},
            evg_version_id="evg_version_id",
            project_identifier="mongodb-mongo-v8.0",
            evg_build_variant="dummy_variant",
            evg_revision="evg_revision",
            is_patch=False,
        )
        artifact_discovery_service.find_artifact_urls_for_version.return_value = fresh_urls

        download_options = DownloadOptions(
            download_binaries=False,
            download_symbols=False,
            download_artifacts=False,
            download_python_venv=False,
            install_dir="",
            link_dir="",
            extract_downloads=False,
        )
        setup_repro_params = under_test.SetupReproParameters(
            edition="enterprise",
            platform="amazon2023",
            architecture="aarch64",
            variant=None,
            versions=[versions_file],
            ignore_failed_push=True,
            fallback_to_master=False,
            download_options=download_options,
            evg_versions_file=None,
        )

        assert setup_repro_service.execute(setup_repro_params)

        artifact_discovery_service.find_artifact_urls_for_version.assert_called_once_with(
            "evg_version_id", "dummy_variant", mock.ANY, True
        )
        downloaded_request = (
            setup_repro_service.artifact_download_service.download_and_extract.call_args[0][0]
        )
        assert downloaded_request.get_evergreen_urls() == {"Binaries": "https://s3/fresh.tgz"}

    def test_versions_file_input_keeps_unexpired_urls(
        self,
        setup_repro_service: under_test.SetupReproOrchestrator,
        artifact_discovery_service: ArtifactDiscoveryService,
        tmpdir,
    ):
        versions_file = str(tmpdir.join("versions_file.json"))
        setup_repro_service.file_service = FileService()
        setup_repro_service.artifact_download_service.download_and_extract.return_value = ""

        # Pre-signed URL signed far in the future -> not yet expired, must not be refreshed.
        download = DownloadRequest(
            bin_suffix="8.0",
            discovery_request=RequestTarget(
                request_type=RequestType.MONGO_RELEASE_VERSION, identifier="8.0"
            ),
            evg_urls_info=EvgUrlsInfo(
                urls={
                    "Binaries": "https://s3/valid.tgz?X-Amz-Date=20990101T000000Z"
                    "&X-Amz-Expires=900"
                },
                evg_version_id="evg_version_id",
                project_identifier="mongodb-mongo-v8.0",
                evg_build_variant="dummy_variant",
                evg_revision="evg_revision",
                is_patch=False,
            ),
            release_urls_info=None,
        )
        FileService.append_downloads_to_json_file(versions_file, {download})

        download_options = DownloadOptions(
            download_binaries=False,
            download_symbols=False,
            download_artifacts=False,
            download_python_venv=False,
            install_dir="",
            link_dir="",
            extract_downloads=False,
        )
        setup_repro_params = under_test.SetupReproParameters(
            edition="enterprise",
            platform="amazon2023",
            architecture="aarch64",
            variant=None,
            versions=[versions_file],
            ignore_failed_push=True,
            fallback_to_master=False,
            download_options=download_options,
            evg_versions_file=None,
        )

        assert setup_repro_service.execute(setup_repro_params)

        artifact_discovery_service.find_artifact_urls_for_version.assert_not_called()


class TestEvergreenFallback:
    def test_falls_back_to_release_feed_when_evergreen_discovery_raises(
        self,
        setup_repro_service: under_test.SetupReproOrchestrator,
        artifact_discovery_service: ArtifactDiscoveryService,
        release_discovery_service: ReleaseDiscoveryService,
        artifact_download_service: ArtifactDownloadService,
    ):
        # Regression test: for a MONGO_PATCH_VERSION request the Evergreen path resolves a git
        # tag to a commit, which raises ValueError when the tag cannot be found (e.g. running
        # outside a mongo checkout). execute() must catch that and fall back to the Downloads
        # release feed rather than crashing.
        artifact_discovery_service.find_artifacts.side_effect = ValueError(
            "Could not resolve git tag 'r8.0.0' to a commit."
        )
        release_discovery_service.find_release_urls.return_value = ReleaseUrlsInfo(
            urls=ReleaseUrls(), git_hash="abc123"
        )
        artifact_download_service.download_and_extract.return_value = "/some/dir"

        download_options = DownloadOptions(
            download_binaries=False,
            download_symbols=False,
            download_artifacts=False,
            download_python_venv=False,
            install_dir="",
            link_dir="",
            extract_downloads=False,
        )
        setup_repro_params = under_test.SetupReproParameters(
            edition="enterprise",
            platform="amazon2023",
            architecture="aarch64",
            variant=None,
            versions=["8.0.0"],
            ignore_failed_push=True,
            fallback_to_master=False,
            download_options=download_options,
            evg_versions_file=None,
        )

        assert setup_repro_service.execute(setup_repro_params)
        release_discovery_service.find_release_urls.assert_called_once()
        artifact_download_service.download_and_extract.assert_called_once()
