"""Unit tests for evergreen_service.py."""

from typing import Dict, List, Optional
from unittest.mock import MagicMock

import pytest
from evergreen import Build, EvergreenApi, Task, Version, Project
from requests import HTTPError

import db_contrib_tool.services.evergreen_service as under_test
from db_contrib_tool.config import SetupReproEnvConfig, Tasks


@pytest.fixture()
def evg_api():
    evg_api = MagicMock(spec_set=EvergreenApi)
    return evg_api


@pytest.fixture()
def evergreen_service(evg_api):
    setup_repo_config = SetupReproEnvConfig(
        evergreen_tasks=[
            Tasks(
                projects={"default"},
                binary={"binary_task"},
                symbols={"symbol_task"},
                push={"push_task"},
            )
        ],
        evergreen_buildvariants=[],
        default_binary_task="",
    )
    evergreen_service = under_test.EvergreenService(
        evg_api=evg_api, setup_repro_config=setup_repo_config
    )
    return evergreen_service


def build_mock_artifact(name: str, url: str):
    mock_artifact = MagicMock(url=url)
    mock_artifact.name = name
    return mock_artifact


def build_mock_task(
    display_name: str, is_success: bool = True, artifacts: Optional[Dict[str, str]] = None
) -> Task:
    mock_task = MagicMock(display_name=display_name)
    mock_task.is_success.return_value = is_success
    if artifacts is None:
        artifacts = {}
    mock_task.artifacts = [build_mock_artifact(name, url) for name, url in artifacts.items()]

    return mock_task


def build_mock_version(
    version_id: Optional[str] = None, build_variants_map: Optional[Dict] = None
) -> Version:
    if version_id is None:
        version_id = "my_version_id"

    if build_variants_map is None:
        build_variants_map = {}

    mock_version = MagicMock(version_id=version_id, build_variants_map=build_variants_map)
    return mock_version


def build_mock_build(task_list: Optional[List[Task]] = None) -> Build:
    if task_list is None:
        task_list = []

    mock_build = MagicMock()
    mock_build.get_tasks.return_value = task_list
    return mock_build


def build_mock_project(identifier: str) -> Project:
    return MagicMock(identifier=identifier, enabled=True)


class TestRequiredTasks:
    @pytest.mark.parametrize(
        "binary_set,symbols_set,push_set,require_push",
        [
            ({"binary"}, {"symbols"}, {"push"}, False),
            ({"binary"}, {"task_name_3"}, {"push"}, False),
            ({"binary"}, {"symbols"}, {"task_name_7"}, False),
            ({"binary"}, {"task_name_0"}, {"task_name_7"}, False),
            ({"binary"}, {"symbols"}, {"push"}, True),
            ({"task_name_1"}, {"symbols"}, {"push"}, True),
            ({"binary"}, {"task_name_3"}, {"push"}, True),
            ({"task_name_2"}, {"task_name_3"}, {"push"}, True),
            ({"binary"}, {"symbols"}, {"task_name_7"}, True),
            ({"binary"}, {"task_name_0"}, {"task_name_7"}, True),
        ],
    )
    def test_from_task_list_should_fail_if_required_tasks_not_found(
        self, binary_set, symbols_set, push_set, require_push
    ):
        task_list = [build_mock_task(f"task_name_{i}") for i in range(20)]
        targeted_tasks = Tasks(
            projects={"default"},
            binary=binary_set,
            symbols=symbols_set,
            push=push_set,
        )

        required_tasks = under_test.RequiredTasks.from_task_list(
            task_list, targeted_tasks, require_push
        )

        assert required_tasks is None

    @pytest.mark.parametrize(
        "binary_set,symbols_set,push_set,require_push",
        [
            ({"task_name_1"}, {"task_name_7"}, {"push"}, False),
            ({"task_name_1"}, {"task_name_7"}, {"task_name_13"}, True),
        ],
    )
    def test_from_task_list_should_succeed_if_required_tasks_found(
        self, binary_set, symbols_set, push_set, require_push
    ):
        task_list = [build_mock_task(f"task_name_{i}") for i in range(20)]
        targeted_tasks = Tasks(
            projects={"default"},
            binary=binary_set,
            symbols=symbols_set,
            push=push_set,
        )

        required_tasks = under_test.RequiredTasks.from_task_list(
            task_list, targeted_tasks, require_push
        )

        assert required_tasks is not None

    def test_get_artifact_urls_should_return_none_for_unsuccessful_binary(self):
        required_tasks = under_test.RequiredTasks(
            binary_task=build_mock_task("binary_task", is_success=False),
            symbols_task=build_mock_task("symbols_task"),
            push_task=None,
        )

        assert required_tasks.get_artifact_urls() is None

    def test_get_artifact_urls_should_return_none_for_unsuccessful_push(self):
        required_tasks = under_test.RequiredTasks(
            binary_task=build_mock_task("binary_task"),
            symbols_task=build_mock_task("symbols_task"),
            push_task=build_mock_task("push_task", is_success=False),
        )

        assert required_tasks.get_artifact_urls() is None

    @pytest.mark.parametrize(
        "push_task",
        [
            (build_mock_task("push_task")),
            (None),
        ],
    )
    def test_get_artifact_urls_should_return_artifacts_if_binary_is_successful(self, push_task):
        binary_artifacts = {f"name_{i}": f"url_{i}" for i in range(7)}
        required_tasks = under_test.RequiredTasks(
            binary_task=build_mock_task("binary_task", artifacts=binary_artifacts),
            symbols_task=build_mock_task("symbols_task", is_success=False),
            push_task=push_task,
        )

        artifacts = required_tasks.get_artifact_urls()

        assert artifacts is not None
        assert artifacts.urls == binary_artifacts
        assert artifacts.project_identifier == required_tasks.binary_task.project_identifier

    @pytest.mark.parametrize(
        "push_task",
        [
            (build_mock_task("push_task")),
            (None),
        ],
    )
    def test_get_artifact_urls_should_return_symbolizer_urls_if_they_exist(self, push_task):
        binary_artifacts = {f"name_{i}": f"url_{i}" for i in range(7)}
        symbolize_artifacts = {f"sym_name_{i}": f"sym_url_{i}" for i in range(3)}
        required_tasks = under_test.RequiredTasks(
            binary_task=build_mock_task("binary_task", artifacts=binary_artifacts),
            symbols_task=build_mock_task("symbols_task", artifacts=symbolize_artifacts),
            push_task=push_task,
        )

        artifacts = required_tasks.get_artifact_urls()

        assert artifacts is not None
        for name, url in binary_artifacts.items():
            assert artifacts.urls[name] == url
        for name, url in symbolize_artifacts.items():
            assert artifacts.urls[name] == url
        assert artifacts.project_identifier == required_tasks.binary_task.project_identifier


class TestGetComplieArtifactsUrls:
    def test_exception_should_be_thrown_when_build_variant_not_found(self, evergreen_service):
        build_variant = "my build variant"
        mock_version = build_mock_version(build_variants_map={build_variant: "build_id"})

        with pytest.raises(KeyError):
            evergreen_service.get_compile_artifact_urls(mock_version, "missing-build-variant")

    def test_urls_should_be_found(self, evergreen_service: under_test.EvergreenService, evg_api):
        build_variant = "my build variant"
        mock_version = build_mock_version(build_variants_map={build_variant: "build_id"})
        task_list = [
            build_mock_task("other_task_0"),
            build_mock_task("binary_task", artifacts={"Binaries": "binaries_url"}),
            build_mock_task("other_task_1"),
            build_mock_task("symbol_task"),
            build_mock_task("other_task_2"),
            build_mock_task("push_task"),
            build_mock_task("other_task_3"),
        ]
        mock_build = build_mock_build(task_list=task_list)
        evg_api.build_by_id.return_value = mock_build

        urls = evergreen_service.get_compile_artifact_urls(mock_version, build_variant)

        assert urls is not None
        assert urls.urls == {"Binaries": "binaries_url"}

    def test_urls_should_return_none_if_push_failed(
        self, evergreen_service: under_test.EvergreenService, evg_api
    ):
        build_variant = "my build variant"
        mock_version = build_mock_version(build_variants_map={build_variant: "build_id"})
        task_list = [
            build_mock_task("other_task_0"),
            build_mock_task("binary_task", artifacts={"Binaries": "binaries_url"}),
            build_mock_task("other_task_1"),
            build_mock_task("symbol_task"),
            build_mock_task("other_task_2"),
            build_mock_task("push_task", is_success=False),
            build_mock_task("other_task_3"),
        ]
        mock_build = build_mock_build(task_list=task_list)
        evg_api.build_by_id.return_value = mock_build

        urls = evergreen_service.get_compile_artifact_urls(mock_version, build_variant)

        assert urls is None

    def test_urls_should_allow_failed_push_to_be_ignored(
        self, evergreen_service: under_test.EvergreenService, evg_api
    ):
        build_variant = "my build variant"
        mock_version = build_mock_version(build_variants_map={build_variant: "build_id"})
        task_list = [
            build_mock_task("other_task_0"),
            build_mock_task("binary_task", artifacts={"Binaries": "binaries_url"}),
            build_mock_task("other_task_1"),
            build_mock_task("symbol_task"),
            build_mock_task("other_task_2"),
            build_mock_task("push_task", is_success=False),
            build_mock_task("other_task_3"),
        ]
        mock_build = build_mock_build(task_list=task_list)
        evg_api.build_by_id.return_value = mock_build

        urls = evergreen_service.get_compile_artifact_urls(
            mock_version, build_variant, ignore_failed_push=True
        )

        assert urls is not None
        assert urls.urls == {"Binaries": "binaries_url"}

    def test_urls_should_return_none_if_no_push_task(
        self, evergreen_service: under_test.EvergreenService, evg_api
    ):
        build_variant = "my build variant"
        mock_version = build_mock_version(build_variants_map={build_variant: "build_id"})
        task_list = [
            build_mock_task("other_task_0"),
            build_mock_task("binary_task", artifacts={"Binaries": "binaries_url"}),
            build_mock_task("other_task_1"),
            build_mock_task("symbol_task"),
            build_mock_task("other_task_2"),
            build_mock_task("other_task_3"),
        ]
        mock_build = build_mock_build(task_list=task_list)
        evg_api.build_by_id.return_value = mock_build

        urls = evergreen_service.get_compile_artifact_urls(mock_version, build_variant)

        assert urls is None

    def test_urls_should_allow_missing_push_to_be_ignored(
        self, evergreen_service: under_test.EvergreenService, evg_api
    ):
        build_variant = "my build variant"
        mock_version = build_mock_version(build_variants_map={build_variant: "build_id"})
        task_list = [
            build_mock_task("other_task_0"),
            build_mock_task("binary_task", artifacts={"Binaries": "binaries_url"}),
            build_mock_task("other_task_1"),
            build_mock_task("symbol_task"),
            build_mock_task("other_task_2"),
            build_mock_task("other_task_3"),
        ]
        mock_build = build_mock_build(task_list=task_list)
        evg_api.build_by_id.return_value = mock_build

        urls = evergreen_service.get_compile_artifact_urls(
            mock_version, build_variant, ignore_failed_push=True
        )

        assert urls is not None
        assert urls.urls == {"Binaries": "binaries_url"}

    def test_urls_should_return_none_if_no_tasks(
        self, evergreen_service: under_test.EvergreenService, evg_api
    ):
        build_variant = "my build variant"
        mock_version = build_mock_version(build_variants_map={build_variant: "build_id"})
        task_list = []
        mock_build = build_mock_build(task_list=task_list)
        evg_api.build_by_id.return_value = mock_build

        urls = evergreen_service.get_compile_artifact_urls(mock_version, build_variant)

        assert urls is None


class TestGetEvergreenVersion:
    def test_version_by_commit_hash_found(
        self, evergreen_service: under_test.EvergreenService, evg_api
    ):
        evergreen_projects = ["mongodb_mongo_master"]
        commit_hash = "2b0d538db8c0c9b9d7992d4489ba7171c721dfb7"
        expected_evergreen_version_id = "mongodb_mongo_master_" + commit_hash

        mock_version = build_mock_version(version_id=expected_evergreen_version_id)

        def version_by_id_side_effect(ref):
            if ref == expected_evergreen_version_id:
                mock_version.version_id = expected_evergreen_version_id
                return mock_version
            raise HTTPError()

        evg_api.version_by_id.side_effect = version_by_id_side_effect

        evg_version = evergreen_service.get_evergreen_version(evergreen_projects, commit_hash)

        assert mock_version == evg_version
        assert mock_version.version_id == expected_evergreen_version_id

    def test_version_by_evergreen_version_id_found(
        self, evergreen_service: under_test.EvergreenService, evg_api
    ):
        evergreen_projects = ["mongodb_mongo_master"]
        evergreen_version_id = "61419efc61837d4ce457132b"

        mock_version = build_mock_version(version_id=evergreen_version_id)

        def version_by_id_side_effect(ref):
            if ref == evergreen_version_id:
                mock_version.version_id = evergreen_version_id
                return mock_version
            raise HTTPError()

        evg_api.version_by_id.side_effect = version_by_id_side_effect

        evg_version = evergreen_service.get_evergreen_version(
            evergreen_projects, evergreen_version_id
        )

        assert mock_version == evg_version
        assert mock_version.version_id == evergreen_version_id

    def test_version_not_found(self, evergreen_service: under_test.EvergreenService, evg_api):
        evergreen_projects = ["mongodb_mongo_master"]
        evg_api.version_by_id.side_effect = HTTPError

        evg_version = evergreen_service.get_evergreen_version(evergreen_projects, "dummy")
        assert evg_version is None


class TestMongoProjects:
    def test_mongo_projects_priority(self, evergreen_service: under_test.EvergreenService, evg_api):
        evg_api.all_projects.return_value = [
            build_mock_project(identifier)
            for identifier in [
                "mongodb-mongo-v1.0-staging",
                "mongodb-mongo-master",
                "mongodb-mongo-v1.0",
                "mongodb-mongo-master-nightly",
            ]
        ]
        projects = evergreen_service.get_mongo_projects_prioritized()
        assert projects == [
            "mongodb-mongo-master",
            "mongodb-mongo-master-nightly",
            "mongodb-mongo-v1.0",
            "mongodb-mongo-v1.0-staging",
        ]

    def test_disabled_projects_are_excluded(
        self, evergreen_service: under_test.EvergreenService, evg_api
    ):
        disabled_project = build_mock_project("mongodb-mongo-v1.0")
        disabled_project.enabled = False
        evg_api.all_projects.return_value = [disabled_project]
        projects = evergreen_service.get_mongo_projects_prioritized()
        assert projects == []
