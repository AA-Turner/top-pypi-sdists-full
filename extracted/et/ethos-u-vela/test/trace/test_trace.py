# SPDX-FileCopyrightText: Copyright 2026 Arm Limited and/or its affiliates <open-source-office@arm.com>
#
# SPDX-License-Identifier: Apache-2.0
#
# Licensed under the Apache License, Version 2.0 (the License); you may
# not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
# www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an AS IS BASIS, WITHOUT
# WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.
import csv
import gzip
import io
import json
import os
import re
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from ethosu.trace import trace
from ethosu.trace.cli import main
from ethosu.trace.pmu_analysis import analyse
from ethosu.trace.pmu_analysis import OperatorTiming


@pytest.fixture
def qread_events():
    metadata = {"ph": "M", "name": "thread_name", "tid": "qread", "args": {"name": "QREAD"}}
    # Exercise both accepted counter representations.
    events = [metadata] + [
        {"ph": "C", "tid": "qread", "pid": "CC", "ts": timestamp, "args": {"qread": offset}}
        for offset, timestamp in [(0, 1000), ("2", "1050"), (4, 1101), ("6", "1401"), (8, 1801), ("9", "1851")]
    ]
    events.insert(2, {"ph": "X", "tid": "axi_enabled_cycles", "pid": "DMA", "ts": "1037", "args": None})
    return events


@pytest.fixture
def write_trace(tmp_path):
    def write(events, compressed=False):
        path = tmp_path / ("trace.json.gz" if compressed else "trace.json")
        data = json.dumps({"traceEvents": events, "displayTimeUnit": "ns"}).encode("utf-8")
        path.write_bytes(gzip.compress(data) if compressed else data)
        return path

    return write


@pytest.mark.parametrize("compressed", [False, True], ids=["json", "gzip"])
def test_reads_byte_offsets_across_chunks(write_trace, qread_events, compressed, monkeypatch):
    monkeypatch.setattr(trace, "_TRACE_CHUNK_SIZE", 7)
    path = write_trace(qread_events, compressed)
    assert list(trace.read_trace(path)) == [(0, 1000), (8, 1050), (16, 1101), (24, 1401), (32, 1801), (36, 1851)]


@pytest.mark.parametrize("compressed", [False, True], ids=["json", "gzip"])
def test_progress_covers_events_after_last_qread(write_trace, qread_events, compressed):
    events = qread_events + [
        {"tid": "axi", "ts": index, "args": {"value": index * 2654435761}} for index in range(20000)
    ]
    path = write_trace(events, compressed)
    percentages = []
    samples = trace.read_trace(path, progress=percentages.append)
    assert [next(samples) for _ in range(6)] == [(0, 1000), (8, 1050), (16, 1101), (24, 1401), (32, 1801), (36, 1851)]
    before_tail = percentages[-1]
    assert list(samples) == []
    assert percentages[0] == 0 and percentages[-1] == 100
    assert percentages == sorted(set(percentages))
    assert any(before_tail < percentage < 100 for percentage in percentages)


@pytest.mark.skipif(not hasattr(os, "mkfifo"), reason="Named pipes are unavailable")
@pytest.mark.parametrize("compressed", [False, True], ids=["json", "gzip"])
@pytest.mark.parametrize("with_overlay", [False, True], ids=["report", "overlay"])
def test_cli_reads_named_pipe(write_trace, qread_events, debug_database, tmp_path, capsys, compressed, with_overlay):
    data = write_trace(qread_events, compressed).read_bytes()
    pipe = tmp_path / ("stream.json.gz" if compressed else "stream.json")
    os.mkfifo(pipe)
    overlay = tmp_path / "cycles.json"
    arguments = [str(pipe), str(debug_database)]
    if with_overlay:
        arguments.extend(["--overlay", str(overlay)])
    with ThreadPoolExecutor(max_workers=1) as executor:
        writer = executor.submit(pipe.write_bytes, data)
        main(arguments)
        writer.result(timeout=5)
    output = capsys.readouterr()
    assert "Sum of attributed cycles: 800." in output.out
    assert "Reading trace" not in output.err
    if with_overlay:
        assert json.loads(overlay.read_text(encoding="utf-8"))["main"]["results"] == {
            "0": {"value": 500},
            "1": {"value": 300},
        }


def test_rejects_qread_reset_after_completed_commands(write_trace, qread_events, debug_database, tmp_path, capsys):
    qread_events.append({"ph": "C", "tid": "qread", "pid": "CC", "ts": 1900, "args": {"qread": 0}})
    path = write_trace(qread_events)
    with pytest.raises(ValueError, match="offsets reset or decrease"):
        analyse(path, debug_database)
    overlay = tmp_path / "cycles.json"
    overlay.write_text("previous results", encoding="utf-8")
    with pytest.raises(SystemExit) as error:
        main([str(path), str(debug_database), "-o", str(overlay)])
    assert error.value.code == 2
    output = capsys.readouterr()
    assert not output.out and "offsets reset or decrease" in output.err
    assert "100%" not in output.err
    assert re.search(r"%\nusage:", output.err)
    assert overlay.read_text(encoding="utf-8") == "previous results"


@pytest.mark.parametrize("compressed", [False, True], ids=["trailing-json", "truncated-gzip"])
def test_rejects_incomplete_or_trailing_data(write_trace, qread_events, debug_database, compressed):
    path = write_trace(qread_events, compressed)
    data = path.read_bytes()
    path.write_bytes(data[:-4] if compressed else data + b"garbage")
    percentages = []
    with pytest.raises(ValueError, match="Cannot read trace"):
        analyse(path, debug_database, progress=percentages.append)
    assert percentages[0] == 0 and 100 not in percentages


@pytest.fixture
def debug_database(tmp_path):
    path = tmp_path / "debug.xml"
    path.write_text(
        '<debug><table name="queue">offset,cmdstream_id,scheduled_id\n8,1,101\n16,1,102\n24,1,103\n</table>'
        '<table name="group">id,group_id\n</table>'
        '<table name="perf">id,name,source_id\n101,"conv, output",1\n102,clamp,2\n103,conv_split,1\n</table>'
        '<table name="source">id,ext_key,ext_subgraph_key,operator\n'
        "1,0,0,Conv2D\n2,1,0,Clamp\n3,-1,-1,Const\n</table>"
        '<table name="tensors">unused</table></debug>',
        encoding="utf-8",
    )
    return path


@pytest.mark.parametrize(
    "old, new, message",
    [
        ('name="queue"', 'name="unknown"', "Missing required debug database tables: queue"),
        ("offset,cmdstream_id,scheduled_id", "offset,cmdstream_id,other", "missing required columns: scheduled_id"),
        ("16,1,102", "16,2,102", "Multiple command streams"),
        ("id,group_id\n", "id,group_id\n102,999\n", "does not follow its parent command"),
    ],
)
def test_rejects_unsupported_database(write_trace, qread_events, debug_database, old, new, message):
    debug_xml = debug_database.read_text(encoding="utf-8")
    debug_database.write_text(debug_xml.replace(old, new), encoding="utf-8")
    with pytest.raises(ValueError, match=message):
        analyse(write_trace(qread_events), debug_database)


def test_analyse_and_cli_preserve_source_identity_and_cycles(
    write_trace, qread_events, debug_database, tmp_path, capsys
):
    path = write_trace(qread_events)
    result = analyse(path, debug_database)
    # Commands 101, 102 and 103 contribute 100, 300 and 400 cycles respectively.
    assert result.operators == (
        OperatorTiming(1, 0, 0, "Conv2D", (101, 103), 500, "attributed"),
        OperatorTiming(2, 1, 0, "Clamp", (102,), 300, "attributed"),
        OperatorTiming(3, None, None, "Const", (), None, "unavailable"),
    )
    assert len(result.diagnostics) == 1 and "1 source operators have no attributed timing" in result.diagnostics[0]
    overlay = tmp_path / "cycles.json"
    main([str(path), str(debug_database), "--overlay", str(overlay)])
    # Result IDs use external model keys rather than database source IDs.
    assert json.loads(overlay.read_text(encoding="utf-8")) == {
        "main": {
            "name": "op_cycles",
            "results": {"0": {"value": 500}, "1": {"value": 300}},
            "gradient": [{"stop": 0, "bgColor": "yellow"}, {"stop": 1, "bgColor": "red"}],
        },
    }
    output = capsys.readouterr()
    assert [re.split(r" {2,}", line.strip()) for line in output.out.splitlines()[2:5]] == [
        ["1", "0", "0", "101, 103", "Conv2D", "500", "62.50%", "attributed"],
        ["2", "0", "1", "102", "Clamp", "300", "37.50%", "attributed"],
        ["3", "-", "-", "-", "Const", "-", "-", "unavailable"],
    ]
    progress, diagnostics = output.err.split("\n", 1)
    assert "Reading trace [" in progress and progress.endswith("100%")
    assert "Reading trace" not in output.out
    assert diagnostics == "".join(f"ethosu-trace: {message}\n" for message in result.diagnostics) + (
        f"ethosu-trace: wrote cycle overlay to {overlay}\n"
    )


@pytest.mark.parametrize(
    "external_key, expected",
    [(1, {"0": {"value": 0}, "1": {"value": 0}}), (-1, {"0": {"value": 0}})],
)
def test_cli_overlay_preserves_zero_cycles_and_omits_unknown_sources(
    write_trace, qread_events, debug_database, tmp_path, external_key, expected
):
    # Every command boundary equals the origin, so both timed sources have zero cycles.
    for event in qread_events[2:]:
        if event["tid"] == "qread" and event["ph"] == "C":
            event["ts"] = 1001
    debug_xml = debug_database.read_text(encoding="utf-8")
    debug_database.write_text(debug_xml.replace("2,1,0,Clamp", f"2,{external_key},0,Clamp"), encoding="utf-8")
    overlay = tmp_path / "cycles.json"
    main([str(write_trace(qread_events)), str(debug_database), "-o", str(overlay)])
    results = json.loads(overlay.read_text(encoding="utf-8"))["main"]["results"]
    assert results == expected


@pytest.mark.parametrize("input_format, node_prefix", [("tflite", ""), ("tosa", "inference/op")])
def test_compilation_metadata_selects_overlay_ids(
    write_trace, qread_events, debug_database, tmp_path, monkeypatch, input_format, node_prefix
):
    from ethosu.vela import vela

    # Supply compiler tables while exercising real format detection, XML writing,
    # analysis and export. The filename deliberately does not identify the format.
    tables = {}
    for table in ET.parse(debug_database).getroot().findall("table"):
        rows = list(csv.reader(io.StringIO(table.text.strip())))
        tables[table.get("name")] = SimpleNamespace(header=rows[0], data=rows[1:])
    compiled = Mock(spec=vela.regor.CompiledRawModel, opt_database=SimpleNamespace(tables=tables))
    compile_model = Mock(return_value=compiled)
    monkeypatch.setattr(vela.regor, "compile", compile_model)
    monkeypatch.setattr(vela.rawdata_writer, "write_rawdata_output_from_model", Mock())
    monkeypatch.setattr(vela.stats_writer, "print_regor_performance_metrics", Mock())

    source = tmp_path / "network & 'quoted'.bin"
    source.write_bytes(b"\x00" * 4 + (b"TOSA" if input_format == "tosa" else b"TFL3"))
    output_dir = tmp_path / "out"
    vela.process_regor(
        SimpleNamespace(system_config="test"), str(source), "ethos-u85-256", "", "", True, str(output_dir), "raw"
    )
    assert compile_model.call_args.args[2] == input_format.upper()
    database = output_dir / f"{source.stem}_debug.xml"
    assert ET.parse(database).getroot().attrib == {
        "source": str(output_dir / source.stem),
        "input_format": input_format,
    }
    trace_file = write_trace(qread_events)
    source.unlink()

    overlay = tmp_path / "cycles.json"
    # The source model is no longer available during export.
    main([str(trace_file), str(database), "-o", str(overlay), "--overlay-graph", "inference"])
    payload = json.loads(overlay.read_text(encoding="utf-8"))
    assert list(payload) == ["inference"]
    assert payload["inference"]["results"] == {
        f"{node_prefix}0": {"value": 500},
        f"{node_prefix}1": {"value": 300},
    }


def test_cli_legacy_tosa_overlay(write_trace, qread_events, debug_database, tmp_path):
    overlay = tmp_path / "cycles.json"
    main([str(write_trace(qread_events)), str(debug_database), "-o", str(overlay), "--overlay-format", "tosa"])
    assert json.loads(overlay.read_text(encoding="utf-8"))["main"]["results"] == {
        "main/op0": {"value": 500},
        "main/op1": {"value": 300},
    }


@pytest.mark.parametrize(
    "metadata, options, message",
    [
        ("tosa", ["--overlay-format", "tflite"], "conflicts with database input_format"),
        ("unknown", [], "Unsupported overlay input format"),
        ("tflite", ["--overlay-graph", ""], "graph name must not be empty"),
    ],
)
def test_cli_rejects_invalid_overlay_mapping(
    write_trace, qread_events, debug_database, tmp_path, capsys, metadata, options, message
):
    debug_xml = debug_database.read_text(encoding="utf-8")
    debug_database.write_text(debug_xml.replace("<debug>", f'<debug input_format="{metadata}">'), encoding="utf-8")
    overlay = tmp_path / "cycles.json"
    overlay.write_text("previous results", encoding="utf-8")
    with pytest.raises(SystemExit) as error:
        main([str(write_trace(qread_events)), str(debug_database), "-o", str(overlay), *options])
    assert error.value.code == 2
    assert message in capsys.readouterr().err
    assert overlay.read_text(encoding="utf-8") == "previous results"


@pytest.mark.parametrize("input_index, alias", [(0, None), (1, None), (0, "symlink"), (1, "hardlink")])
def test_cli_overlay_cannot_overwrite_inputs(
    write_trace, qread_events, debug_database, tmp_path, capsys, input_index, alias
):
    inputs = [write_trace(qread_events), debug_database]
    original = [path.read_bytes() for path in inputs]
    overlay = inputs[input_index]
    if alias:
        overlay = tmp_path / "cycles.json"
        if alias == "symlink":
            try:
                overlay.symlink_to(inputs[input_index])
            except OSError as symlink_error:
                if getattr(symlink_error, "winerror", None) != 1314:
                    raise
                pytest.skip("Symlink creation requires Windows Developer Mode or symlink privileges")
        else:
            overlay.hardlink_to(inputs[input_index])
    with pytest.raises(SystemExit) as error:
        main([str(inputs[0]), str(inputs[1]), "-o", str(overlay)])
    assert error.value.code == 2
    output = capsys.readouterr()
    assert not output.out and "must not overwrite an input file" in output.err
    assert [path.read_bytes() for path in inputs] == original


def test_cli_reports_overlay_write_failure(write_trace, qread_events, debug_database, tmp_path, capsys):
    # An existing directory cannot be used as the overlay file.
    with pytest.raises(SystemExit) as error:
        main([str(write_trace(qread_events)), str(debug_database), "-o", str(tmp_path)])
    assert error.value.code == 2
    output = capsys.readouterr()
    assert not output.out and "error:" in output.err and repr(str(tmp_path)) in output.err


@pytest.mark.parametrize("initial_offset, cycles, status", [(0, 800, "attributed"), (1, None, "partial")])
def test_grouped_commands_and_overlay_with_and_without_origin(
    write_trace, qread_events, debug_database, initial_offset, cycles, status, tmp_path
):
    debug_xml = debug_database.read_text(encoding="utf-8")
    debug_database.write_text(
        debug_xml.replace("id,group_id\n", "id,group_id\n102,101\n"),
        encoding="utf-8",
    )
    qread_events[1]["args"]["qread"] = str(initial_offset)
    path = write_trace(qread_events)
    result = analyse(path, debug_database)
    assert result.operators == (
        OperatorTiming(1, 0, 0, "Conv2D", (101, 103), cycles, status),
        OperatorTiming(2, 1, 0, "Clamp", (102,), None, "grouped"),
        OperatorTiming(3, None, None, "Const", (), None, "unavailable"),
    )
    assert any(
        "DB source ID 2 (Clamp) shares command timing with DB scheduled IDs 101" in message
        and "no separate cycle count" in message
        for message in result.diagnostics
    )
    assert any("DB source ID 1 (Conv2D) has incomplete timing" in message for message in result.diagnostics) == (
        status == "partial"
    )
    overlay = tmp_path / "cycles.json"
    main([str(path), str(debug_database), "-o", str(overlay)])
    payload = json.loads(overlay.read_text(encoding="utf-8"))
    assert payload["main"]["results"] == ({"0": {"value": cycles}} if status == "attributed" else {})


@pytest.mark.parametrize("last_offset, cycles", [(24, None), (32, 800)], ids=["at-last-child", "past-last-child"])
def test_final_group_waits_until_qread_passes_last_child(
    write_trace, qread_events, debug_database, last_offset, cycles
):
    debug_xml = debug_database.read_text(encoding="utf-8")
    debug_database.write_text(debug_xml.replace("id,group_id\n", "id,group_id\n102,101\n103,101\n"), encoding="utf-8")
    events = [
        event
        for event in qread_events
        if event["tid"] != "qread" or event["ph"] == "M" or 4 * int(event["args"]["qread"]) <= last_offset
    ]
    result = analyse(write_trace(events), debug_database)
    assert result.operators[0].cycles == cycles
    assert result.operators[0].status == ("unavailable" if cycles is None else "attributed")


def test_rejects_skipped_command_boundary(write_trace, qread_events, debug_database):
    del qread_events[4]  # Remove the sample at byte offset 16, which ends the first command.
    with pytest.raises(ValueError, match="skips command boundary at byte offset 16"):
        analyse(write_trace(qread_events), debug_database)


@pytest.mark.parametrize("argument, message", [(0, "TRACE must be"), (1, "DEBUG_DB must be")])
def test_cli_rejects_wrong_input_formats(write_trace, qread_events, debug_database, argument, message, capsys):
    inputs = [str(write_trace(qread_events)), str(debug_database)]
    inputs[argument] = str(debug_database.with_suffix(".txt"))
    with pytest.raises(SystemExit) as error:
        main(inputs)
    assert error.value.code == 2
    output = capsys.readouterr()
    assert not output.out and message in output.err


def test_saved_fvp_capture_with_compiler_database(write_trace, tmp_path):
    # Boundary samples and database rows captured on an Ethos-U55 FVP with
    # shared SRAM. Intermediate samples are omitted.
    events = [
        {"name": "qread", "ph": "C", "tid": "qread", "pid": "CC", "ts": timestamp, "args": {"qread": offset}}
        for offset, timestamp in [("0", "3"), ("82", "4238"), ("100", "155506"), ("143", "306048"), ("180", "612687")]
    ]
    database = tmp_path / "debug.xml"
    database.write_text(
        '<debug><table name="queue">offset,cmdstream_id,optimised_id,scheduled_id,hw_op\n'
        "328,1,1059,2272,2\n400,1,1059,2272,2\n572,1,1057,2281,3\n720,1,1055,2289,2\n</table>"
        '<table name="group">id,group_id\n2279,2272\n2287,2281\n</table>'
        '<table name="perf">id,source_id,optimised_id,operator,name,staging_usage,op_cycles,npu_cycles,'
        "mac_count,shram_ac,Sram_ac,OffChipFlash_ac\n"
        "2272,109,1059,Conv2D,aten_clamp_default,553088,303406,303406,10838016,0,264676,85952\n"
        "2279,115,1058,Clamp,aten_clamp_default,0,0,0,0,0,0,0\n"
        "2281,119,1057,DepthwiseConv2D,aten_clamp_default_1,803472,302212,302212,3612672,0,137536,51200\n"
        "2287,125,1056,Clamp,aten_clamp_default_1,0,0,0,0,0,0,0\n"
        "2289,128,1055,Conv2D,aten_convolution_default_2,602704,101056,101056,6422528,0,85848,31360\n</table>"
        '<table name="source">id,operator,kernel_w,kernel_h,ofm_w,ofm_h,ofm_d,ext_key,ext_subgraph_key\n'
        "1,Const,1,1,3,3,3,0,-1\n109,Conv2D,3,3,112,112,32,108,-1\n115,Clamp,1,1,112,112,32,114,-1\n"
        "119,DepthwiseConv2D,3,3,112,112,32,119,-1\n125,Clamp,1,1,112,112,32,125,-1\n"
        "128,Conv2D,1,1,112,112,16,128,-1\n</table></debug>",
        encoding="utf-8",
    )
    result = analyse(write_trace(events), database)
    # With ts - 1 boundaries and origin 3, the repeated 2272 windows contribute
    # 155502 + 150542 = 306044; 2281 contributes 612686 - 306047 = 306639.
    assert result.operators == (
        OperatorTiming(1, 0, None, "Const", (), None, "unavailable"),
        OperatorTiming(109, 108, None, "Conv2D", (2272,), 306044, "attributed"),
        OperatorTiming(115, 114, None, "Clamp", (2279,), None, "grouped"),
        OperatorTiming(119, 119, None, "DepthwiseConv2D", (2281,), 306639, "attributed"),
        OperatorTiming(125, 125, None, "Clamp", (2287,), None, "grouped"),
        OperatorTiming(128, 128, None, "Conv2D", (2289,), None, "unavailable"),
    )
