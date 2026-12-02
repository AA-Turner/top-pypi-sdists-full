"""Unit tests for mongo_log_parser_service.py."""

from json import JSONDecoder

import pytest

import db_contrib_tool.symbolizer.mongo_log_parser_service as under_test


@pytest.fixture
def mongo_log_parser_service():
    mongo_log_parser_service = under_test.MongoLogParserService(JSONDecoder())
    return mongo_log_parser_service


class TestParseLogLines:
    @pytest.mark.parametrize(
        "log_lines,base_addr_map,trace_docs",
        [
            (
                '{"backtrace": [{"frame": "1"}, {"frame": "2"}], "processInfo": {"mongodbVersion": "5.0.7", "somap": [{"b": "b_1", "buildId": "buildId_1"}]}}',
                None,
                [
                    under_test.TraceDoc(
                        backtrace=[{"frame": "1"}, {"frame": "2"}],
                        base_addr_map={
                            "b_1": under_test.SoInfo(build_id="buildId_1", mongodb_version="5.0.7")
                        },
                    )
                ],
            ),
            (
                '{"processInfo": {"mongodbVersion": "5.0.7", "somap": [{"b": "b_1", "buildId": "buildId_1"}]}}}\n'
                '{"backtrace": [{"frame": "1_1"}, {"frame": "1_2"}]}\n'
                '{"backtrace": [{"frame": "2_1"}, {"frame": "2_2"}]}',
                None,
                [
                    under_test.TraceDoc(
                        backtrace=[{"frame": "1_1"}, {"frame": "1_2"}],
                        base_addr_map={
                            "b_1": under_test.SoInfo(build_id="buildId_1", mongodb_version="5.0.7")
                        },
                    ),
                    under_test.TraceDoc(
                        backtrace=[{"frame": "2_1"}, {"frame": "2_2"}],
                        base_addr_map={
                            "b_1": under_test.SoInfo(build_id="buildId_1", mongodb_version="5.0.7")
                        },
                    ),
                ],
            ),
            (
                "line\nline\nline\n"
                '{"backtrace": [{"frame": "1_1"}, {"frame": "1_2"}], "processInfo": {"mongodbVersion": "5.0.7", "somap": [{"b": "b_1", "buildId": "buildId_1"}]}}\n'
                "line\nline\nline\n"
                '{"backtrace": [{"frame": "2_1"}, {"frame": "2_2"}], "processInfo": {"mongodbVersion": "4.0.7", "somap": [{"b": "b_2", "buildId": "buildId_2"}]}}\n'
                "line\nline\nline\n",
                None,
                [
                    under_test.TraceDoc(
                        backtrace=[{"frame": "1_1"}, {"frame": "1_2"}],
                        base_addr_map={
                            "b_1": under_test.SoInfo(build_id="buildId_1", mongodb_version="5.0.7"),
                            "b_2": under_test.SoInfo(build_id="buildId_2", mongodb_version="4.0.7"),
                        },
                    ),
                    under_test.TraceDoc(
                        backtrace=[{"frame": "2_1"}, {"frame": "2_2"}],
                        base_addr_map={
                            "b_1": under_test.SoInfo(build_id="buildId_1", mongodb_version="5.0.7"),
                            "b_2": under_test.SoInfo(build_id="buildId_2", mongodb_version="4.0.7"),
                        },
                    ),
                ],
            ),
            (
                "line\nline\nline",
                None,
                [],
            ),
            (
                '{"backtrace": [{"frame": "1"}, {"frame": "2"}], "processInfo": {"mongodbVersion": "5.0.7", "somap": [{"b": "b_1", "buildId": "buildId_1"}]}}',
                {"b_0": under_test.SoInfo(build_id="buildId_0", mongodb_version="6.0.7")},
                [
                    under_test.TraceDoc(
                        backtrace=[{"frame": "1"}, {"frame": "2"}],
                        base_addr_map={
                            "b_0": under_test.SoInfo(build_id="buildId_0", mongodb_version="6.0.7"),
                            "b_1": under_test.SoInfo(build_id="buildId_1", mongodb_version="5.0.7"),
                        },
                    )
                ],
            ),
            (
                '{"processInfo": {"mongodbVersion": "5.0.7", "somap": [{"b": "b_1", "buildId": "buildId_1"}]}}}\n'
                '{"backtrace": [{"frame": "1_1"}, {"frame": "1_2"}]}\n'
                '{"backtrace": [{"frame": "2_1"}, {"frame": "2_2"}]}',
                {"b_0": under_test.SoInfo(build_id="buildId_0", mongodb_version="6.0.7")},
                [
                    under_test.TraceDoc(
                        backtrace=[{"frame": "1_1"}, {"frame": "1_2"}],
                        base_addr_map={
                            "b_0": under_test.SoInfo(build_id="buildId_0", mongodb_version="6.0.7"),
                            "b_1": under_test.SoInfo(build_id="buildId_1", mongodb_version="5.0.7"),
                        },
                    ),
                    under_test.TraceDoc(
                        backtrace=[{"frame": "2_1"}, {"frame": "2_2"}],
                        base_addr_map={
                            "b_0": under_test.SoInfo(build_id="buildId_0", mongodb_version="6.0.7"),
                            "b_1": under_test.SoInfo(build_id="buildId_1", mongodb_version="5.0.7"),
                        },
                    ),
                ],
            ),
            (
                "line\nline\nline\n"
                '{"backtrace": [{"frame": "1_1"}, {"frame": "1_2"}], "processInfo": {"mongodbVersion": "5.0.7", "somap": [{"b": "b_1", "buildId": "buildId_1"}]}}\n'
                "line\nline\nline\n"
                '{"backtrace": [{"frame": "2_1"}, {"frame": "2_2"}], "processInfo": {"mongodbVersion": "4.0.7", "somap": [{"b": "b_2", "buildId": "buildId_2"}]}}\n'
                "line\nline\nline\n",
                {"b_0": under_test.SoInfo(build_id="buildId_0", mongodb_version="6.0.7")},
                [
                    under_test.TraceDoc(
                        backtrace=[{"frame": "1_1"}, {"frame": "1_2"}],
                        base_addr_map={
                            "b_0": under_test.SoInfo(build_id="buildId_0", mongodb_version="6.0.7"),
                            "b_1": under_test.SoInfo(build_id="buildId_1", mongodb_version="5.0.7"),
                            "b_2": under_test.SoInfo(build_id="buildId_2", mongodb_version="4.0.7"),
                        },
                    ),
                    under_test.TraceDoc(
                        backtrace=[{"frame": "2_1"}, {"frame": "2_2"}],
                        base_addr_map={
                            "b_0": under_test.SoInfo(build_id="buildId_0", mongodb_version="6.0.7"),
                            "b_1": under_test.SoInfo(build_id="buildId_1", mongodb_version="5.0.7"),
                            "b_2": under_test.SoInfo(build_id="buildId_2", mongodb_version="4.0.7"),
                        },
                    ),
                ],
            ),
            (
                "line\nline\nline",
                {"b_0": under_test.SoInfo(build_id="buildId_0", mongodb_version="6.0.7")},
                [],
            ),
        ],
    )
    def test_parse_log_lines(self, log_lines, base_addr_map, trace_docs, mongo_log_parser_service):
        result = mongo_log_parser_service.parse_log_lines(log_lines, base_addr_map)
        assert result == trace_docs


class TestDecodeLog:
    @pytest.mark.parametrize(
        "log_line,decoded_log",
        [
            ('prefix {"backtrace": [], "processInfo": {}}', {"backtrace": [], "processInfo": {}}),
            ('{"backtrace": [], "processInfo": {}}', {"backtrace": [], "processInfo": {}}),
            ('{"incomplete json": [], ', None),
            ("no json", None),
        ],
    )
    def test_decode_log(self, log_line, decoded_log, mongo_log_parser_service):
        result = mongo_log_parser_service.decode_log(log_line)
        assert result == decoded_log


class TestGetValueRecursively:
    @pytest.mark.parametrize(
        "log_line,key,value",
        [
            (
                {"backtrace": ["frame1", "frame2"], "processInfo": {"pInfoKey": "pInfoValue"}},
                "backtrace",
                ["frame1", "frame2"],
            ),
            (
                {"backtrace": ["frame1", "frame2"], "processInfo": {"pInfoKey": "pInfoValue"}},
                "processInfo",
                {"pInfoKey": "pInfoValue"},
            ),
            (
                {
                    "bt": {
                        "backtrace": ["frame1", "frame2"],
                        "processInfo": {"pInfoKey": "pInfoValue"},
                    }
                },
                "backtrace",
                ["frame1", "frame2"],
            ),
            (
                {
                    "bt": {
                        "backtrace": ["frame1", "frame2"],
                        "processInfo": {"pInfoKey": "pInfoValue"},
                    }
                },
                "processInfo",
                {"pInfoKey": "pInfoValue"},
            ),
            (
                {"AttributeError": True},
                "backtrace",
                None,
            ),
            (
                {"attr": {"AttributeError": True}},
                "backtrace",
                None,
            ),
        ],
    )
    def test_get_value_recursively(self, log_line, key, value, mongo_log_parser_service):
        result = mongo_log_parser_service.get_value_recursively(log_line, key)
        assert result == value


class TestMakeBaseAddrMap:
    @pytest.mark.parametrize(
        "process_info,so_map",
        [
            (
                {
                    "mongodbVersion": "5.0.7",
                    "somap": [
                        {
                            "b": "000",
                            "elfType": 3,
                            "buildId": "c9396ccc4e4ee84b6767672b394844dc9db9ca99",
                        },
                        {
                            "b": "001",
                            "path": "/lib64/libpthread.so.0",
                            "elfType": 3,
                            "buildId": "e10cc8f2b932fc3daeda22f8dac5ebb969524e5b",
                        },
                        {
                            "b": "002",
                            "path": "/lib64/libc.so.6",
                            "elfType": 3,
                            "buildId": "a317b42b15368adcae21c11107691a03ec91059d",
                        },
                    ],
                },
                {
                    "000": under_test.SoInfo(
                        elf_type=3,
                        build_id="c9396ccc4e4ee84b6767672b394844dc9db9ca99",
                        mongodb_version="5.0.7",
                    ),
                    "001": under_test.SoInfo(
                        elf_type=3,
                        build_id="e10cc8f2b932fc3daeda22f8dac5ebb969524e5b",
                        mongodb_version="5.0.7",
                    ),
                    "002": under_test.SoInfo(
                        elf_type=3,
                        build_id="a317b42b15368adcae21c11107691a03ec91059d",
                        mongodb_version="5.0.7",
                    ),
                },
            ),
            (
                {
                    "somap": [
                        {
                            "b": "000",
                            "elfType": 3,
                            "buildId": "c9396ccc4e4ee84b6767672b394844dc9db9ca99",
                        },
                        {
                            "b": "001",
                            "path": "/lib64/libpthread.so.0",
                            "elfType": 3,
                            "buildId": "e10cc8f2b932fc3daeda22f8dac5ebb969524e5b",
                        },
                        {
                            "b": "002",
                            "path": "/lib64/libc.so.6",
                            "elfType": 3,
                            "buildId": "a317b42b15368adcae21c11107691a03ec91059d",
                        },
                    ],
                },
                {
                    "000": under_test.SoInfo(
                        elf_type=3,
                        build_id="c9396ccc4e4ee84b6767672b394844dc9db9ca99",
                    ),
                    "001": under_test.SoInfo(
                        elf_type=3,
                        build_id="e10cc8f2b932fc3daeda22f8dac5ebb969524e5b",
                    ),
                    "002": under_test.SoInfo(
                        elf_type=3,
                        build_id="a317b42b15368adcae21c11107691a03ec91059d",
                    ),
                },
            ),
            ({}, {}),
        ],
    )
    def test_make_base_addr_map(self, process_info, so_map, mongo_log_parser_service):
        result = mongo_log_parser_service.make_base_addr_map(process_info)
        assert result == so_map
