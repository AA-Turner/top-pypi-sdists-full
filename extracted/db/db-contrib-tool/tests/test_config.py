"""Unit tests for config.py."""

import pytest

import db_contrib_tool.config as under_test


@pytest.fixture()
def setup_repo_env_config():
    edition = "edition"
    platform = "platform"
    architecture = "architecture"
    binary_task_name = "mock_binary_task_name"
    raw_yaml_config = {
        "evergreen_tasks": [
            {
                "projects": [],
                "binary": [],
                "symbols": [],
                "push": [],
            }
        ],
        "evergreen_buildvariants": [
            {
                "name": "buildvariant-any",
                "edition": edition,
                "platform": platform,
                "architecture": architecture,
            },
            {
                "name": "buildvariant-4.0",
                "edition": edition,
                "platform": platform,
                "architecture": architecture,
                "versions": ["4.0"],
            },
        ],
        "default_binary_task": binary_task_name,
    }
    return under_test.SetupReproEnvConfig(**raw_yaml_config)


class TestIsMatch:
    def test_is_match_should_match(self):
        build_variant = under_test.Buildvariant(
            name="build_variant_name",
            edition="my edition",
            platform="my platform",
            architecture="my architecture",
        )

        target = under_test.DownloadTarget(
            edition="my edition", platform="my platform", architecture="my architecture"
        )

        assert build_variant.is_match(target)

    @pytest.mark.parametrize(
        "edition,platform,architecture",
        [
            ("my edition", "my platform", "another architecture"),
            ("my edition", "another platform", "my architecture"),
            ("another edition", "my platform", "my architecture"),
            ("another edition", "another platform", "another architecture"),
        ],
    )
    def test_is_match_should_be_able_to_not_match(self, edition, platform, architecture):
        build_variant = under_test.Buildvariant(
            name="build_variant_name",
            edition="my edition",
            platform="my platform",
            architecture="my architecture",
        )

        target = under_test.DownloadTarget(
            edition=edition, platform=platform, architecture=architecture
        )

        assert not build_variant.is_match(target)


class TestTargetsVersion:
    def test_build_variant_with_no_versions_should_return_false(self):
        build_variant = under_test.Buildvariant(
            name="build_variant_name",
            edition="my edition",
            platform="my platform",
            architecture="my architecture",
        )

        assert not build_variant.targets_version("my version")

    def test_build_variant_without_target_versions_should_return_false(self):
        build_variant = under_test.Buildvariant(
            name="build_variant_name",
            edition="my edition",
            platform="my platform",
            architecture="my architecture",
            versions=["v0", "v1", "v2"],
        )

        assert not build_variant.targets_version("my version")

    def test_build_variant_with_target_versions_should_return_true(self):
        build_variant = under_test.Buildvariant(
            name="build_variant_name",
            edition="my edition",
            platform="my platform",
            architecture="my architecture",
            versions=["v0", "v1", "v2"],
        )

        assert build_variant.targets_version("v1")


class TestGetBuildvariantName:
    @pytest.mark.parametrize(
        "target_version,expected_build_variant",
        [
            ("4.0", "buildvariant-4.0"),
            ("any", "buildvariant-any"),
            (None, "buildvariant-any"),
        ],
    )
    def test_existing_build_variant_should_be_found(
        self,
        target_version,
        expected_build_variant,
        setup_repo_env_config: under_test.SetupReproEnvConfig,
    ):
        target = under_test.DownloadTarget(
            edition="edition", platform="platform", architecture="architecture"
        )
        target_version = target_version

        buildvariant_name = setup_repo_env_config.find_matching_build_variant(
            target, target_version
        )
        assert buildvariant_name == expected_build_variant

    def test_buildvariant_not_found(self, setup_repo_env_config: under_test.SetupReproEnvConfig):
        target = under_test.DownloadTarget(edition="test", platform="test", architecture="test")
        major_minor_version = "any"

        buildvariant_name = setup_repo_env_config.find_matching_build_variant(
            target, major_minor_version
        )

        assert buildvariant_name is None


class TestDefaultBinaryTaskName:
    def test_getting_binary_task_name(self, setup_repo_env_config: under_test.SetupReproEnvConfig):
        assert setup_repo_env_config.default_binary_task == "mock_binary_task_name"


class TestGetEvergreenTasks:
    def test_missing_default_tasks_should_raise_an_exception(self):
        config = under_test.SetupReproEnvConfig(
            **{
                "evergreen_tasks": [],
                "evergreen_buildvariants": [],
                "default_binary_task": "",
            }
        )

        with pytest.raises(ValueError):
            config.get_evergreen_tasks("some-project")

    @pytest.mark.parametrize(
        "project,expected_index",
        [
            ("project1", 1),
            ("project2", 2),
            ("project3", 2),
            ("unspecified", 0),
        ],
    )
    def test_matching_tasks_should_be_returned(self, project, expected_index):
        projects_list = [["default"], ["project1"], ["project2", "project3"]]
        config = under_test.SetupReproEnvConfig(
            **{
                "evergreen_tasks": [
                    {
                        "projects": projects,
                        "binary": [f"binary-{i}"],
                        "symbols": [f"symbols-{i}"],
                        "push": [f"push-{i}"],
                    }
                    for i, projects in enumerate(projects_list)
                ],
                "evergreen_buildvariants": [],
                "default_binary_task": "",
            }
        )

        tasks = config.get_evergreen_tasks(project)

        assert tasks.binary == {f"binary-{expected_index}"}
        assert tasks.symbols == {f"symbols-{expected_index}"}
        assert tasks.push == {f"push-{expected_index}"}
