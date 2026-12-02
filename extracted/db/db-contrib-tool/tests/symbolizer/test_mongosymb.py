import os
import tarfile
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import pytest
from requests.exceptions import HTTPError

import db_contrib_tool.symbolizer.mongosymb as under_test
from db_contrib_tool.clients.io_client import IOClient
from db_contrib_tool.symbolizer.mongo_log_parser_service import (
    BUILD_ID_KEY,
    MongoLogParserService,
    SoInfo,
    TraceDoc,
)


@pytest.fixture
def mongo_log_parser_service_mock():
    mongo_log_parser_service_mock = MagicMock(spec_set=MongoLogParserService)
    return mongo_log_parser_service_mock


@pytest.fixture
def io_client_mock():
    io_client_mock = MagicMock(spec_set=IOClient)
    return io_client_mock


@pytest.fixture
def dbg_path_resolver_mock():
    dbg_path_resolver_mock = MagicMock(spec_set=under_test.PathResolver)
    return dbg_path_resolver_mock


@pytest.fixture
def symbolizer_orchestrator(mongo_log_parser_service_mock, io_client_mock, dbg_path_resolver_mock):
    symbolizer_orchestrator = under_test.SymbolizerOrchestrator(
        mongo_log_parser_service_mock, io_client_mock, dbg_path_resolver_mock
    )
    return symbolizer_orchestrator


class TestProduceFrames:
    @pytest.mark.parametrize(
        "trace_doc,path_to_debug_symbols,frames",
        [
            (TraceDoc([], {}), None, []),
            (TraceDoc([{"frame_without_b": "not_b"}], {}), None, []),
            (
                TraceDoc([{"b": "001", "o": "406A5E9", "s": "symbol"}], {}),
                None,
                [
                    {
                        "addr": "0x406a5e8",
                        "buildId": None,
                        "offset": "406A5E9",
                        "path": None,
                        "symbol": "symbol",
                    }
                ],
            ),
            (
                TraceDoc(
                    [{"b": "001", "o": "406A5E9", "s": "symbol"}],
                    {"001": SoInfo(elf_type=3, build_id="build_id")},
                ),
                "/path/to/debug/symbols",
                [
                    {
                        "addr": "0x406a5e8",
                        "buildId": "build_id",
                        "offset": "406A5E9",
                        "path": "/path/to/debug/symbols",
                        "symbol": "symbol",
                    }
                ],
            ),
            (
                TraceDoc(
                    [{"b": "001", "o": "406A5E9", "s": "symbol"}],
                    {"001": SoInfo(elf_type=2, build_id="build_id")},
                ),
                "/path/to/debug/symbols",
                [
                    {
                        "addr": "0x406a5e9",
                        "buildId": "build_id",
                        "offset": "406A5E9",
                        "path": "/path/to/debug/symbols",
                        "symbol": "symbol",
                    }
                ],
            ),
            (
                TraceDoc(
                    [{"b": "001", "o": "406A5E9", "s": "symbol"}],
                    {"001": SoInfo(vmaddr="2", build_id="build_id")},
                ),
                "/path/to/debug/symbols",
                [
                    {
                        "addr": "0x406a5ea",
                        "buildId": "build_id",
                        "offset": "406A5E9",
                        "path": "/path/to/debug/symbols",
                        "symbol": "symbol",
                    }
                ],
            ),
        ],
    )
    def test_produce_frames(
        self,
        trace_doc,
        path_to_debug_symbols,
        frames,
        symbolizer_orchestrator,
        dbg_path_resolver_mock,
    ):
        dbg_path_resolver_mock.get_dbg_file.return_value = path_to_debug_symbols
        result = symbolizer_orchestrator.produce_frames(trace_doc)
        assert result == frames


class TestPreprocessFrames:
    @pytest.mark.parametrize(
        "build_id,trace_doc,input_format,soinfo",
        [
            (
                "build_id_classic",
                TraceDoc(
                    [{"b": "000", "o": "406A5E9", "s": "symbol"}],
                    {"000": SoInfo(elf_type=3, build_id="build_id_classic")},
                ),
                under_test.InputFormat.CLASSIC,
                SoInfo(elf_type=3, build_id="build_id_classic"),
            ),
            (
                "build_id_thin",
                TraceDoc(
                    [{"b": "000", "o": "406A5E9", "s": "symbol", BUILD_ID_KEY: "build_id_thin"}], {}
                ),
                under_test.InputFormat.THIN,
                SoInfo(build_id="build_id_thin"),
            ),
        ],
    )
    def test_preprocess_frames(
        self,
        build_id,
        trace_doc,
        input_format,
        soinfo,
        symbolizer_orchestrator,
        dbg_path_resolver_mock,
    ):
        result = symbolizer_orchestrator.preprocess_frames(trace_doc, input_format)
        assert result[0][BUILD_ID_KEY] == build_id
        dbg_path_resolver_mock.get_dbg_file.assert_called_once_with(soinfo)


class TestHasHighNotFoundPathsRatio:
    @pytest.mark.parametrize(
        "frames,expected_result",
        [
            (
                [
                    {"path": "some/path"},
                    {"path": "some/path"},
                    {"path": "some/path"},
                    {"path": None},
                ],
                False,
            ),
            (
                [
                    {"path": "some/path"},
                    {"path": "some/path"},
                    {"path": None},
                    {"path": None},
                ],
                True,
            ),
            (
                [
                    {"path": "some/path"},
                    {"path": None},
                    {"path": None},
                    {"path": None},
                ],
                True,
            ),
            ([], False),
        ],
    )
    def test_has_high_not_found_paths_ratio(self, frames, expected_result, symbolizer_orchestrator):
        result = symbolizer_orchestrator.has_high_not_found_paths_ratio(frames)
        assert result == expected_result


class TestEnsureStr:
    @pytest.mark.parametrize(
        "any_str,expected_result", [("test_str", "test_str"), (b"test_bytes", "test_bytes")]
    )
    def test_ensure_str(self, symbolizer_orchestrator, any_str, expected_result):
        result = symbolizer_orchestrator.ensure_str(any_str)
        assert result == expected_result


class TestGetRefreshedDebugSymbolsUrl:
    """Refreshing a presigned URL re-resolves the same S3 object from its uploading task."""

    PROJECT = "mongodb-mongo-master"
    VARIANT = "amazon-linux2023-arm64-static-compile"
    VERSION_TOKEN = "mongodb_mongo_master_abc"

    RESMOKE_KEY = (
        f"{PROJECT}/enterprise-amazon-linux2023-arm64-all-feature-flags-rbe/"
        "a1b2c3d4e5f6a1b2c3d4e5f6a1b2c3d4e5f6a1b2c3d4/"
        "tests/mongo-tests-mongodb_mongo_master_resmoke_tests_1234abcd-0.tgz"
    )
    RESMOKE_TASK_ID = "mongodb_mongo_master_resmoke_tests_1234abcd"

    # A generated result task that re-ran the failed suites and uploaded its own archive.
    RESULT_TASK_KEY = (
        f"{PROJECT}/enterprise-amazon-linux2023-arm64-all-feature-flags-rbe/"
        "a1b2c3d4e5f6a1b2c3d4e5f6a1b2c3d4e5f6a1b2c3d4/"
        "tests/mongo-tests-mongodb_mongo_master_results_worker_545cf92e-0.tgz"
    )
    RESULT_TASK_ID = "mongodb_mongo_master_results_worker_545cf92e"

    BINARIES_KEY = f"{PROJECT}/{VARIANT}/{VERSION_TOKEN}/binaries/mongo-9.tgz"
    DEBUGSYMBOLS_KEY = f"{PROJECT}/{VARIANT}/{VERSION_TOKEN}/debugsymbols/debugsymbols-9.tgz"

    @staticmethod
    def _make_resolver(evergreen_service):
        resolver = under_test.PathResolver.__new__(under_test.PathResolver)
        resolver.evergreen_service = evergreen_service
        return resolver

    @staticmethod
    def _presigned(key):
        return f"https://mciuploads.s3.amazonaws.com/{key}?X-Amz-Signature=original"

    def _make_compile_evergreen_service(self, task):
        version = MagicMock()
        version.build_variants_map = {self.VARIANT: "build_id_b"}
        evergreen_service = MagicMock()
        evergreen_service.get_version.return_value = version
        evergreen_service.get_build_variant_tasks.return_value = [
            MagicMock(display_name="some_other_task", artifacts=[]),
            task,
        ]
        evergreen_service.get_evergreen_version.return_value = version
        return version, evergreen_service

    def _task_with_artifact(self, url):
        return MagicMock(artifacts=[SimpleNamespace(url=url)])

    def _compile_task(self, url, task_name):
        return MagicMock(display_name=task_name, artifacts=[SimpleNamespace(url=url)])

    def test_refresh_resmoke_tests_archive_uses_embedded_task_id(self):
        fresh_url = self._presigned(self.RESMOKE_KEY).replace("original", "fresh")
        evergreen_service = MagicMock()
        evergreen_service.get_task.return_value = self._task_with_artifact(fresh_url)

        resolver = self._make_resolver(evergreen_service)

        assert (
            resolver.get_refreshed_debug_symbols_url(self._presigned(self.RESMOKE_KEY)) == fresh_url
        )
        evergreen_service.get_task.assert_called_once_with(self.RESMOKE_TASK_ID)
        evergreen_service.get_version.assert_not_called()

    def test_refresh_resmoke_tests_archive_from_restarted_result_task(self):
        # The uploader is not necessarily the resmoke_tests task; whatever task's id is in the
        # key is the one resolved, so a restarted result task's archive refreshes too.
        fresh_url = self._presigned(self.RESULT_TASK_KEY).replace("original", "fresh")
        evergreen_service = MagicMock()
        evergreen_service.get_task.return_value = self._task_with_artifact(fresh_url)

        resolver = self._make_resolver(evergreen_service)

        assert (
            resolver.get_refreshed_debug_symbols_url(self._presigned(self.RESULT_TASK_KEY))
            == fresh_url
        )
        evergreen_service.get_task.assert_called_once_with(self.RESULT_TASK_ID)

    def test_refresh_binaries_archive_looks_up_the_named_compile_task(self):
        fresh_url = self._presigned(self.BINARIES_KEY).replace("original", "fresh")
        task = self._compile_task(fresh_url, "archive_dist_test")
        _, evergreen_service = self._make_compile_evergreen_service(task)

        resolver = self._make_resolver(evergreen_service)

        assert (
            resolver.get_refreshed_debug_symbols_url(self._presigned(self.BINARIES_KEY))
            == fresh_url
        )
        evergreen_service.get_version.assert_called_once_with(self.VERSION_TOKEN)
        evergreen_service.get_build_variant_tasks.assert_called_once_with("build_id_b")

    def test_refresh_debugsymbols_archive_looks_up_the_named_debug_task(self):
        fresh_url = self._presigned(self.DEBUGSYMBOLS_KEY).replace("original", "fresh")
        debug_task = self._compile_task(fresh_url, "archive_dist_test_debug")
        _, evergreen_service = self._make_compile_evergreen_service(debug_task)

        resolver = self._make_resolver(evergreen_service)

        assert (
            resolver.get_refreshed_debug_symbols_url(self._presigned(self.DEBUGSYMBOLS_KEY))
            == fresh_url
        )
