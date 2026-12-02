"""Unit tests for artifact_discovery_service.py."""

from datetime import datetime, timedelta, timezone
from typing import Dict, Optional
from unittest.mock import MagicMock

import pytest
from evergreen import Version
from requests.exceptions import HTTPError

import db_contrib_tool.setup_repro_env.artifact_discovery_service as under_test
from db_contrib_tool.config import DownloadTarget, SetupReproEnvConfig
from db_contrib_tool.services.evergreen_service import EvergreenService, ArtifactUrls
from db_contrib_tool.services.git_service import GitService
from db_contrib_tool.services.platform_service import PlatformService
from db_contrib_tool.setup_repro_env.request_models import (
    BRANCH_FALLBACK,
    RequestTarget,
    RequestType,
)


@pytest.fixture()
def evg_service():
    evg_service = MagicMock(spec_set=EvergreenService)
    return evg_service


@pytest.fixture()
def platform_service():
    platform_service = MagicMock(spec_set=PlatformService)
    return platform_service


@pytest.fixture()
def setup_repro_config():
    setup_repro_config = MagicMock(spec_set=SetupReproEnvConfig)
    return setup_repro_config


@pytest.fixture()
def git_service():
    git_service = MagicMock(spec_set=GitService)
    return git_service


@pytest.fixture()
def artifact_discovery_service(evg_service, platform_service, setup_repro_config, git_service):
    artifact_discovery_service = under_test.ArtifactDiscoveryService(
        evg_service=evg_service,
        platform_service=platform_service,
        setup_repro_config=setup_repro_config,
        git_service=git_service,
    )
    return artifact_discovery_service


def build_mock_download_target() -> DownloadTarget:
    return DownloadTarget(
        edition="edition",
        platform="platform",
        architecture="architecture",
    )


def build_mock_version(
    project_identifier: Optional[str] = None,
    build_variant_map: Optional[Dict[str, str]] = None,
    revision: Optional[str] = None,
    create_time: Optional[datetime] = None,
    is_patch: Optional[bool] = None,
    errors: Optional[list] = None,
) -> Version:
    if project_identifier is None:
        project_identifier = "mongodb-mongo-master"

    if build_variant_map is None:
        build_variant_map = {}

    if revision is None:
        revision = "abc123-dummy-random-revision"

    if create_time is None:
        create_time = datetime.now(timezone.utc)

    if is_patch is None:
        is_patch = False

    if errors is None:
        errors = []

    mock_version = MagicMock(
        project_identifier=project_identifier,
        build_variants_map=build_variant_map,
        version_id="version_id",
        revision=revision,
        create_time=create_time,
        errors=errors,
    )
    mock_version.is_patch.return_value = is_patch
    return mock_version


def build_mock_urls(urls: Optional[Dict[str, str]] = None):
    mock = MagicMock(spec_set=ArtifactUrls)
    if urls is None:
        mock.urls = {}
    return mock


class TestFindArtifacts:
    def test_version_should_find_artifacts_for_that_version(
        self,
        artifact_discovery_service: under_test.ArtifactDiscoveryService,
        evg_service: EvergreenService,
    ):
        build_variant = "build variant"
        mock_version = build_mock_version(build_variant_map={build_variant: "build_id"})
        evg_service.get_version.return_value = mock_version
        evg_service.get_compile_artifact_urls.return_value = build_mock_urls()
        target = build_mock_download_target()
        request = RequestTarget(
            request_type=RequestType.EVG_VERSION,
            identifier="target_version",
        )

        url_info = artifact_discovery_service.find_artifacts(
            request, build_variant, target, False, False
        )

        assert url_info is not None
        assert url_info.urls == evg_service.get_compile_artifact_urls.return_value.urls
        assert url_info.evg_version_id == mock_version.version_id
        assert url_info.project_identifier == mock_version.project_identifier

        evg_service.get_version.assert_called_with(request.identifier)

    def test_task_should_find_artifacts_for_version_it_belongs_to(
        self,
        artifact_discovery_service: under_test.ArtifactDiscoveryService,
        evg_service: EvergreenService,
        setup_repro_config: SetupReproEnvConfig,
    ):
        build_variant = "build variant"
        mock_version = build_mock_version(build_variant_map={build_variant: "build_id"})
        evg_service.get_version.return_value = mock_version
        evg_service.get_task.return_value = MagicMock(version_id="tasks version")
        evg_service.get_compile_artifact_urls.return_value = build_mock_urls()

        setup_repro_config.get_default_binary_task.return_value = "mock_binary_task"

        target = build_mock_download_target()
        request = RequestTarget(
            request_type=RequestType.EVG_TASK,
            identifier="task_id",
        )

        url_info = artifact_discovery_service.find_artifacts(
            request, build_variant, target, False, False
        )

        assert url_info is not None
        assert url_info.urls == evg_service.get_compile_artifact_urls.return_value.urls
        assert url_info.evg_version_id == mock_version.version_id
        assert url_info.project_identifier == mock_version.project_identifier

        evg_service.get_version.assert_called_with("tasks version")

    def test_task_with_dependency_should_find_binaries_for_version_it_belongs_to(
        self,
        artifact_discovery_service: under_test.ArtifactDiscoveryService,
        evg_service: EvergreenService,
        setup_repro_config: SetupReproEnvConfig,
    ):
        build_variant = "build variant"
        mock_binary_task_id = "mock_binary_task_id"
        mock_version = build_mock_version(build_variant_map={build_variant: "build_id"})
        evg_service.get_version.return_value = mock_version
        evg_service.get_task.return_value = MagicMock(
            version_id="tasks version", depends_on=[{"id": mock_binary_task_id}]
        )
        evg_service.get_compile_artifact_urls.return_value = build_mock_urls()

        setup_repro_config.get_default_binary_task.return_value = "mock_binary_task"

        target = build_mock_download_target()
        request = RequestTarget(
            request_type=RequestType.EVG_TASK,
            identifier="task_id",
        )

        artifact_discovery_service.find_artifacts(request, build_variant, target, False, False)

        evg_service.get_task.assert_any_call(mock_binary_task_id)

    def test_git_branch_should_scan_for_latest(
        self,
        artifact_discovery_service: under_test.ArtifactDiscoveryService,
        evg_service: EvergreenService,
    ):
        build_variant = "build variant"
        mock_version = build_mock_version(build_variant_map={build_variant: "build_id"})
        evg_service.get_version.return_value = mock_version
        target = build_mock_download_target()
        found_urls = build_mock_urls()
        n_results = 4
        evg_service.get_version_iterator.return_value = [
            build_mock_version() for _ in range(n_results)
        ]
        evg_service.get_compile_artifact_urls.side_effect = [None for _ in range(n_results - 1)] + [
            found_urls
        ]
        request = RequestTarget(
            request_type=RequestType.GIT_BRANCH,
            identifier="v6.0",
        )

        url_info = artifact_discovery_service.find_artifacts(
            request, build_variant, target, False, False
        )

        assert url_info is not None
        assert url_info.urls == found_urls.urls
        assert url_info.evg_version_id == mock_version.version_id
        assert url_info.project_identifier == mock_version.project_identifier

        evg_service.get_version_iterator.assert_called_with("mongodb-mongo-v6.0")

    def test_mongo_release_version_should_scan_for_latest(
        self,
        artifact_discovery_service: under_test.ArtifactDiscoveryService,
        evg_service: EvergreenService,
    ):
        build_variant = "build variant"
        mock_version = build_mock_version(build_variant_map={build_variant: "build_id"})
        evg_service.get_version.return_value = mock_version
        target = build_mock_download_target()
        found_urls = build_mock_urls()
        n_results = 4
        evg_service.get_version_iterator.return_value = [
            build_mock_version() for _ in range(n_results)
        ]
        evg_service.get_compile_artifact_urls.side_effect = [None for _ in range(n_results - 1)] + [
            found_urls
        ]
        request = RequestTarget(
            request_type=RequestType.MONGO_RELEASE_VERSION,
            identifier="5.3",
        )

        url_info = artifact_discovery_service.find_artifacts(
            request, build_variant, target, False, False
        )

        assert url_info is not None
        assert url_info.urls == found_urls.urls
        assert url_info.evg_version_id == mock_version.version_id
        assert url_info.project_identifier == mock_version.project_identifier

        evg_service.get_version_iterator.assert_called_with("mongodb-mongo-v5.3")

    def test_mongo_release_version_should_scan_staging_project_when_preferred(
        self,
        artifact_discovery_service: under_test.ArtifactDiscoveryService,
        evg_service: EvergreenService,
    ):
        build_variant = "build variant"
        mock_version = build_mock_version(build_variant_map={build_variant: "build_id"})
        evg_service.get_version.return_value = mock_version
        target = build_mock_download_target()
        found_urls = build_mock_urls()
        n_results = 4
        evg_service.get_version_iterator.return_value = [
            build_mock_version() for _ in range(n_results)
        ]
        evg_service.get_compile_artifact_urls.side_effect = [None for _ in range(n_results - 1)] + [
            found_urls
        ]
        request = RequestTarget(
            request_type=RequestType.MONGO_RELEASE_VERSION,
            identifier="5.3",
        )

        url_info = artifact_discovery_service.find_artifacts(
            request, build_variant, target, False, False, prefer_staging=True
        )

        assert url_info is not None
        evg_service.get_version_iterator.assert_called_with("mongodb-mongo-v5.3-staging")

    def test_mongo_release_version_falls_back_when_staging_project_missing(
        self,
        artifact_discovery_service: under_test.ArtifactDiscoveryService,
        evg_service: EvergreenService,
    ):
        # The series has no '-staging' project at all (e.g. an older series that never had
        # one). Evergreen 404s for that project; this must fall back to the regular project
        # rather than propagating the error.
        build_variant = "build variant"
        mock_version = build_mock_version(build_variant_map={build_variant: "build_id"})
        evg_service.get_version.return_value = mock_version
        target = build_mock_download_target()
        found_urls = build_mock_urls()
        not_found = HTTPError(response=MagicMock(status_code=404))

        def fake_get_version_iterator(project):
            if project == "mongodb-mongo-v7.3-staging":
                raise not_found
            return [mock_version]

        evg_service.get_version_iterator.side_effect = fake_get_version_iterator
        evg_service.get_compile_artifact_urls.return_value = found_urls
        request = RequestTarget(
            request_type=RequestType.MONGO_RELEASE_VERSION,
            identifier="7.3",
        )

        url_info = artifact_discovery_service.find_artifacts(
            request, build_variant, target, False, False, prefer_staging=True
        )

        assert url_info is not None
        assert url_info.urls == found_urls.urls
        evg_service.get_version_iterator.assert_any_call("mongodb-mongo-v7.3-staging")
        evg_service.get_version_iterator.assert_any_call("mongodb-mongo-v7.3")

    def test_unknown_mongo_release_version_should_raise_an_exception(
        self,
        artifact_discovery_service: under_test.ArtifactDiscoveryService,
        evg_service: EvergreenService,
    ):
        build_variant = "build variant"
        mock_version = build_mock_version(build_variant_map={build_variant: "build_id"})
        evg_service.get_version.return_value = mock_version
        target = build_mock_download_target()
        found_urls = build_mock_urls()
        n_results = 4
        evg_service.get_version_iterator.side_effect = [
            HTTPError(response=MagicMock(status_code=404)),
            None,
        ]
        evg_service.get_version_iterator.return_value = [
            build_mock_version() for _ in range(n_results)
        ]
        evg_service.get_compile_artifact_urls.side_effect = [None for _ in range(n_results - 1)] + [
            found_urls
        ]
        request = RequestTarget(
            request_type=RequestType.MONGO_RELEASE_VERSION,
            identifier="5.3",
        )

        with pytest.raises(HTTPError):
            artifact_discovery_service.find_artifacts(request, build_variant, target, False, False)

    def test_unknown_mongo_release_version_should_be_able_to_fallback_to_master(
        self,
        artifact_discovery_service: under_test.ArtifactDiscoveryService,
        evg_service: EvergreenService,
    ):
        build_variant = "build variant"
        mock_version = build_mock_version(build_variant_map={build_variant: "build_id"})
        evg_service.get_version.return_value = mock_version
        target = build_mock_download_target()
        found_urls = build_mock_urls()
        evg_service.get_version_iterator.side_effect = [
            HTTPError(response=MagicMock(status_code=404)),
            [mock_version],
        ]
        evg_service.get_compile_artifact_urls.return_value = found_urls
        request = RequestTarget(
            request_type=RequestType.MONGO_RELEASE_VERSION,
            identifier="6.1",
        )

        url_info = artifact_discovery_service.find_artifacts(
            request, build_variant, target, False, True
        )

        assert url_info is not None
        assert url_info.urls == found_urls.urls
        assert url_info.evg_version_id == mock_version.version_id
        assert url_info.project_identifier == mock_version.project_identifier

        evg_service.get_version_iterator.assert_called_with(f"mongodb-mongo-{BRANCH_FALLBACK}")

    def test_mongo_release_version_without_artifacts_should_be_able_to_fallback_to_master(
        self,
        artifact_discovery_service: under_test.ArtifactDiscoveryService,
        evg_service: EvergreenService,
        git_service: GitService,
    ):
        build_variant = "build variant"
        revision = "abc123-some-specific-revision"
        mock_version = build_mock_version(build_variant_map={build_variant: "build_id"})
        mock_version_fallback_branch = build_mock_version(
            build_variant_map={build_variant: "build_id"},
            revision=revision,
        )
        evg_service.get_version.side_effect = [mock_version, mock_version_fallback_branch]
        target = build_mock_download_target()
        found_urls = build_mock_urls()
        evg_service.get_version_iterator.side_effect = [
            [mock_version],
            [mock_version_fallback_branch],
        ]
        evg_service.get_compile_artifact_urls.side_effect = [None, found_urls]
        git_service.get_merge_base_commit.return_value = revision
        request = RequestTarget(
            request_type=RequestType.MONGO_RELEASE_VERSION,
            identifier="6.1",
        )

        url_info = artifact_discovery_service.find_artifacts(
            request, build_variant, target, False, True
        )

        assert url_info is not None
        assert url_info.urls == found_urls.urls
        assert url_info.evg_version_id == mock_version.version_id
        assert url_info.project_identifier == mock_version.project_identifier

        evg_service.get_version_iterator.assert_called_with(f"mongodb-mongo-{BRANCH_FALLBACK}")

    def test_commit_should_find_artifacts_for_version_it_belongs_to(
        self,
        artifact_discovery_service: under_test.ArtifactDiscoveryService,
        evg_service: EvergreenService,
    ):
        commit_id = "abc123"
        build_variant = "build variant"
        target_index = 3
        mock_version = build_mock_version(build_variant_map={build_variant: "build_id"})
        evg_service.get_version.return_value = mock_version
        evg_service.get_task.return_value = MagicMock(version_id="tasks version")
        evg_service.get_mongo_projects_prioritized.return_value = [f"project_{i}" for i in range(5)]
        evg_service.query_version_existence.side_effect = [i == target_index for i in range(5)]
        evg_service.get_compile_artifact_urls.return_value = build_mock_urls()
        target = build_mock_download_target()
        request = RequestTarget(
            request_type=RequestType.GIT_COMMIT,
            identifier=commit_id,
        )

        url_info = artifact_discovery_service.find_artifacts(
            request, build_variant, target, False, False
        )

        assert url_info is not None
        assert url_info.urls == evg_service.get_compile_artifact_urls.return_value.urls
        assert url_info.evg_version_id == mock_version.version_id
        assert url_info.project_identifier == mock_version.project_identifier

        evg_service.get_version.assert_called_with(f"project_{target_index}_{commit_id}")

    @pytest.mark.parametrize(
        "request_type",
        [RequestType.MONGO_PATCH_VERSION, RequestType.MONGO_LAST_PATCH_VERSION],
    )
    def test_mongo_patch_version_should_find_artifacts_for_version_it_belongs_to(
        self,
        request_type: RequestType,
        artifact_discovery_service: under_test.ArtifactDiscoveryService,
        evg_service: EvergreenService,
        git_service: GitService,
    ):
        mongo_patch_version = "4.2.18"
        commit_id = "abc123"
        build_variant = "build variant"
        target_index = 3
        mock_version = build_mock_version(build_variant_map={build_variant: "build_id"})
        git_service.get_commit_from_tag.return_value = commit_id
        evg_service.get_version.return_value = mock_version
        evg_service.get_mongo_projects_prioritized.return_value = [f"project_{i}" for i in range(5)]
        evg_service.query_version_existence.side_effect = [i == target_index for i in range(5)]
        evg_service.get_compile_artifact_urls.return_value = build_mock_urls()
        target = build_mock_download_target()
        request = RequestTarget(
            request_type=request_type,
            identifier=mongo_patch_version,
        )

        url_info = artifact_discovery_service.find_artifacts(
            request, build_variant, target, False, False
        )

        assert url_info is not None
        assert url_info.urls == evg_service.get_compile_artifact_urls.return_value.urls
        assert url_info.evg_version_id == mock_version.version_id
        assert url_info.project_identifier == mock_version.project_identifier

        git_service.get_commit_from_tag.assert_called_with(f"r{mongo_patch_version}")
        evg_service.get_version.assert_called_with(f"project_{target_index}_{commit_id}")


class TestFindArtifactUrlsForVersion:
    def test_missing_version_should_return_none(
        self,
        artifact_discovery_service: under_test.ArtifactDiscoveryService,
        evg_service: EvergreenService,
    ):
        evg_service.get_version.return_value = None
        target = build_mock_download_target()

        url_info = artifact_discovery_service.find_artifact_urls_for_version(
            "my version", None, target, False
        )

        assert url_info is None

    def test_if_no_bv_specified_it_should_be_inferred(
        self,
        artifact_discovery_service: under_test.ArtifactDiscoveryService,
        evg_service: EvergreenService,
        setup_repro_config: SetupReproEnvConfig,
    ):
        expected_build_variant = "inferred build variant"
        mock_version = build_mock_version(build_variant_map={expected_build_variant: "build_id"})
        evg_service.get_version.return_value = mock_version
        evg_service.get_compile_artifact_urls.return_value = build_mock_urls()
        target = build_mock_download_target()
        setup_repro_config.find_matching_build_variant.return_value = expected_build_variant

        url_info = artifact_discovery_service.find_artifact_urls_for_version(
            "my version", None, target, False
        )

        assert url_info is not None
        assert url_info.urls == evg_service.get_compile_artifact_urls.return_value.urls
        assert url_info.evg_version_id == mock_version.version_id
        assert url_info.project_identifier == mock_version.project_identifier

    def test_missing_inferred_bv_should_raise_an_exception(
        self,
        artifact_discovery_service: under_test.ArtifactDiscoveryService,
        evg_service: EvergreenService,
        setup_repro_config: SetupReproEnvConfig,
    ):
        expected_build_variant = "inferred build variant"
        mock_version = build_mock_version(build_variant_map={expected_build_variant: "build_id"})
        evg_service.get_version.return_value = mock_version
        target = build_mock_download_target()
        setup_repro_config.find_matching_build_variant.return_value = None

        with pytest.raises(under_test.MissingBuildVariantError):
            artifact_discovery_service.find_artifact_urls_for_version(
                "my version", None, target, False
            )

    def test_if_bv_specified_it_should_be_used(
        self,
        artifact_discovery_service: under_test.ArtifactDiscoveryService,
        evg_service: EvergreenService,
    ):
        expected_build_variant = "none inferred build variant"
        mock_version = build_mock_version(build_variant_map={expected_build_variant: "build_id"})
        evg_service.get_version.return_value = mock_version
        evg_service.get_compile_artifact_urls.return_value = build_mock_urls()
        target = build_mock_download_target()

        url_info = artifact_discovery_service.find_artifact_urls_for_version(
            "my version", expected_build_variant, target, False
        )

        assert url_info is not None
        assert url_info.urls == evg_service.get_compile_artifact_urls.return_value.urls
        assert url_info.evg_version_id == mock_version.version_id
        assert url_info.project_identifier == mock_version.project_identifier

    def test_a_missing_bv_should_generate_an_exception(
        self,
        artifact_discovery_service: under_test.ArtifactDiscoveryService,
        evg_service: EvergreenService,
    ):
        build_variant = "non-existing build variant"
        mock_version = build_mock_version(build_variant_map={})
        evg_service.get_version.return_value = mock_version
        target = build_mock_download_target()

        with pytest.raises(under_test.MissingBuildVariantError):
            artifact_discovery_service.find_artifact_urls_for_version(
                "my version", build_variant, target, False
            )

    def test_should_return_none_when_artifacts_are_not_found(
        self,
        artifact_discovery_service: under_test.ArtifactDiscoveryService,
        evg_service: EvergreenService,
    ):
        build_variant = "build variant"
        mock_version = build_mock_version(build_variant_map={build_variant: "build id"})
        evg_service.get_version.return_value = mock_version
        target = build_mock_download_target()
        evg_service.get_compile_artifact_urls.return_value = None

        result = artifact_discovery_service.find_artifact_urls_for_version(
            "my version", build_variant, target, False
        )

        assert result is None

    def test_version_with_errors_should_return_none(
        self,
        artifact_discovery_service: under_test.ArtifactDiscoveryService,
        evg_service: EvergreenService,
    ):
        build_variant = "build variant"
        mock_version = build_mock_version(
            build_variant_map={build_variant: "build_id"},
            errors=["some waterfall error"],
        )
        evg_service.get_version.return_value = mock_version
        target = build_mock_download_target()

        result = artifact_discovery_service.find_artifact_urls_for_version(
            "my version", build_variant, target, False
        )

        assert result is None

    def test_should_raise_evergreen_version_is_too_old_exception(
        self,
        artifact_discovery_service: under_test.ArtifactDiscoveryService,
        evg_service: EvergreenService,
    ):
        build_variant = "build variant"
        mock_version = build_mock_version(
            create_time=datetime.now(timezone.utc)
            - timedelta(days=under_test.EVERGREEN_LOOKBACK_LIMIT_DAYS)
            - timedelta(days=10)
        )
        evg_service.get_version.return_value = mock_version
        target = build_mock_download_target()

        with pytest.raises(under_test.EvergreenVersionIsTooOld):
            artifact_discovery_service.find_artifact_urls_for_version(
                "my version", build_variant, target, False
            )


class TestScanForArtifactUrls:
    def test_scan_should_search_until_urls_are_found(
        self,
        artifact_discovery_service: under_test.ArtifactDiscoveryService,
        evg_service: EvergreenService,
    ):
        build_variant = "build variant"
        mock_version = build_mock_version(build_variant_map={build_variant: "build_id"})
        evg_service.get_version.return_value = mock_version
        target = build_mock_download_target()
        found_urls = build_mock_urls()
        n_results = 4
        evg_service.get_version_iterator.return_value = [
            build_mock_version() for _ in range(n_results)
        ]
        evg_service.get_compile_artifact_urls.side_effect = [None for _ in range(n_results - 1)] + [
            found_urls
        ]

        url_info = artifact_discovery_service.scan_for_artifact_urls(
            "mongodb-mongo-master", build_variant, target, False
        )

        assert url_info is not None
        assert url_info.urls == found_urls.urls
        assert url_info.evg_version_id == mock_version.version_id
        assert url_info.project_identifier == mock_version.project_identifier

        assert evg_service.get_compile_artifact_urls.call_count == 4

    def test_scan_should_return_none_if_nothing_is_found(
        self,
        artifact_discovery_service: under_test.ArtifactDiscoveryService,
        evg_service: EvergreenService,
    ):
        build_variant = "build variant"
        mock_version = build_mock_version(build_variant_map={build_variant: "build_id"})
        evg_service.get_version.return_value = mock_version
        target = build_mock_download_target()
        n_results = 4
        evg_service.get_version_iterator.return_value = [
            build_mock_version() for _ in range(n_results)
        ]
        evg_service.get_compile_artifact_urls.side_effect = [None for _ in range(n_results)]

        url_info = artifact_discovery_service.scan_for_artifact_urls(
            "mongodb-mongo-master", build_variant, target, False
        )

        assert url_info is None
        assert evg_service.get_compile_artifact_urls.call_count == 4


class TestInferBuildVariant:
    def test_infer_should_skip_if_version_cannot_be_determined(
        self,
        artifact_discovery_service: under_test.ArtifactDiscoveryService,
    ):
        # Projects whose name can't be mapped to a mongo version (e.g. a side
        # project like "mongodb-mongo-dsc-release-5") should be treated the same
        # as any other candidate that doesn't pan out, so the caller's search loop
        # can move on to the next project instead of crashing outright.
        mock_version = MagicMock(project_identifier="some-unknown-project")
        download_target = DownloadTarget(
            edition="edition",
            platform="platform",
            architecture="architecture",
        )

        with pytest.raises(under_test.MissingBuildVariantError):
            artifact_discovery_service.infer_build_variant(mock_version, download_target)

    def test_infer_should_infer_platform_if_it_is_missing(
        self,
        artifact_discovery_service: under_test.ArtifactDiscoveryService,
        setup_repro_config: SetupReproEnvConfig,
        platform_service: PlatformService,
    ):
        expected_build_variant = "my build variant"
        expected_platform = "my platform"
        mock_version = build_mock_version(project_identifier="mongodb-mongo-v5.3")
        download_target = DownloadTarget(
            edition="edition",
            platform=None,
            architecture="architecture",
        )
        setup_repro_config.find_matching_build_variant.return_value = expected_build_variant
        platform_service.infer_platform.return_value = expected_platform

        build_variant = artifact_discovery_service.infer_build_variant(
            mock_version, download_target
        )

        assert build_variant == expected_build_variant
        expected_download_target = DownloadTarget(
            edition="edition",
            platform=expected_platform,
            architecture="architecture",
        )
        setup_repro_config.find_matching_build_variant.assert_called_with(
            expected_download_target, "5.3"
        )

    def test_infer_should_search_for_build_variant(
        self,
        artifact_discovery_service: under_test.ArtifactDiscoveryService,
        setup_repro_config: SetupReproEnvConfig,
    ):
        expected_build_variant = "my build variant"
        mock_version = build_mock_version(project_identifier="mongodb-mongo-v5.3")
        download_target = DownloadTarget(
            edition="edition",
            platform="platform",
            architecture="architecture",
        )
        setup_repro_config.find_matching_build_variant.return_value = expected_build_variant

        build_variant = artifact_discovery_service.infer_build_variant(
            mock_version, download_target
        )

        assert build_variant == expected_build_variant
        setup_repro_config.find_matching_build_variant.assert_called_with(download_target, "5.3")

    def test_infer_should_extract_version_from_staging_branch(
        self,
        artifact_discovery_service: under_test.ArtifactDiscoveryService,
        setup_repro_config: SetupReproEnvConfig,
    ):
        """Test that staging branches like v8.0-staging correctly extract version 8.0."""
        expected_build_variant = "my build variant"
        mock_version = build_mock_version(project_identifier="mongodb-mongo-v8.0-staging")
        download_target = DownloadTarget(
            edition="edition",
            platform="platform",
            architecture="architecture",
        )
        setup_repro_config.find_matching_build_variant.return_value = expected_build_variant

        build_variant = artifact_discovery_service.infer_build_variant(
            mock_version, download_target
        )

        assert build_variant == expected_build_variant
        # Verify that "8.0" is extracted from "mongodb-mongo-v8.0-staging"
        setup_repro_config.find_matching_build_variant.assert_called_with(download_target, "8.0")


class TestGetDownloadTarget:
    def test_full_download_target_should_be_returned(
        self,
        artifact_discovery_service: under_test.ArtifactDiscoveryService,
    ):
        mongo_version = "5.3"
        original_download_target = DownloadTarget(
            edition="edition",
            platform="platform",
            architecture="architecture",
        )

        download_target = artifact_discovery_service.get_download_target(
            mongo_version, original_download_target
        )

        assert download_target == original_download_target

    def test_download_target_should_infer_platform_if_not_provided(
        self,
        artifact_discovery_service: under_test.ArtifactDiscoveryService,
        platform_service: PlatformService,
    ):
        mongo_version = "5.3"
        expected_platform = "inferred_platform"
        platform_service.infer_platform.return_value = expected_platform
        original_download_target = DownloadTarget(
            edition="edition",
            platform=None,
            architecture="architecture",
        )

        download_target = artifact_discovery_service.get_download_target(
            mongo_version, original_download_target
        )

        assert download_target.edition == original_download_target.edition
        assert download_target.architecture == original_download_target.architecture
        assert download_target.platform == expected_platform


class TestProjectToVersion:
    @pytest.mark.parametrize(
        "project_id,expected_result",
        [
            ("mongodb-mongo-master", "master"),
            ("mongodb-mongo-master-nightly", "master-nightly"),
            ("mongodb-mongo-v6.0", "6.0"),
            ("mongodb-mongo-v5.3", "5.3"),
            ("mongodb-mongo-v4.0", "4.0"),
            ("mongodb-mongo-v8.0-staging", "8.0"),
            ("mongodb-mongo-v7.3-staging", "7.3"),
            ("some-other-project", None),
            ("mongodb-mongo-unknown", None),
        ],
    )
    def test_version_projects_should_return_version_for_project(
        self,
        project_id: str,
        expected_result: Optional[str],
        artifact_discovery_service: under_test.ArtifactDiscoveryService,
    ):
        result = artifact_discovery_service.project_to_version(project_id)

        assert result == expected_result


class TestFindArtifactUrlsForCommit:
    def test_find_for_commit_raises_error_if_no_versions_found(
        self,
        artifact_discovery_service: under_test.ArtifactDiscoveryService,
        evg_service: EvergreenService,
    ):
        target = build_mock_download_target()
        evg_service.query_version_existence.return_value = False

        with pytest.raises(ValueError):
            artifact_discovery_service.find_artifact_urls_for_commit("commit", None, target, False)

    def test_find_for_commit_should_return_urls(
        self,
        artifact_discovery_service: under_test.ArtifactDiscoveryService,
        evg_service: EvergreenService,
    ):
        project = "project"
        build_variant = "build variant"
        evg_service.get_mongo_projects_prioritized.return_value = project
        evg_service.query_version_existence.return_value = True
        mock_version = build_mock_version(
            project_identifier=project,
            build_variant_map={build_variant: "build_id"},
        )
        evg_service.get_version.return_value = mock_version
        evg_service.get_compile_artifact_urls.return_value = build_mock_urls()
        target = build_mock_download_target()

        url_info = artifact_discovery_service.find_artifact_urls_for_commit(
            "commit", build_variant, target, False
        )

        assert url_info is not None
        assert url_info.urls == evg_service.get_compile_artifact_urls.return_value.urls
        assert url_info.evg_version_id == mock_version.version_id
        assert url_info.project_identifier == mock_version.project_identifier

    def test_find_for_commit_should_return_urls_from_second_project(
        self,
        artifact_discovery_service: under_test.ArtifactDiscoveryService,
        evg_service: EvergreenService,
    ):
        project_1 = "mongodb-mongo-master"
        project_2 = "mongodb-mongo-master-nightly"
        build_variant = "build variant"
        evg_service.get_mongo_projects_prioritized.return_value = [project_1, project_2]
        evg_service.query_version_existence.return_value = True
        mock_version_1 = build_mock_version(project_identifier=project_1, build_variant_map={})
        mock_version_2 = build_mock_version(
            project_identifier=project_2,
            build_variant_map={build_variant: "build_id"},
        )
        evg_service.get_version.side_effect = [mock_version_1, mock_version_2]
        evg_service.get_compile_artifact_urls.return_value = build_mock_urls()
        target = build_mock_download_target()

        url_info = artifact_discovery_service.find_artifact_urls_for_commit(
            "commit", build_variant, target, False
        )

        assert url_info is not None
        assert url_info.urls == evg_service.get_compile_artifact_urls.return_value.urls
        assert url_info.evg_version_id == mock_version_2.version_id
        assert url_info.project_identifier == mock_version_2.project_identifier

    def test_find_for_commit_should_return_none(
        self,
        artifact_discovery_service: under_test.ArtifactDiscoveryService,
        evg_service: EvergreenService,
    ):
        evg_service.get_mongo_projects_prioritized.return_value = ["project_1", "project_2"]
        evg_service.query_version_existence.return_value = True
        mock_version = build_mock_version(build_variant_map={})
        evg_service.get_version.return_value = mock_version
        target = build_mock_download_target()

        result = artifact_discovery_service.find_artifact_urls_for_commit(
            "commit", None, target, False
        )
        assert result is None


class TestFindFallbackProject:
    @pytest.mark.parametrize(
        "search_project,expected_project",
        [
            ("mongodb-mongo-master", "mongodb-mongo-master-nightly"),
            ("mongodb-mongo-master-nightly", "mongodb-mongo-master"),
        ],
    )
    def test_fallback_project_should_return_different_project(
        self, search_project, expected_project
    ):
        project = under_test.find_fallback_project(search_project)

        assert project == expected_project
