import json

from cosmosforge.core.k8s.scheduling.trace import (
    ThinkingTokenCoalescer,
    compact_file,
    compacted_prefix_matches,
)


def event(delta, estimate, *, session="s", uuid=None):
    return (
        json.dumps(
            {
                "type": "system",
                "subtype": "thinking_tokens",
                "estimated_tokens": estimate,
                "estimated_tokens_delta": delta,
                "session_id": session,
                "uuid": uuid or f"id-{estimate}",
            },
            separators=(",", ":"),
        ).encode()
        + b"\n"
    )


def test_counter_updates_coalesce_across_chunks_and_keep_other_events():
    first, second = event(2, 2), event(3, 5)
    third = event(4, 9)
    other = b'{"type":"assistant","message":{"id":"m"}}\n'
    source = first + second + other + third + event(7, 16, session="other")
    stream = ThinkingTokenCoalescer()
    out = b"".join(stream.feed(source[i : i + 17]) for i in range(0, len(source), 17))
    out += stream.finish()
    lines = out.splitlines(keepends=True)
    assert len(lines) == 4
    summary = json.loads(lines[0])
    assert summary["estimated_tokens"] == 5
    assert summary["estimated_tokens_delta"] == 5
    assert summary["aggregated_count"] == 2
    assert lines[1] == other
    assert json.loads(lines[2])["estimated_tokens_delta"] == 4
    assert json.loads(lines[3])["session_id"] == "other"
    again = ThinkingTokenCoalescer()
    assert b"".join([again.feed(out), again.finish()]) == out


def test_invalid_and_unterminated_lines_are_preserved():
    bad = b'{"type":"system","subtype":"thinking_tokens","session_id":"s"}\n'
    incomplete = b'{"type":"system","subtype":"thinking_tokens"'
    source = bad + event(1, 1) + incomplete
    stream = ThinkingTokenCoalescer()
    out = stream.feed(source) + stream.finish()
    assert out.startswith(bad)
    assert out.endswith(incomplete)
    assert json.loads(out.splitlines()[1])["estimated_tokens_delta"] == 1


def test_compact_file_is_atomic_and_preserves_non_counter_content(tmp_path):
    source = tmp_path / "source.jsonl"
    destination = tmp_path / "claude-code.partial.jsonl"
    other = b'{"type":"assistant","message":{"id":"m"}}\n'
    source.write_bytes(event(1, 1) + event(2, 3) + other)
    compact_file(source, destination)
    output = destination.read_bytes()
    assert source.read_bytes().count(b"thinking_tokens") == 2
    assert output.count(b"thinking_tokens") == 1
    assert other in output
    assert json.loads(output.splitlines()[0])["aggregated_count"] == 2
    assert not list(tmp_path.glob(".claude-code.partial.jsonl.compact-*"))


def test_compacted_checkpoint_is_checked_against_raw_prefix(tmp_path):
    raw = tmp_path / "claude-code.txt"
    checkpoint = tmp_path / "claude-code.partial.jsonl"
    first = event(1, 1) + event(2, 3)
    boundary = b'{"type":"assistant","message":{"id":"m"}}\n'
    raw.write_bytes(first + boundary + event(4, 7))

    stream = ThinkingTokenCoalescer()
    compacted_prefix = stream.feed(first + boundary) + stream.finish()
    checkpoint.write_bytes(compacted_prefix)
    assert compacted_prefix_matches(checkpoint, raw)

    raw.write_bytes(b'{"type":"assistant","message":{"id":"other"}}\n' + event(4, 7))
    assert not compacted_prefix_matches(checkpoint, raw)


def test_download_completes_split_counter_without_changing_raw_log(tmp_path):
    from cosmosforge.core.k8s.scheduling.agent_exec import share_claude_log

    raw = tmp_path / "claude-code.txt"
    checkpoint = tmp_path / "claude-code.partial.jsonl"
    data = event(1, 1) + event(2, 3) + event(4, 7)
    raw.write_bytes(data)
    checkpoint.write_bytes(data[:-13])
    for _ in range(2):
        share_claude_log(tmp_path)
        assert raw.read_bytes() == data
        assert json.loads(checkpoint.read_bytes())["aggregated_count"] == 3
