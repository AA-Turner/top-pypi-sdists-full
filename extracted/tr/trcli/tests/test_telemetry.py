import base64
import json
import re
from unittest import mock

import pytest

from trcli import telemetry
from trcli.api.api_client import APIClient
from trcli.cli import Environment
from trcli.settings import DEFAULT_API_CALL_TIMEOUT, DEFAULT_BATCH_SIZE

# Rules TestRail applies to every "features" item; anything else is dropped there.
SERVER_FEATURE_PATTERN = re.compile(r"^[a-z0-9_]+(:[a-z0-9_]+)?$")
SERVER_FEATURE_MAX_LENGTH = 50
SERVER_FEATURES_MAX_ITEMS = 20


def decode_metadata(encoded: str) -> dict:
    return json.loads(base64.b64decode(encoded).decode())


def make_env(cmd: str = "parse_robot", **attrs) -> Environment:
    env = Environment(cmd=cmd)
    for name, value in attrs.items():
        setattr(env, name, value)
    return env


class TestNormalizeArch:
    @pytest.mark.parametrize(
        "raw, expected",
        [
            ("x86_64", "x64"),
            ("AMD64", "x64"),
            ("x64", "x64"),
            ("i386", "x86"),
            ("i686", "x86"),
            ("x86", "x86"),
            ("arm64", "arm64"),
            ("aarch64", "arm64"),
            ("arm", "arm"),
            ("armv6l", "arm"),
            ("armv7l", "arm"),
            ("armv8l", "arm"),
            (" ARM64 ", "arm64"),
            ("riscv64", "other"),
            ("", "other"),
            (None, "other"),
        ],
    )
    def test_normalize_arch(self, raw, expected):
        with mock.patch("trcli.telemetry.platform.machine", return_value=raw or ""):
            assert telemetry.normalize_arch(raw) == expected

    def test_defaults_to_platform_machine(self):
        with mock.patch("trcli.telemetry.platform.machine", return_value="AMD64"):
            assert telemetry.normalize_arch() == "x64"


class TestNormalizeOs:
    @pytest.mark.parametrize(
        "raw, expected",
        [("Windows", "windows"), ("Linux", "linux"), ("Darwin", "darwin"), ("FreeBSD", "other"), ("", "other")],
    )
    def test_normalize_os(self, raw, expected):
        assert telemetry.normalize_os(raw) == expected


class TestNormalizeCommand:
    @pytest.mark.parametrize("cmd", sorted(telemetry.KNOWN_COMMANDS))
    def test_known_commands_are_reported_as_is(self, cmd):
        assert telemetry.normalize_command(cmd) == cmd

    @pytest.mark.parametrize(
        "cmd, expected",
        [
            ("variables_update", "variables"),
            ("variables_delete", "variables"),
            ("datasets_show", "datasets"),
            ("datasets_update", "datasets"),
            ("datasets_delete", "datasets"),
        ],
    )
    def test_internal_variants_map_to_base_command(self, cmd, expected):
        assert telemetry.normalize_command(cmd) == expected

    def test_unknown_command_is_other(self):
        assert telemetry.normalize_command("brand_new_command") == "other"

    @pytest.mark.parametrize("cmd", [None, "", "   ", 5, ["parse_junit"]])
    def test_missing_or_invalid_command_is_absent(self, cmd):
        assert telemetry.normalize_command(cmd) is None

    def test_command_is_case_insensitive(self):
        assert telemetry.normalize_command("  PARSE_ROBOT ") == "parse_robot"


class TestFeatureRegistry:
    def test_every_token_is_accepted_by_the_server_rules(self):
        for token, _ in telemetry.FEATURES:
            assert SERVER_FEATURE_PATTERN.match(token), token
            assert len(token) <= SERVER_FEATURE_MAX_LENGTH, token

    def test_tokens_are_unique(self):
        tokens = [token for token, _ in telemetry.FEATURES]
        assert len(tokens) == len(set(tokens))

    def test_cap_does_not_exceed_what_the_server_considers(self):
        assert telemetry.MAX_FEATURES <= SERVER_FEATURES_MAX_ITEMS


class TestCollectFeatures:
    def test_no_options_gives_no_features(self):
        assert telemetry.collect_features(Environment(cmd="parse_junit")) == []

    def test_defaults_are_not_reported(self):
        env = make_env(
            "parse_junit",
            batch_size=DEFAULT_BATCH_SIZE,
            timeout=DEFAULT_API_CALL_TIMEOUT,
            case_matcher="auto",
            special_parser="junit",
            update_existing_cases="no",
            update_strategy="append",
            allow_ms=False,
        )
        assert telemetry.collect_features(env) == []

    def test_parse_robot_options(self):
        env = make_env("parse_robot", no_step_args=True, no_step_logs=True, update_existing_cases="yes")
        env.priority_tag_mapping = ["critical:5"]
        assert telemetry.collect_features(env) == [
            "update_existing_cases",
            "priority_tag_mapping",
            "no_step_args",
            "no_step_logs",
        ]

    def test_only_used_robot_option_is_reported(self):
        assert telemetry.collect_features(make_env("parse_robot", no_step_args=True)) == ["no_step_args"]

    @pytest.mark.parametrize("parser", ["saucectl", "bdd", "multisuite"])
    def test_special_parser_values(self, parser):
        env = make_env("parse_junit", special_parser=parser)
        assert telemetry.collect_features(env) == [f"special_parser:{parser}"]

    def test_non_default_enums(self):
        env = make_env(
            "parse_junit",
            case_matcher="property",
            update_strategy="replace",
            run_refs_action="delete",
            dynamic_filters_mode="2",
        )
        assert telemetry.collect_features(env) == [
            "case_matcher:property",
            "update_strategy:replace",
            "run_refs_action:delete",
            "dynamic_filters_mode:2",
        ]

    def test_enum_matching_is_case_insensitive(self):
        assert telemetry.collect_features(make_env("parse_junit", special_parser="BDD")) == ["special_parser:bdd"]

    def test_auto_creation_flags(self):
        assert telemetry.collect_features(make_env(auto_creation_response=True)) == ["yes"]
        assert telemetry.collect_features(make_env(auto_creation_response=False)) == ["no"]
        assert telemetry.collect_features(make_env(auto_creation_response=None)) == []

    def test_non_default_batch_size_and_timeout(self):
        env = make_env(batch_size=DEFAULT_BATCH_SIZE + 1, timeout=DEFAULT_API_CALL_TIMEOUT + 1)
        assert telemetry.collect_features(env) == ["batch_size", "timeout"]

    def test_api_key_and_custom_config(self):
        env = make_env(key="secret-key", default_config_file=False)
        assert telemetry.collect_features(env) == ["config_file", "api_key"]

    def test_values_are_never_reported(self):
        env = make_env(
            host="https://secret.example.com",
            project="Secret Project",
            title="Secret title",
            username="someone@example.com",
            key="secret-key",
            proxy="http://secret-proxy.example.com:8080",
            run_description="secret description",
            suite_name="secret suite",
        )
        reported = json.dumps(telemetry.collect_features(env))
        for secret in ["secret", "someone", "example.com", "8080", "Secret"]:
            assert secret not in reported

    @pytest.mark.parametrize("file_path", ["reports/*.xml", "report-?.xml", "report-[12].xml"])
    def test_file_glob_for_parsers(self, file_path):
        assert telemetry.collect_features(make_env("parse_junit", file=file_path)) == ["file_glob"]

    def test_plain_file_is_not_a_glob(self):
        assert telemetry.collect_features(make_env("parse_junit", file="report.xml")) == []

    def test_file_glob_ignored_for_non_parsers(self):
        assert telemetry.collect_features(make_env("add_run", file="run-*.json")) == []

    def test_result_is_capped_and_unique(self):
        env = make_env(
            "parse_junit",
            verbose=True,
            verify=True,
            insecure=True,
            silent=True,
            proxy="p",
            noproxy="n",
            parallel_pagination=True,
            key="k",
            close_run=True,
            suite_id=1,
            suite_name="s",
            run_id=1,
            plan_id=1,
            config_ids=[1],
            milestone_id=1,
            section_id=1,
            run_description="d",
            allow_ms=True,
            assign_failed_to="a",
            test_run_ref="r",
            json_output=True,
        )
        features = telemetry.collect_features(env)
        assert len(features) == telemetry.MAX_FEATURES
        assert len(features) == len(set(features))

    def test_a_failing_predicate_is_skipped(self):
        class Broken:
            cmd = "parse_robot"

            @property
            def no_step_args(self):
                raise RuntimeError("boom")

            no_step_logs = True

        assert telemetry.collect_features(Broken()) == ["no_step_logs"]


class TestBuildUsageMetadata:
    def test_command_and_features(self):
        env = make_env("parse_robot", no_step_args=True)
        assert telemetry.build_usage_metadata(env) == {"command": "parse_robot", "features": ["no_step_args"]}

    def test_empty_features_are_omitted(self):
        assert telemetry.build_usage_metadata(make_env("parse_robot")) == {"command": "parse_robot"}

    def test_missing_command_is_omitted(self):
        assert telemetry.build_usage_metadata(make_env(None, no_step_args=True)) == {"features": ["no_step_args"]}

    def test_magic_mock_environment_does_not_raise(self):
        usage = telemetry.build_usage_metadata(mock.MagicMock())
        assert set(usage) <= {"command", "features"}


class TestBuildUploaderMetadata:
    BASE_KEYS = {"app_name", "app_version", "os", "arch", "run_mode", "container"}

    def test_without_environment_is_unchanged(self):
        data = decode_metadata(APIClient.build_uploader_metadata(version="1.2.3"))
        assert set(data) == self.BASE_KEYS
        assert data["app_name"] == "trcli"
        assert data["app_version"] == "1.2.3"

    def test_command_and_features_are_added(self):
        env = make_env("parse_robot", no_step_args=True, update_existing_cases="yes")
        data = decode_metadata(APIClient.build_uploader_metadata(version="1.2.3", environment=env))
        assert data["command"] == "parse_robot"
        assert data["features"] == ["update_existing_cases", "no_step_args"]
        assert self.BASE_KEYS <= set(data)

    def test_features_omitted_when_none_used(self):
        data = decode_metadata(APIClient.build_uploader_metadata(version="1.2.3", environment=make_env("parse_junit")))
        assert data["command"] == "parse_junit"
        assert "features" not in data

    def test_failure_collecting_usage_keeps_base_metadata(self):
        with mock.patch("trcli.api.api_client.build_usage_metadata", side_effect=RuntimeError("boom")):
            data = decode_metadata(APIClient.build_uploader_metadata(version="1.2.3", environment=make_env()))
        assert set(data) == self.BASE_KEYS

    @pytest.mark.parametrize("machine, expected", [("x86_64", "x64"), ("AMD64", "x64"), ("aarch64", "arm64")])
    def test_arch_is_normalized(self, machine, expected):
        with mock.patch("trcli.telemetry.platform.machine", return_value=machine):
            data = decode_metadata(APIClient.build_uploader_metadata(version="1.2.3"))
        assert data["arch"] == expected

    def test_os_is_one_of_the_values_testrail_accepts(self):
        data = decode_metadata(APIClient.build_uploader_metadata(version="1.2.3"))
        assert data["os"] in {"windows", "linux", "darwin", "other"}

    def test_header_stays_within_testrail_limit_with_max_features(self):
        env = make_env(
            "parse_junit",
            verbose=True,
            verify=True,
            insecure=True,
            silent=True,
            proxy="p",
            noproxy="n",
            parallel_pagination=True,
            key="k",
            close_run=True,
            suite_id=1,
            suite_name="s",
            run_id=1,
            plan_id=1,
            config_ids=[1],
            milestone_id=1,
            section_id=1,
            run_description="d",
            allow_ms=True,
            assign_failed_to="a",
            test_run_ref="r",
            json_output=True,
        )
        assert len(APIClient.build_uploader_metadata(version="1.2.3", environment=env)) <= 2048
