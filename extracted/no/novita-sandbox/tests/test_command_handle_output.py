import asyncio
import time
from typing import AsyncGenerator, Generator, Iterable, List, Optional, Tuple

import pytest

from novita_sandbox.core.envd.process import process_pb2
from novita_sandbox.core.sandbox.commands.command_handle import (
    CommandExitException,
)
from novita_sandbox.core.sandbox_async.commands.command_handle import (
    AsyncCommandHandle,
)
from novita_sandbox.core.sandbox_sync.commands.command_handle import (
    CommandHandle,
)


def _data_event(
    *,
    stdout: Optional[bytes] = None,
    stderr: Optional[bytes] = None,
    pty: Optional[bytes] = None,
) -> process_pb2.StartResponse:
    return process_pb2.StartResponse(
        event=process_pb2.ProcessEvent(
            data=process_pb2.ProcessEvent.DataEvent(
                stdout=stdout,
                stderr=stderr,
                pty=pty,
            )
        )
    )


def _end_event(
    exit_code: int = 0,
    error: Optional[str] = None,
) -> process_pb2.StartResponse:
    return process_pb2.StartResponse(
        event=process_pb2.ProcessEvent(
            end=process_pb2.ProcessEvent.EndEvent(
                exit_code=exit_code,
                error=error,
            )
        )
    )


def _sync_stream(
    events: Iterable[process_pb2.StartResponse],
) -> Generator[process_pb2.StartResponse, None, None]:
    yield from events


async def _async_stream(
    events: Iterable[process_pb2.StartResponse],
) -> AsyncGenerator[process_pb2.StartResponse, None]:
    for event in events:
        yield event


async def _async_kill_true() -> bool:
    return True


def test_sync_interleaved_stdout_stderr_and_callbacks():
    events = [
        _data_event(stdout=b"out-1\n"),
        _data_event(stderr=b"err-1\n"),
        _data_event(stdout=b"out-2\n"),
        _data_event(stderr=b"err-2\n"),
        _end_event(exit_code=0),
    ]
    seen_out: List[str] = []
    seen_err: List[str] = []

    handle = CommandHandle(
        pid=42,
        handle_kill=lambda: True,
        events=_sync_stream(events),
    )
    result = handle.wait(on_stdout=seen_out.append, on_stderr=seen_err.append)

    assert result.exit_code == 0
    assert result.stdout == "out-1\nout-2\n"
    assert result.stderr == "err-1\nerr-2\n"
    assert seen_out == ["out-1\n", "out-2\n"]
    assert seen_err == ["err-1\n", "err-2\n"]
    # Chunk buffers are cleared after end event, while properties still return full output.
    assert handle._stdout_chunks == []
    assert handle._stderr_chunks == []
    assert handle._stdout == "out-1\nout-2\n"
    assert handle._stderr == "err-1\nerr-2\n"


async def test_async_interleaved_stdout_stderr_and_callbacks():
    events = [
        _data_event(stdout=b"out-1\n"),
        _data_event(stderr=b"err-1\n"),
        _data_event(stdout=b"out-2\n"),
        _data_event(stderr=b"err-2\n"),
        _end_event(exit_code=0),
    ]
    seen_out: List[str] = []
    seen_err: List[str] = []

    async def on_err(chunk: str) -> None:
        seen_err.append(chunk)

    handle = AsyncCommandHandle(
        pid=42,
        handle_kill=_async_kill_true,
        events=_async_stream(events),
        on_stdout=seen_out.append,
        on_stderr=on_err,
    )
    result = await handle.wait()

    assert result.exit_code == 0
    assert result.stdout == "out-1\nout-2\n"
    assert result.stderr == "err-1\nerr-2\n"
    assert seen_out == ["out-1\n", "out-2\n"]
    assert seen_err == ["err-1\n", "err-2\n"]
    assert handle._stdout_chunks == []
    assert handle._stderr_chunks == []
    assert handle.stdout == "out-1\nout-2\n"
    assert handle.stderr == "err-1\nerr-2\n"
    assert handle.exit_code == 0


def test_sync_pty_output():
    events = [
        _data_event(pty=b"\x1b[32mhello"),
        _data_event(pty=b" pty\x1b[0m"),
        _end_event(exit_code=0),
    ]
    seen_pty: List[bytes] = []

    handle = CommandHandle(
        pid=7,
        handle_kill=lambda: True,
        events=_sync_stream(events),
    )
    result = handle.wait(on_pty=seen_pty.append)

    assert seen_pty == [b"\x1b[32mhello", b" pty\x1b[0m"]
    assert result.stdout == ""
    assert result.stderr == ""
    assert result.exit_code == 0


async def test_async_pty_output():
    events = [
        _data_event(pty=b"\x1b[32mhello"),
        _data_event(pty=b" pty\x1b[0m"),
        _end_event(exit_code=0),
    ]
    seen_pty: List[bytes] = []

    handle = AsyncCommandHandle(
        pid=7,
        handle_kill=_async_kill_true,
        events=_async_stream(events),
        on_pty=seen_pty.append,
    )
    result = await handle.wait()

    assert seen_pty == [b"\x1b[32mhello", b" pty\x1b[0m"]
    assert result.stdout == ""
    assert result.stderr == ""
    assert result.exit_code == 0


def test_sync_multibyte_utf8_across_chunks_and_trailing_incomplete():
    # "你好🚀" is 3 + 3 + 4 = 10 UTF-8 bytes; split across 1-byte and 2-byte chunks.
    encoded = "你好🚀".encode("utf-8")
    err_encoded = "错误⚠️".encode("utf-8")
    events = [
        _data_event(stdout=encoded[:2]),
        _data_event(stdout=encoded[2:5]),
        _data_event(stdout=encoded[5:8]),
        _data_event(stdout=encoded[8:]),
        _data_event(stderr=err_encoded[:1]),
        _data_event(stderr=err_encoded[1:4]),
        _data_event(stderr=err_encoded[4:]),
        _end_event(exit_code=0),
    ]
    seen_out: List[str] = []
    seen_err: List[str] = []

    handle = CommandHandle(
        pid=1,
        handle_kill=lambda: True,
        events=_sync_stream(events),
    )
    result = handle.wait(on_stdout=seen_out.append, on_stderr=seen_err.append)

    assert result.stdout == "你好🚀"
    assert result.stderr == "错误⚠️"
    assert "".join(seen_out) == "你好🚀"
    assert "".join(seen_err) == "错误⚠️"

    # Trailing incomplete UTF-8 sequence must be flushed as replacement char on end.
    incomplete_events = [
        _data_event(stdout=b"ok\xe4\xb8"),
        _data_event(stderr=b"err\xf0\x9f"),
        _end_event(exit_code=0),
    ]
    flushed_out: List[str] = []
    flushed_err: List[str] = []
    handle2 = CommandHandle(
        pid=2,
        handle_kill=lambda: True,
        events=_sync_stream(incomplete_events),
    )
    result2 = handle2.wait(on_stdout=flushed_out.append, on_stderr=flushed_err.append)
    assert result2.stdout == "ok\ufffd"
    assert result2.stderr == "err\ufffd"
    assert "".join(flushed_out) == "ok\ufffd"
    assert "".join(flushed_err) == "err\ufffd"


async def test_async_multibyte_utf8_across_chunks_and_trailing_incomplete():
    encoded = "你好🚀".encode("utf-8")
    err_encoded = "错误⚠️".encode("utf-8")
    events = [
        _data_event(stdout=encoded[:2]),
        _data_event(stdout=encoded[2:5]),
        _data_event(stdout=encoded[5:8]),
        _data_event(stdout=encoded[8:]),
        _data_event(stderr=err_encoded[:1]),
        _data_event(stderr=err_encoded[1:4]),
        _data_event(stderr=err_encoded[4:]),
        _end_event(exit_code=0),
    ]
    seen_out: List[str] = []
    seen_err: List[str] = []

    handle = AsyncCommandHandle(
        pid=1,
        handle_kill=_async_kill_true,
        events=_async_stream(events),
        on_stdout=seen_out.append,
        on_stderr=seen_err.append,
    )
    result = await handle.wait()

    assert result.stdout == "你好🚀"
    assert result.stderr == "错误⚠️"
    assert "".join(seen_out) == "你好🚀"
    assert "".join(seen_err) == "错误⚠️"

    incomplete_events = [
        _data_event(stdout=b"ok\xe4\xb8"),
        _data_event(stderr=b"err\xf0\x9f"),
        _end_event(exit_code=0),
    ]
    flushed_out: List[str] = []
    flushed_err: List[str] = []
    handle2 = AsyncCommandHandle(
        pid=2,
        handle_kill=_async_kill_true,
        events=_async_stream(incomplete_events),
        on_stdout=flushed_out.append,
        on_stderr=flushed_err.append,
    )
    result2 = await handle2.wait()
    assert result2.stdout == "ok\ufffd"
    assert result2.stderr == "err\ufffd"
    assert "".join(flushed_out) == "ok\ufffd"
    assert "".join(flushed_err) == "err\ufffd"


def test_sync_repeated_wait():
    events = [
        _data_event(stdout=b"hello"),
        _data_event(stderr=b"warn"),
        _end_event(exit_code=0),
    ]
    handle = CommandHandle(
        pid=1,
        handle_kill=lambda: True,
        events=_sync_stream(events),
    )

    first = handle.wait()
    second = handle.wait()

    assert first is second
    assert second.stdout == "hello"
    assert second.stderr == "warn"
    assert handle._stdout == "hello"
    assert handle._stderr == "warn"


async def test_async_repeated_wait():
    events = [
        _data_event(stdout=b"hello"),
        _data_event(stderr=b"warn"),
        _end_event(exit_code=0),
    ]
    handle = AsyncCommandHandle(
        pid=1,
        handle_kill=_async_kill_true,
        events=_async_stream(events),
    )

    first = await handle.wait()
    second = await handle.wait()

    assert first is second
    assert second.stdout == "hello"
    assert second.stderr == "warn"
    assert handle.stdout == "hello"
    assert handle.stderr == "warn"


def test_sync_nonzero_exit_code_raises_and_preserves_output():
    events = [
        _data_event(stdout=b"partial stdout"),
        _data_event(stderr=b"fatal error"),
        _end_event(exit_code=2, error="exit status 2"),
    ]
    handle = CommandHandle(
        pid=9,
        handle_kill=lambda: True,
        events=_sync_stream(events),
    )

    with pytest.raises(CommandExitException) as exc_info:
        handle.wait()

    exc = exc_info.value
    assert exc.exit_code == 2
    assert exc.error == "exit status 2"
    assert exc.stdout == "partial stdout"
    assert exc.stderr == "fatal error"

    # Second wait() must still raise with the same stdout/stderr.
    with pytest.raises(CommandExitException) as exc_info_2:
        handle.wait()
    assert exc_info_2.value.stdout == "partial stdout"
    assert exc_info_2.value.stderr == "fatal error"


async def test_async_nonzero_exit_code_raises_and_preserves_output():
    events = [
        _data_event(stdout=b"partial stdout"),
        _data_event(stderr=b"fatal error"),
        _end_event(exit_code=2, error="exit status 2"),
    ]
    handle = AsyncCommandHandle(
        pid=9,
        handle_kill=_async_kill_true,
        events=_async_stream(events),
    )

    with pytest.raises(CommandExitException) as exc_info:
        await handle.wait()

    exc = exc_info.value
    assert exc.exit_code == 2
    assert exc.error == "exit status 2"
    assert exc.stdout == "partial stdout"
    assert exc.stderr == "fatal error"
    assert handle.stdout == "partial stdout"
    assert handle.stderr == "fatal error"

    # Second wait() must still raise with the same stdout/stderr.
    with pytest.raises(CommandExitException) as exc_info_2:
        await handle.wait()
    assert exc_info_2.value.stdout == "partial stdout"
    assert exc_info_2.value.stderr == "fatal error"


def test_sync_empty_output():
    handle = CommandHandle(
        pid=1,
        handle_kill=lambda: True,
        events=_sync_stream([_end_event(exit_code=0)]),
    )
    result = handle.wait()

    assert result.stdout == ""
    assert result.stderr == ""
    assert result.exit_code == 0
    assert handle._stdout == ""
    assert handle._stderr == ""


async def test_async_empty_output():
    handle = AsyncCommandHandle(
        pid=1,
        handle_kill=_async_kill_true,
        events=_async_stream([_end_event(exit_code=0)]),
    )
    result = await handle.wait()

    assert result.stdout == ""
    assert result.stderr == ""
    assert result.exit_code == 0
    assert handle.stdout == ""
    assert handle.stderr == ""


def test_sync_iteration_and_kill_before_end():
    killed = False

    def kill() -> bool:
        nonlocal killed
        killed = True
        return True

    events = [
        _data_event(stdout=b"chunk-1"),
        _data_event(stderr=b"err-1"),
        _data_event(stdout=b"chunk-2"),
        _end_event(exit_code=0),
    ]
    handle = CommandHandle(
        pid=10,
        handle_kill=kill,
        events=_sync_stream(events),
    )

    collected: List[Tuple[Optional[str], Optional[str], Optional[bytes]]] = []
    for item in handle:
        collected.append(item)
        if len(collected) == 2:
            assert handle._stdout == "chunk-1"
            assert handle._stderr == "err-1"
            assert handle.kill() is True
            assert killed is True
            break

    # Remaining events can still be drained via wait().
    result = handle.wait()
    assert result.stdout == "chunk-1chunk-2"
    assert result.stderr == "err-1"


async def test_async_stdout_stderr_readable_during_streaming_and_after_kill():
    ready = asyncio.Event()
    release = asyncio.Event()

    async def gated_stream() -> AsyncGenerator[process_pb2.StartResponse, None]:
        yield _data_event(stdout=b"line-1\n")
        yield _data_event(stderr=b"warn-1\n")
        ready.set()
        await release.wait()
        yield _data_event(stdout=b"line-2\n")
        yield _end_event(exit_code=0)

    handle = AsyncCommandHandle(
        pid=11,
        handle_kill=_async_kill_true,
        events=gated_stream(),
    )

    await ready.wait()
    # Allow background task to process the yielded events before checking.
    await asyncio.sleep(0)
    assert handle.stdout == "line-1\n"
    assert handle.stderr == "warn-1\n"
    assert handle.exit_code is None
    assert await handle.kill() is True

    release.set()
    result = await handle.wait()
    assert result.stdout == "line-1\nline-2\n"
    assert result.stderr == "warn-1\n"
    assert handle.stdout == "line-1\nline-2\n"
    assert handle.stderr == "warn-1\n"


def test_sync_many_small_chunks_linear_performance():
    n_chunks = 20_000
    chunk = b"x" * 4096

    def stream() -> Generator[process_pb2.StartResponse, None, None]:
        for _ in range(n_chunks):
            yield _data_event(stdout=chunk)
        yield _end_event(exit_code=0)

    t0 = time.perf_counter()
    handle = CommandHandle(pid=1, handle_kill=lambda: True, events=stream())
    result = handle.wait()
    elapsed = time.perf_counter() - t0

    assert len(result.stdout) == n_chunks * len(chunk)
    # Quadratic accumulation on 20k x 4 KiB (~80 MiB) takes >60s; linear takes <0.5s.
    assert elapsed < 5.0, f"CommandHandle.wait() took too long: {elapsed:.2f}s"


async def test_async_many_small_chunks_linear_performance():
    n_chunks = 20_000
    chunk = b"x" * 4096

    async def stream() -> AsyncGenerator[process_pb2.StartResponse, None]:
        for _ in range(n_chunks):
            yield _data_event(stdout=chunk)
        yield _end_event(exit_code=0)

    t0 = time.perf_counter()
    handle = AsyncCommandHandle(
        pid=1,
        handle_kill=_async_kill_true,
        events=stream(),
    )
    result = await handle.wait()
    elapsed = time.perf_counter() - t0

    assert len(result.stdout) == n_chunks * len(chunk)
    # Quadratic accumulation on 20k x 4 KiB (~80 MiB) takes >60s; linear takes <0.5s.
    assert elapsed < 5.0, f"AsyncCommandHandle.wait() took too long: {elapsed:.2f}s"
