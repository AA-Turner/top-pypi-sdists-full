"""Transport reliability tests using the mock host fixture.

Tests spawn the mock_host.py script instead of a real CLI binary to exercise
handshake, timeout, disconnect, reconnect, and notification interleaving scenarios.
"""

from __future__ import annotations

import asyncio
import json
import os
import shlex
import sys
import time
from pathlib import Path

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

import pytest

from superdoc.errors import (
    HOST_DISCONNECTED,
    HOST_HANDSHAKE_FAILED,
    HOST_PROTOCOL_ERROR,
    HOST_QUEUE_FULL,
    HOST_SHUTDOWN_FAILED,
    HOST_TIMEOUT,
    SuperDocError,
)
from superdoc.sdk_policy import SDK_POLICY
from superdoc.transport import (
    DEFAULT_STDOUT_BUFFER_LIMIT_BYTES,
    AsyncHostTransport,
    SyncHostTransport,
)

MOCK_HOST = os.path.join(os.path.dirname(__file__), 'mock_host.py')

# A minimal operation spec for testing.
_TEST_OP = {
    'operationId': 'doc.find',
    'commandTokens': ['doc', 'find'],
    'params': [{'name': 'query', 'kind': 'flag', 'type': 'string'}],
}

_TEST_OPEN_OP = {
    'operationId': 'doc.open',
    'commandTokens': ['open'],
    'params': [{'name': 'doc', 'kind': 'doc', 'type': 'string'}],
}

_AUTH_SENTINEL = 'python-transport-auth-sentinel-135fc8'


@pytest.mark.parametrize('transport_type', [SyncHostTransport, AsyncHostTransport])
def test_default_watchdog_has_host_response_headroom(transport_type):
    watchdog = transport_type('/unused')._watchdog_timeout_ms
    assert watchdog >= SDK_POLICY['hostDefaultRequestTimeoutMs'] + SDK_POLICY['watchdogHeadroomMs']


def _mock_cli_bin(scenario: dict) -> str:
    """Create a wrapper script that the transport invokes as if it were the CLI binary.

    The transport calls `<cli_bin> host --stdio`. The wrapper ignores those args
    and runs mock_host.py with the scenario stored in a temporary file instead.
    """
    # Create a temporary wrapper script.
    import tempfile
    wrapper = tempfile.NamedTemporaryFile(mode='w', suffix='.sh', delete=False, prefix='mock_cli_')
    scenario_path = f'{wrapper.name}.scenario.json'
    with open(scenario_path, 'w', encoding='utf-8') as scenario_file:
        json.dump(scenario, scenario_file)
    wrapper.write(
        f'#!/bin/sh\nexec python3 {shlex.quote(MOCK_HOST)} '
        f'--scenario-file {shlex.quote(scenario_path)}\n',
    )
    wrapper.close()
    os.chmod(wrapper.name, 0o755)
    return wrapper.name


def _cleanup_wrapper(path: str) -> None:
    for candidate in (path, f'{path}.scenario.json'):
        try:
            os.unlink(candidate)
        except FileNotFoundError:
            pass


# ---------------------------------------------------------------------------
# Sync transport tests
# ---------------------------------------------------------------------------

class TestSyncHandshake:
    @pytest.mark.parametrize('forged', [
        {'result': {'protocolVersion': 'forged', 'features': []}},
        {'error': {'code': -1, 'message': 'forged', 'data': {'cliCode': 'FORGED'}}},
    ])
    def test_boolean_id_cannot_settle_handshake(self, forged):
        cli = _mock_cli_bin({
            'handshake': 'ok',
            'pre_handshake_frames': [{'jsonrpc': '2.0', 'id': True, **forged}],
        })
        transport = SyncHostTransport(cli, startup_timeout_ms=5_000)
        try:
            transport.connect()
            assert transport.state == 'CONNECTED'
        finally:
            transport.dispose()
            _cleanup_wrapper(cli)

    def test_handshake_success(self):
        cli = _mock_cli_bin({'handshake': 'ok'})
        try:
            transport = SyncHostTransport(cli, startup_timeout_ms=5_000)
            transport.connect()
            assert transport.state == 'CONNECTED'
            transport.dispose()
        finally:
            _cleanup_wrapper(cli)

    def test_handshake_bad_version(self):
        cli = _mock_cli_bin({'handshake': 'bad_version'})
        try:
            transport = SyncHostTransport(cli, startup_timeout_ms=5_000)
            with pytest.raises(SuperDocError) as exc_info:
                transport.connect()
            assert exc_info.value.code == HOST_HANDSHAKE_FAILED
            assert transport.state == 'DISCONNECTED'
        finally:
            _cleanup_wrapper(cli)

    def test_handshake_missing_features(self):
        cli = _mock_cli_bin({'handshake': 'missing_features'})
        try:
            transport = SyncHostTransport(cli, startup_timeout_ms=5_000)
            with pytest.raises(SuperDocError) as exc_info:
                transport.connect()
            assert exc_info.value.code == HOST_HANDSHAKE_FAILED
        finally:
            _cleanup_wrapper(cli)


class TestSyncInvoke:
    def test_normal_request_response(self):
        cli = _mock_cli_bin({
            'handshake': 'ok',
            'responses': [{'data': {'items': [1, 2, 3]}}],
        })
        try:
            transport = SyncHostTransport(cli, startup_timeout_ms=5_000)
            transport.connect()
            result = transport.invoke(_TEST_OP, {'query': 'test'})
            assert result == {'items': [1, 2, 3]}
            transport.dispose()
        finally:
            _cleanup_wrapper(cli)

    def test_per_open_auth_requires_the_advertised_host_capability(self):
        cli = _mock_cli_bin({
            'handshake': 'old_cli',
            'responses': [{'data': {'contextId': 'must-not-be-consumed'}}],
        })
        try:
            transport = SyncHostTransport(cli, startup_timeout_ms=5_000)
            with pytest.raises(SuperDocError) as exc_info:
                transport.invoke(
                    _TEST_OPEN_OP,
                    {'doc': 'fixture.docx'},
                    collaboration_auth={'type': 'token', 'token': _AUTH_SENTINEL},
                )
            assert exc_info.value.code == 'CAPABILITY_UNSUPPORTED'
            assert _AUTH_SENTINEL not in str(exc_info.value)
            assert transport.invoke(_TEST_OP, {'query': 'test'}) == {
                'contextId': 'must-not-be-consumed',
            }
            transport.dispose()
        finally:
            _cleanup_wrapper(cli)

    def test_per_open_auth_is_rejected_for_other_operations_before_send(self):
        cli = _mock_cli_bin({
            'handshake': 'ok',
            'responses': [{'data': {'notSent': True}}],
        })
        try:
            transport = SyncHostTransport(cli, startup_timeout_ms=5_000)
            with pytest.raises(SuperDocError) as exc_info:
                transport.invoke(
                    _TEST_OP,
                    {'query': 'test'},
                    collaboration_auth={'type': 'token', 'token': _AUTH_SENTINEL},
                )
            assert exc_info.value.code == 'INVALID_ARGUMENT'
            assert transport.invoke(_TEST_OP, {'query': 'test'}) == {'notSent': True}
            transport.dispose()
        finally:
            _cleanup_wrapper(cli)


    def test_cli_error_passthrough(self):
        cli = _mock_cli_bin({
            'handshake': 'ok',
            'responses': [{
                'error': {
                    'code': -32000,
                    'message': 'File not found',
                    'data': {'cliCode': 'FILE_NOT_FOUND', 'message': 'Not found'},
                },
            }],
        })
        try:
            transport = SyncHostTransport(cli, startup_timeout_ms=5_000)
            transport.connect()
            with pytest.raises(SuperDocError) as exc_info:
                transport.invoke(_TEST_OP, {'query': 'test'})
            assert exc_info.value.code == 'FILE_NOT_FOUND'
            transport.dispose()
        finally:
            _cleanup_wrapper(cli)

    def test_notification_interleaving(self):
        """Mock sends a notification before the real response — verify correct routing."""
        cli = _mock_cli_bin({
            'handshake': 'ok',
            'responses': [{
                'notification': {'method': 'event.remoteChange', 'params': {'doc': 'x'}},
                'data': {'found': True},
            }],
        })
        try:
            transport = SyncHostTransport(cli, startup_timeout_ms=5_000)
            transport.connect()
            result = transport.invoke(_TEST_OP, {'query': 'test'})
            assert result == {'found': True}
            transport.dispose()
        finally:
            _cleanup_wrapper(cli)

    def test_malformed_frame_skipped(self):
        """Mock sends malformed JSON before the real response — verify it's skipped."""
        cli = _mock_cli_bin({
            'handshake': 'ok',
            'responses': [{
                'malformed': True,
                'data': {'ok': True},
            }],
        })
        try:
            transport = SyncHostTransport(cli, startup_timeout_ms=5_000)
            transport.connect()
            result = transport.invoke(_TEST_OP, {'query': 'test'})
            assert result == {'ok': True}
            transport.dispose()
        finally:
            _cleanup_wrapper(cli)


class TestSyncTimeout:
    def test_watchdog_timeout(self):
        """Mock delays past watchdog — verify HOST_TIMEOUT."""
        cli = _mock_cli_bin({
            'handshake': 'ok',
            'responses': [{'delay_ms': 5000, 'data': 'too late'}],
        })
        try:
            transport = SyncHostTransport(cli, startup_timeout_ms=5_000, watchdog_timeout_ms=500)
            transport.connect()
            with pytest.raises(SuperDocError) as exc_info:
                transport.invoke(_TEST_OP, {'query': 'test'})
            assert exc_info.value.code == HOST_TIMEOUT
            assert transport.state == 'DISCONNECTED'
        finally:
            _cleanup_wrapper(cli)

    def test_watchdog_bounds_a_write_the_host_never_reads(self):
        cli = _mock_cli_bin({'handshake': 'ok', 'stop_reading_after_handshake': True})
        transport = SyncHostTransport(cli, startup_timeout_ms=5_000, watchdog_timeout_ms=300)
        subscription = transport.subscribe()
        try:
            transport.connect()
            started = time.monotonic()
            with pytest.raises(SuperDocError) as exc_info:
                transport.invoke(_TEST_OP, {'query': 'x' * 4_000_000})
            assert exc_info.value.code == HOST_TIMEOUT
            assert time.monotonic() - started < 5
            assert transport.state == 'DISCONNECTED'
            with pytest.raises(SuperDocError) as disconnected:
                subscription.recv(timeout=1)
            assert disconnected.value.code == HOST_DISCONNECTED
        finally:
            transport.dispose()
            _cleanup_wrapper(cli)


class TestSyncDisconnect:
    def test_host_crash_mid_request(self):
        """Mock crashes during request — verify HOST_DISCONNECTED."""
        cli = _mock_cli_bin({
            'handshake': 'ok',
            'responses': [{'crash': True}],
        })
        try:
            transport = SyncHostTransport(cli, startup_timeout_ms=5_000)
            transport.connect()
            with pytest.raises(SuperDocError) as exc_info:
                transport.invoke(_TEST_OP, {'query': 'test'})
            assert exc_info.value.code == HOST_DISCONNECTED
            assert transport.state == 'DISCONNECTED'
        finally:
            _cleanup_wrapper(cli)

    def test_reconnect_after_failure(self):
        """After a crash, the next invoke() should re-spawn and succeed."""
        # First scenario: crash on first invoke.
        cli1 = _mock_cli_bin({
            'handshake': 'ok',
            'responses': [{'crash': True}],
        })
        try:
            transport = SyncHostTransport(cli1, startup_timeout_ms=5_000)
            transport.connect()
            with pytest.raises(SuperDocError):
                transport.invoke(_TEST_OP, {'query': 'test'})
            assert transport.state == 'DISCONNECTED'
        finally:
            _cleanup_wrapper(cli1)

        # Swap to a working mock for reconnect.
        cli2 = _mock_cli_bin({
            'handshake': 'ok',
            'responses': [{'data': {'reconnected': True}}],
        })
        try:
            transport._cli_bin = cli2
            result = transport.invoke(_TEST_OP, {'query': 'test'})
            assert result == {'reconnected': True}
            assert transport.state == 'CONNECTED'
            transport.dispose()
        finally:
            _cleanup_wrapper(cli2)


@pytest.mark.asyncio
@pytest.mark.parametrize('asynchronous', [False, True], ids=['sync', 'async'])
@pytest.mark.parametrize('forced', [False, True], ids=['nonzero', 'timeout'])
async def test_dispose_reports_unsuccessful_host_exit_after_cleanup(asynchronous, forced, tmp_path):
    scenario = {'shutdown_delay_ms': 30_000} if forced else {'shutdown_exit_code': 17}
    cli = _mock_cli_bin(scenario)
    transport_type = AsyncHostTransport if asynchronous else SyncHostTransport
    env = {'SUPERDOC_CLI_STATE_DIR': str(tmp_path / 'named-state')} if forced else {
        'HOME': str(tmp_path), 'USERPROFILE': str(tmp_path), 'SUPERDOC_CLI_STATE_DIR': '',
    }
    expected_state = tmp_path / ('named-state' if forced else '.superdoc-cli/state/v1')
    transport = transport_type(cli, env=env, shutdown_timeout_ms=100 if forced else 2000)
    try:
        if asynchronous:
            await transport.connect()
        else:
            transport.connect()
        child = transport._process
        with pytest.raises(SuperDocError) as failure:
            if asynchronous:
                await transport.dispose()
            else:
                transport.dispose()
        assert failure.value.code == 'HOST_SHUTDOWN_FAILED'
        if forced:
            assert child.returncode != 0
        else:
            assert child.returncode == 17
        assert Path(failure.value.details['path']) == expected_state
        assert failure.value.details['returncode'] == child.returncode
        assert failure.value.details['timed_out'] is forced
        assert transport.state == 'DISCONNECTED'
        if asynchronous:
            await transport.dispose()
        else:
            transport.dispose()
    finally:
        _cleanup_wrapper(cli)


@pytest.mark.asyncio
@pytest.mark.parametrize('asynchronous', [False, True], ids=['sync', 'async'])
@pytest.mark.parametrize('body_fails', [False, True], ids=['clean-body', 'body-error'])
async def test_context_manager_reports_shutdown_unless_body_already_failed(asynchronous, body_fails):
    from superdoc import AsyncSuperDocClient, SuperDocClient

    cli = _mock_cli_bin({'shutdown_exit_code': 17})
    try:
        with pytest.raises(ValueError if body_fails else SuperDocError) as failure:
            if asynchronous:
                async with AsyncSuperDocClient(env={'SUPERDOC_CLI_BIN': cli}):
                    if body_fails:
                        raise ValueError('body failed')
            else:
                with SuperDocClient(env={'SUPERDOC_CLI_BIN': cli}):
                    if body_fails:
                        raise ValueError('body failed')
        if body_fails:
            assert str(failure.value) == 'body failed'
        else:
            assert failure.value.code == 'HOST_SHUTDOWN_FAILED'
    finally:
        _cleanup_wrapper(cli)


@pytest.mark.asyncio
@pytest.mark.parametrize('asynchronous', [False, True], ids=['sync', 'async'])
async def test_dispose_after_a_reported_disconnect(asynchronous):
    cli = _mock_cli_bin({'responses': [{'crash': True}]})
    transport = (AsyncHostTransport if asynchronous else SyncHostTransport)(cli)
    try:
        with pytest.raises(SuperDocError) as failure:
            if asynchronous:
                await transport.invoke(_TEST_OP, {})
            else:
                transport.invoke(_TEST_OP, {})
        assert failure.value.code == HOST_DISCONNECTED
        if asynchronous:
            await transport.dispose()
        else:
            transport.dispose()
        assert transport.state == 'DISCONNECTED'
    finally:
        _cleanup_wrapper(cli)


def test_sync_dispose_reports_previously_unobserved_host_exit():
    cli = _mock_cli_bin({'responses': [{'data': {}, 'after': {'exit': 17}}]})
    transport = SyncHostTransport(cli)
    try:
        transport.invoke(_TEST_OP, {})
        assert transport._process.wait(timeout=3) == 17
        with pytest.raises(SuperDocError) as failure:
            transport.dispose()
        assert failure.value.code == 'HOST_SHUTDOWN_FAILED'
        assert failure.value.details['returncode'] == 17
        assert transport.state == 'DISCONNECTED'
        transport.dispose()
    finally:
        _cleanup_wrapper(cli)


@pytest.mark.asyncio
@pytest.mark.parametrize('asynchronous', [False, True], ids=['sync', 'async'])
async def test_unknown_state_root_allows_host_start_and_shutdown(asynchronous, monkeypatch):
    if os.name == 'posix':
        import pwd

        def no_home(user_id):
            raise KeyError(user_id)

        monkeypatch.setattr(pwd, 'getpwuid', no_home)
    cli = _mock_cli_bin({'shutdown_exit_code': 17})
    env = {'HOME': '', 'USERPROFILE': '', 'SUPERDOC_CLI_STATE_DIR': ''}
    transport = (AsyncHostTransport if asynchronous else SyncHostTransport)(cli, env=env)
    try:
        if asynchronous:
            await transport.connect()
        else:
            transport.connect()
        with pytest.raises(SuperDocError) as failure:
            if asynchronous:
                await transport.dispose()
            else:
                transport.dispose()
        assert failure.value.code == 'HOST_SHUTDOWN_FAILED'
        assert 'path' not in failure.value.details
    finally:
        _cleanup_wrapper(cli)


class TestSyncDispose:
    def test_graceful_dispose(self):
        cli = _mock_cli_bin({'handshake': 'ok'})
        try:
            transport = SyncHostTransport(cli, startup_timeout_ms=5_000)
            transport.connect()
            assert transport.state == 'CONNECTED'
            transport.dispose()
            assert transport.state == 'DISCONNECTED'
        finally:
            _cleanup_wrapper(cli)

    def test_dispose_idempotent(self):
        cli = _mock_cli_bin({'handshake': 'ok'})
        try:
            transport = SyncHostTransport(cli, startup_timeout_ms=5_000)
            transport.connect()
            transport.dispose()
            transport.dispose()  # Should be no-op.
            assert transport.state == 'DISCONNECTED'
        finally:
            _cleanup_wrapper(cli)

    def test_reuse_after_dispose(self):
        """Call dispose(), then invoke() — verify lazy reconnect works."""
        cli = _mock_cli_bin({
            'handshake': 'ok',
            'responses': [{'data': {'first': True}}, {'data': {'second': True}}],
        })
        try:
            transport = SyncHostTransport(cli, startup_timeout_ms=5_000)
            transport.connect()
            r1 = transport.invoke(_TEST_OP, {'query': 'a'})
            assert r1 == {'first': True}
            transport.dispose()
            assert transport.state == 'DISCONNECTED'
        finally:
            _cleanup_wrapper(cli)

        # After dispose, swap to a fresh mock and invoke again.
        cli2 = _mock_cli_bin({
            'handshake': 'ok',
            'responses': [{'data': {'reused': True}}],
        })
        try:
            transport._cli_bin = cli2
            r2 = transport.invoke(_TEST_OP, {'query': 'b'})
            assert r2 == {'reused': True}
            transport.dispose()
        finally:
            _cleanup_wrapper(cli2)


class TestSyncPartialLine:
    def test_partial_line_buffering(self):
        """Mock writes response in two chunks — verify readline buffers correctly."""
        cli = _mock_cli_bin({
            'handshake': 'ok',
            'responses': [{'partial': True, 'data': {'buffered': True}}],
        })
        try:
            transport = SyncHostTransport(cli, startup_timeout_ms=5_000)
            transport.connect()
            result = transport.invoke(_TEST_OP, {'query': 'test'})
            assert result == {'buffered': True}
            transport.dispose()
        finally:
            _cleanup_wrapper(cli)


class TestSyncLifecycle:
    def test_connect_invoke_dispose(self):
        """Verify the full connect → invoke → dispose cycle leaves state DISCONNECTED."""
        cli = _mock_cli_bin({
            'handshake': 'ok',
            'responses': [{'data': {'x': 1}}],
        })
        try:
            transport = SyncHostTransport(cli, startup_timeout_ms=5_000)
            transport.connect()
            result = transport.invoke(_TEST_OP, {'query': 'q'})
            assert result == {'x': 1}
            transport.dispose()
            assert transport.state == 'DISCONNECTED'
        finally:
            _cleanup_wrapper(cli)


# ---------------------------------------------------------------------------
# Async transport tests
# ---------------------------------------------------------------------------

class TestAsyncHandshake:
    @pytest.mark.asyncio
    @pytest.mark.parametrize('forged', [
        {'result': {'protocolVersion': 'forged', 'features': []}},
        {'error': {'code': -1, 'message': 'forged', 'data': {'cliCode': 'FORGED'}}},
    ])
    async def test_boolean_id_cannot_settle_handshake(self, forged):
        cli = _mock_cli_bin({
            'handshake': 'ok',
            'pre_handshake_frames': [{'jsonrpc': '2.0', 'id': True, **forged}],
        })
        transport = AsyncHostTransport(cli, startup_timeout_ms=5_000)
        try:
            await transport.connect()
            assert transport.state == 'CONNECTED'
        finally:
            await transport.dispose()
            _cleanup_wrapper(cli)

    @pytest.mark.asyncio
    async def test_handshake_success(self):
        cli = _mock_cli_bin({'handshake': 'ok'})
        try:
            transport = AsyncHostTransport(cli, startup_timeout_ms=5_000)
            await transport.connect()
            assert transport.state == 'CONNECTED'
            await transport.dispose()
        finally:
            _cleanup_wrapper(cli)

    @pytest.mark.asyncio
    async def test_handshake_bad_version(self):
        cli = _mock_cli_bin({'handshake': 'bad_version'})
        try:
            transport = AsyncHostTransport(cli, startup_timeout_ms=5_000)
            with pytest.raises(SuperDocError) as exc_info:
                await transport.connect()
            assert exc_info.value.code == HOST_HANDSHAKE_FAILED
            assert transport.state == 'DISCONNECTED'
        finally:
            _cleanup_wrapper(cli)


class TestAsyncInvoke:
    @pytest.mark.asyncio
    async def test_normal_request_response(self):
        cli = _mock_cli_bin({
            'handshake': 'ok',
            'responses': [{'data': {'items': [4, 5, 6]}}],
        })
        try:
            transport = AsyncHostTransport(cli, startup_timeout_ms=5_000)
            await transport.connect()
            result = await transport.invoke(_TEST_OP, {'query': 'test'})
            assert result == {'items': [4, 5, 6]}
            await transport.dispose()
        finally:
            _cleanup_wrapper(cli)

    @pytest.mark.asyncio
    async def test_per_open_auth_requires_the_advertised_host_capability(self):
        cli = _mock_cli_bin({
            'handshake': 'old_cli',
            'responses': [{'data': {'contextId': 'must-not-be-consumed'}}],
        })
        try:
            transport = AsyncHostTransport(cli, startup_timeout_ms=5_000)
            with pytest.raises(SuperDocError) as exc_info:
                await transport.invoke(
                    _TEST_OPEN_OP,
                    {'doc': 'fixture.docx'},
                    collaboration_auth={'type': 'token', 'token': _AUTH_SENTINEL},
                )
            assert exc_info.value.code == 'CAPABILITY_UNSUPPORTED'
            assert _AUTH_SENTINEL not in str(exc_info.value)
            assert await transport.invoke(_TEST_OP, {'query': 'test'}) == {
                'contextId': 'must-not-be-consumed',
            }
            await transport.dispose()
        finally:
            _cleanup_wrapper(cli)

    @pytest.mark.asyncio
    async def test_notification_interleaving(self):
        cli = _mock_cli_bin({
            'handshake': 'ok',
            'responses': [{
                'notification': {'method': 'event.test'},
                'data': {'async_ok': True},
            }],
        })
        try:
            transport = AsyncHostTransport(cli, startup_timeout_ms=5_000)
            await transport.connect()
            result = await transport.invoke(_TEST_OP, {'query': 'test'})
            assert result == {'async_ok': True}
            await transport.dispose()
        finally:
            _cleanup_wrapper(cli)


class TestAsyncTimeout:
    @pytest.mark.asyncio
    async def test_watchdog_timeout(self):
        cli = _mock_cli_bin({
            'handshake': 'ok',
            'responses': [{'delay_ms': 5000, 'data': 'too late'}],
        })
        try:
            transport = AsyncHostTransport(cli, startup_timeout_ms=5_000, watchdog_timeout_ms=500)
            await transport.connect()
            with pytest.raises(SuperDocError) as exc_info:
                await transport.invoke(_TEST_OP, {'query': 'test'})
            assert exc_info.value.code == HOST_TIMEOUT
            assert transport.state == 'DISCONNECTED'
        finally:
            _cleanup_wrapper(cli)


class TestAsyncQueueDepth:
    @pytest.mark.asyncio
    async def test_queue_full(self):
        cli = _mock_cli_bin({
            'handshake': 'ok',
            'responses': [{'delay_ms': 5000, 'data': 'slow'}] * 5,
        })
        try:
            transport = AsyncHostTransport(cli, startup_timeout_ms=5_000, max_queue_depth=2, watchdog_timeout_ms=10_000)
            await transport.connect()

            # Fill the queue with slow requests.
            tasks = [
                asyncio.ensure_future(transport.invoke(_TEST_OP, {'query': f'q{i}'}))
                for i in range(2)
            ]
            # Give the event loop a chance to start the requests.
            await asyncio.sleep(0.1)

            # The third should be rejected.
            with pytest.raises(SuperDocError) as exc_info:
                await transport.invoke(_TEST_OP, {'query': 'overflow'})
            assert exc_info.value.code == HOST_QUEUE_FULL

            # Clean up.
            for t in tasks:
                t.cancel()
            await transport.dispose()
        finally:
            _cleanup_wrapper(cli)


class TestAsyncDisconnect:
    @pytest.mark.asyncio
    async def test_host_crash(self):
        cli = _mock_cli_bin({
            'handshake': 'ok',
            'responses': [{'crash': True}],
        })
        try:
            transport = AsyncHostTransport(cli, startup_timeout_ms=5_000)
            await transport.connect()
            process = transport._process
            assert process is not None
            with pytest.raises(SuperDocError) as exc_info:
                await transport.invoke(_TEST_OP, {'query': 'test'})
            # The reader-loop EOF branch now goes through _schedule_cleanup,
            # which rejects the pending future synchronously enough that the
            # invoke() never has to fall back to the watchdog timeout.
            assert exc_info.value.code == HOST_DISCONNECTED

            # Cleanup must tear the process down — pre-fix, the inline
            # _reject_all_pending + state flip left the process orphaned.
            cleanup_task = transport._cleanup_task
            if cleanup_task is not None:
                await cleanup_task
            assert transport._process is None
            assert transport.state == 'DISCONNECTED'
            await process.wait()
            assert process.returncode is not None
        finally:
            _cleanup_wrapper(cli)

    @pytest.mark.asyncio
    @pytest.mark.parametrize('cancel_during_drain', [False, True])
    async def test_cancelled_request_does_not_mask_a_later_host_failure(
        self, monkeypatch, tmp_path, cancel_during_drain,
    ):
        release = tmp_path / 'exit'
        cli = _mock_cli_bin({
            'handshake': 'ok',
            'responses': [{'release_file': str(release), 'crash': True}],
        })
        transport = AsyncHostTransport(cli)
        request_sent = asyncio.Event()
        try:
            await transport.connect()
            process = transport._process
            reader = transport._reader_task
            assert process is not None and process.stdin is not None and reader is not None
            drain = process.stdin.drain

            async def observe_request():
                await drain()
                request_sent.set()
                if cancel_during_drain:
                    await asyncio.Future()

            monkeypatch.setattr(process.stdin, 'drain', observe_request)
            request = asyncio.create_task(transport.invoke(_TEST_OP, {'query': 'cancelled'}))
            await asyncio.wait_for(request_sent.wait(), timeout=5)
            request.cancel()
            with pytest.raises(asyncio.CancelledError):
                await request
            release.touch()
            await asyncio.wait_for(asyncio.shield(reader), timeout=5)
            with pytest.raises(SuperDocError) as shutdown:
                await transport.dispose()
            assert shutdown.value.code == HOST_SHUTDOWN_FAILED
            assert shutdown.value.details['returncode'] == 1
        finally:
            await transport.dispose()
            _cleanup_wrapper(cli)


class TestAsyncDispose:
    @pytest.mark.asyncio
    @pytest.mark.parametrize(('cancellations', 'exit_code'), [(0, 17), (1, 0), (1, 17), (2, 17)])
    async def test_dispose_waits_for_one_host_exit(self, monkeypatch, cancellations, exit_code):
        cli = _mock_cli_bin({
            'handshake': 'ok',
            'shutdown_delay_ms': 150,
            'shutdown_exit_code': exit_code,
        })
        transport = AsyncHostTransport(cli)
        process_wait_started = asyncio.Event()
        try:
            await transport.connect()
            process = transport._process
            assert process is not None
            wait_for_exit = process.wait

            async def observe_process_wait():
                process_wait_started.set()
                return await wait_for_exit()

            monkeypatch.setattr(process, 'wait', observe_process_wait)
            first = asyncio.create_task(transport.dispose())
            await asyncio.wait_for(process_wait_started.wait(), timeout=5)
            if cancellations:
                for _ in range(cancellations):
                    first.cancel()
                    await asyncio.sleep(0)
                with pytest.raises(asyncio.CancelledError) as cancelled:
                    await first
                if exit_code:
                    shutdown = cancelled.value.__cause__
                    assert isinstance(shutdown, SuperDocError)
                    assert shutdown.code == HOST_SHUTDOWN_FAILED
                    assert shutdown.details['returncode'] == exit_code
            else:
                outcomes = await asyncio.gather(first, transport.dispose(), return_exceptions=True)
                for outcome in outcomes:
                    assert isinstance(outcome, SuperDocError)
                    assert outcome.code == HOST_SHUTDOWN_FAILED
                    assert outcome.details['returncode'] == exit_code
            assert process.returncode == exit_code
            assert transport.state == 'DISCONNECTED'
        finally:
            await transport.dispose()
            _cleanup_wrapper(cli)

    @pytest.mark.asyncio
    async def test_graceful_dispose(self):
        cli = _mock_cli_bin({'handshake': 'ok'})
        try:
            transport = AsyncHostTransport(cli, startup_timeout_ms=5_000)
            await transport.connect()
            assert transport.state == 'CONNECTED'
            await transport.dispose()
            assert transport.state == 'DISCONNECTED'
        finally:
            _cleanup_wrapper(cli)

    @pytest.mark.asyncio
    async def test_reuse_after_dispose(self):
        cli = _mock_cli_bin({
            'handshake': 'ok',
            'responses': [{'data': {'v': 1}}],
        })
        try:
            transport = AsyncHostTransport(cli, startup_timeout_ms=5_000)
            await transport.connect()
            r1 = await transport.invoke(_TEST_OP, {'query': 'a'})
            assert r1 == {'v': 1}
            await transport.dispose()
        finally:
            _cleanup_wrapper(cli)

        cli2 = _mock_cli_bin({
            'handshake': 'ok',
            'responses': [{'data': {'v': 2}}],
        })
        try:
            transport._cli_bin = cli2
            r2 = await transport.invoke(_TEST_OP, {'query': 'b'})
            assert r2 == {'v': 2}
            await transport.dispose()
        finally:
            _cleanup_wrapper(cli2)


class TestAsyncLargeResponse:
    """Responses larger than the StreamReader buffer must not crash the reader."""

    @pytest.mark.asyncio
    async def test_response_above_asyncio_default_streamreader_limit(self):
        big_payload = 'x' * (200 * 1024)
        cli = _mock_cli_bin({
            'handshake': 'ok',
            'responses': [{'data': {'content': big_payload}}],
        })
        try:
            transport = AsyncHostTransport(cli, startup_timeout_ms=5_000)
            await transport.connect()
            result = await transport.invoke(_TEST_OP, {'query': 'big'})
            assert result == {'content': big_payload}
            assert transport.state == 'CONNECTED'
            await transport.dispose()
        finally:
            _cleanup_wrapper(cli)

    @pytest.mark.asyncio
    async def test_response_above_custom_buffer_limit_raises_protocol_error(self):
        # Setting stdout_buffer_limit_bytes below the response size should
        # surface HOST_PROTOCOL_ERROR (actionable) rather than
        # HOST_DISCONNECTED (misleading — the host is still alive), and the
        # error should carry a hint to raise the buffer limit.
        from superdoc.errors import HOST_PROTOCOL_ERROR

        big_payload = 'x' * (200 * 1024)
        cli = _mock_cli_bin({
            'handshake': 'ok',
            'responses': [{'data': {'content': big_payload}}],
        })
        try:
            transport = AsyncHostTransport(
                cli,
                startup_timeout_ms=5_000,
                stdout_buffer_limit_bytes=64 * 1024,
            )
            await transport.connect()
            process = transport._process
            assert process is not None
            with pytest.raises(SuperDocError) as exc_info:
                await transport.invoke(_TEST_OP, {'query': 'big'})
            assert exc_info.value.code == HOST_PROTOCOL_ERROR
            assert 'stdout_buffer_limit_bytes' in str(exc_info.value)

            # The host process must be torn down — not just the transport
            # state flipped to DISCONNECTED. Otherwise dispose() short-circuits
            # and leaves an orphaned host running.
            cleanup_task = transport._cleanup_task
            if cleanup_task is not None:
                await cleanup_task
            assert transport._process is None
            assert transport.state == 'DISCONNECTED'
            # The captured handle should be reaped by _cleanup; await wait()
            # rather than reading returncode to avoid a CI-timing flake if the
            # 2 s wait inside _cleanup didn't finish reaping in time.
            await process.wait()
            assert process.returncode is not None

            # dispose() after an overflow must be a safe no-op: state and
            # process stay as cleanup left them, no exception is raised, and
            # a second dispose() is also safe.
            await transport.dispose()
            assert transport.state == 'DISCONNECTED'
            assert transport._process is None
            await transport.dispose()
            assert transport.state == 'DISCONNECTED'
        finally:
            _cleanup_wrapper(cli)

    @pytest.mark.asyncio
    async def test_client_rejects_a_response_above_its_stdout_buffer_limit(self):
        from superdoc.client import AsyncSuperDocClient

        cli = _mock_cli_bin({
            'handshake': 'ok',
            'responses': [{'data': {'contextId': 'big', 'content': 'x' * (200 * 1024)}}],
        })
        client = AsyncSuperDocClient(env={'SUPERDOC_CLI_BIN': cli}, stdout_buffer_limit_bytes=64 * 1024)
        try:
            with pytest.raises(SuperDocError) as exc_info:
                await client.open({'doc': 'fixture.docx'})
            assert exc_info.value.code == HOST_PROTOCOL_ERROR
            assert 'stdout_buffer_limit_bytes' in str(exc_info.value)
        finally:
            await client.dispose()
            _cleanup_wrapper(cli)


class TestAsyncCleanupLifecycle:
    """Lock down the cleanup-task slot so its load-bearing invariants don't
    silently regress: the dedupe guard, the _stopping suppression branch,
    the _kill_and_reset coordination with reader-triggered cleanup, and the
    _ensure_connected drain that prevents stale cleanup from killing a
    freshly-spawned host.
    """

    @pytest.mark.asyncio
    async def test_schedule_cleanup_dedupe_guard_drops_reentrant_call(self):
        # If a cleanup task is already in flight, a second _schedule_cleanup
        # must NOT replace it — that would cancel the in-flight teardown
        # mid-flight and could leak the host process.
        cli = _mock_cli_bin({'handshake': 'ok'})
        try:
            transport = AsyncHostTransport(cli, startup_timeout_ms=5_000)
            await transport.connect()

            slow = asyncio.create_task(asyncio.sleep(0.5))
            transport._cleanup_task = slow

            transport._schedule_cleanup(
                SuperDocError('second', code=HOST_DISCONNECTED),
            )
            # Slot must still point at the original task — second call dropped.
            assert transport._cleanup_task is slow

            slow.cancel()
            try:
                await slow
            except (asyncio.CancelledError, Exception):
                pass
            transport._cleanup_task = None
            await transport.dispose()
        finally:
            _cleanup_wrapper(cli)

    @pytest.mark.asyncio
    async def test_schedule_cleanup_skipped_when_stopping(self):
        # When `dispose()` is in progress, `_stopping` is set; the production
        # guard inside `_schedule_cleanup` must short-circuit so a reader
        # overflow doesn't race the graceful teardown. (Earlier iterations
        # of this test were tautological because the test re-checked
        # `_stopping` before calling `_schedule_cleanup`. This version calls
        # it unconditionally and asserts the production guard fires.)
        cli = _mock_cli_bin({'handshake': 'ok'})
        try:
            transport = AsyncHostTransport(cli, startup_timeout_ms=5_000)
            await transport.connect()
            transport._stopping = True
            assert transport._cleanup_task is None

            transport._schedule_cleanup(
                SuperDocError('overflow', code=HOST_PROTOCOL_ERROR),
            )
            assert transport._cleanup_task is None
            assert transport.state == 'CONNECTED'

            transport._stopping = False
            await transport.dispose()
        finally:
            _cleanup_wrapper(cli)

    @pytest.mark.asyncio
    async def test_kill_and_reset_awaits_in_flight_cleanup(self):
        # If a reader-triggered cleanup is already running, _kill_and_reset
        # must await it rather than spin up a parallel _cleanup that would
        # race on _reject_all_pending and process.kill.
        cli = _mock_cli_bin({'handshake': 'ok'})
        try:
            transport = AsyncHostTransport(cli, startup_timeout_ms=5_000)
            await transport.connect()

            # Replace _cleanup with a tracking stub so we can count entries
            # and verify the second call observes the first task instead of
            # creating a fresh one. Use Events for deterministic ordering
            # rather than asyncio.sleep(0) (which is implementation-defined
            # under uvloop / Python scheduling changes).
            entry_count = 0
            started = asyncio.Event()
            release = asyncio.Event()
            real_cleanup = transport._cleanup

            async def tracking_cleanup(error):
                nonlocal entry_count
                entry_count += 1
                started.set()
                # First entry blocks until the test releases it; subsequent
                # entries (if any) would race past — failure mode for the bug.
                await release.wait()
                await real_cleanup(error)

            transport._cleanup = tracking_cleanup  # type: ignore[assignment]

            transport._schedule_cleanup(
                SuperDocError('reader-overflow', code=HOST_PROTOCOL_ERROR),
            )
            await asyncio.wait_for(started.wait(), timeout=2.0)
            assert entry_count == 1
            assert transport._cleanup_task is not None
            assert not transport._cleanup_task.done()

            kill_task = asyncio.create_task(transport._kill_and_reset())
            # Give kill_task a chance to enter — but it must NOT start a
            # second _cleanup (which would re-fire `started`).
            await asyncio.sleep(0.05)
            assert entry_count == 1
            assert not kill_task.done()

            release.set()
            await kill_task
            assert entry_count == 1
            assert transport.state == 'DISCONNECTED'
            assert transport._cleanup_task is None
        finally:
            _cleanup_wrapper(cli)

    @pytest.mark.asyncio
    async def test_dispose_waits_for_in_flight_cleanup(self):
        # `dispose()` called while a reader-triggered cleanup is in flight
        # must wait for it to finish, so the caller observes "fully torn
        # down" by the time dispose returns.
        cli = _mock_cli_bin({'handshake': 'ok'})
        try:
            transport = AsyncHostTransport(cli, startup_timeout_ms=5_000)
            await transport.connect()

            started = asyncio.Event()
            release = asyncio.Event()
            real_cleanup = transport._cleanup

            async def slow_cleanup(error):
                started.set()
                await release.wait()
                await real_cleanup(error)

            transport._cleanup = slow_cleanup  # type: ignore[assignment]

            transport._schedule_cleanup(
                SuperDocError('reader-overflow', code=HOST_PROTOCOL_ERROR),
            )
            await asyncio.wait_for(started.wait(), timeout=2.0)
            assert transport.state == 'DISPOSING'

            dispose_task = asyncio.create_task(transport.dispose())
            await asyncio.sleep(0.05)
            # dispose must still be waiting on the cleanup task.
            assert not dispose_task.done()

            release.set()
            await dispose_task
            assert transport.state == 'DISCONNECTED'
            assert transport._process is None
            assert transport._cleanup_task is None
        finally:
            _cleanup_wrapper(cli)

    @pytest.mark.asyncio
    async def test_dispose_waits_for_cleanup_after_state_flips_disconnected(self):
        # `_cleanup()` flips state to DISCONNECTED before awaiting
        # `process.wait()`. dispose() must still wait for that cleanup task
        # instead of short-circuiting and returning while teardown is in
        # flight.
        cli = _mock_cli_bin({'handshake': 'ok'})
        try:
            transport = AsyncHostTransport(cli, startup_timeout_ms=5_000)
            await transport.connect()
            process = transport._process
            assert process is not None

            wait_started = asyncio.Event()
            release = asyncio.Event()
            real_wait = process.wait

            async def slow_wait():
                wait_started.set()
                await release.wait()
                return await real_wait()

            process.wait = slow_wait  # type: ignore[assignment]

            transport._schedule_cleanup(
                SuperDocError('reader-overflow', code=HOST_PROTOCOL_ERROR),
            )
            cleanup_task = transport._cleanup_task
            assert cleanup_task is not None

            await asyncio.wait_for(wait_started.wait(), timeout=2.0)
            assert transport.state == 'DISCONNECTED'
            assert transport._process is None
            assert not cleanup_task.done()

            dispose_task = asyncio.create_task(transport.dispose())
            await asyncio.sleep(0.05)
            assert not dispose_task.done()

            release.set()
            await dispose_task
            assert transport.state == 'DISCONNECTED'
            assert transport._cleanup_task is None
            await process.wait()
            assert process.returncode is not None
        finally:
            _cleanup_wrapper(cli)

    @pytest.mark.asyncio
    async def test_ensure_connected_drains_in_flight_cleanup_before_spawn(self):
        # Round-3 regression: without this drain, `_start_host` reassigns
        # `self._process` while a stale `_cleanup` task is still scheduled;
        # the cleanup then kills the freshly-spawned process.
        cli = _mock_cli_bin({'handshake': 'ok'})
        try:
            transport = AsyncHostTransport(cli, startup_timeout_ms=5_000)
            await transport.connect()
            old_process = transport._process
            assert old_process is not None

            started = asyncio.Event()
            release = asyncio.Event()
            real_cleanup = transport._cleanup

            async def slow_cleanup(error):
                started.set()
                await release.wait()
                await real_cleanup(error)

            transport._cleanup = slow_cleanup  # type: ignore[assignment]

            transport._schedule_cleanup(
                SuperDocError('reader-overflow', code=HOST_PROTOCOL_ERROR),
            )
            await asyncio.wait_for(started.wait(), timeout=2.0)

            connect_task = asyncio.create_task(transport.connect())
            await asyncio.sleep(0.05)
            # connect() must be blocked on the in-flight cleanup, not racing
            # ahead to spawn a fresh process the cleanup would then kill.
            assert not connect_task.done()

            release.set()
            await connect_task
            new_process = transport._process
            assert new_process is not None
            assert new_process is not old_process
            # The fresh process must NOT have been killed by the stale cleanup.
            assert new_process.returncode is None
            assert transport.state == 'CONNECTED'
            await transport.dispose()
        finally:
            _cleanup_wrapper(cli)

    @pytest.mark.asyncio
    async def test_kill_and_reset_caller_cancellation_does_not_cancel_cleanup(self):
        # Round-3 regression: without `asyncio.shield`, cancelling the
        # awaiter of `_kill_and_reset` propagates into the cleanup task,
        # interrupting it mid-flight before `_process` is fully reaped and
        # leaving state wedged in DISPOSING.
        cli = _mock_cli_bin({'handshake': 'ok'})
        try:
            transport = AsyncHostTransport(cli, startup_timeout_ms=5_000)
            await transport.connect()

            started = asyncio.Event()
            release = asyncio.Event()
            real_cleanup = transport._cleanup

            async def slow_cleanup(error):
                started.set()
                try:
                    await release.wait()
                except asyncio.CancelledError:
                    # If shield works, this should NOT fire. Re-raise so the
                    # test's assertion catches the regression.
                    raise
                await real_cleanup(error)

            transport._cleanup = slow_cleanup  # type: ignore[assignment]

            kill_task = asyncio.create_task(transport._kill_and_reset())
            await asyncio.wait_for(started.wait(), timeout=2.0)

            kill_task.cancel()
            with pytest.raises(asyncio.CancelledError):
                await kill_task

            # Cleanup must keep running despite kill_task being cancelled.
            assert transport._cleanup_task is not None
            assert not transport._cleanup_task.done()

            release.set()
            await transport._cleanup_task
            assert transport.state == 'DISCONNECTED'
            assert transport._process is None
            assert transport._cleanup_task is None
        finally:
            _cleanup_wrapper(cli)


class TestAsyncOverflowConcurrency:
    """Concurrency scenarios for the buffer-overflow path."""

    @pytest.mark.asyncio
    async def test_overflow_rejects_all_pending_invokes(self):
        # Codex/Opus round-3 gap: every pending future must be rejected with
        # HOST_PROTOCOL_ERROR — not just the one whose response overflowed.
        # A regression where _reject_all_pending only rejects pending[msg.id]
        # would silently leave concurrent callers hanging until watchdog.
        big_payload = 'x' * (200 * 1024)
        cli = _mock_cli_bin({
            'handshake': 'ok',
            'responses': [
                {'data': {'content': big_payload}},
                {'data': {'v': 2}},
                {'data': {'v': 3}},
            ],
        })
        try:
            transport = AsyncHostTransport(
                cli,
                startup_timeout_ms=5_000,
                stdout_buffer_limit_bytes=64 * 1024,
                watchdog_timeout_ms=10_000,
            )
            await transport.connect()
            tasks = [
                asyncio.ensure_future(transport.invoke(_TEST_OP, {'query': f'q{i}'}))
                for i in range(3)
            ]
            results = await asyncio.gather(*tasks, return_exceptions=True)
            assert all(isinstance(r, SuperDocError) for r in results), results
            assert all(r.code == HOST_PROTOCOL_ERROR for r in results)
            # Every error must carry the actionable hint, not just the first.
            assert all('stdout_buffer_limit_bytes' in str(r) for r in results)
            assert transport.state == 'DISCONNECTED'
            await transport.dispose()
        finally:
            _cleanup_wrapper(cli)

    @pytest.mark.asyncio
    async def test_reconnect_after_buffer_overflow(self):
        # Sync transport has test_reconnect_after_failure; async previously
        # only had reconnect-after-explicit-dispose. After reader-triggered
        # cleanup the transport must be reusable for a fresh invoke without
        # leaving _cleanup_task / _connecting / _process in a wedged state.
        cli1 = _mock_cli_bin({
            'handshake': 'ok',
            'responses': [{'data': {'content': 'x' * (200 * 1024)}}],
        })
        transport = None
        try:
            transport = AsyncHostTransport(
                cli1,
                startup_timeout_ms=5_000,
                stdout_buffer_limit_bytes=64 * 1024,
            )
            await transport.connect()
            with pytest.raises(SuperDocError) as exc_info:
                await transport.invoke(_TEST_OP, {'query': 'big'})
            assert exc_info.value.code == HOST_PROTOCOL_ERROR
            cleanup_task = transport._cleanup_task
            if cleanup_task is not None:
                await cleanup_task
            assert transport.state == 'DISCONNECTED'
            assert transport._cleanup_task is None
        finally:
            _cleanup_wrapper(cli1)

        cli2 = _mock_cli_bin({
            'handshake': 'ok',
            'responses': [{'data': {'v': 'reconnected'}}],
        })
        try:
            # Reuse the transport — point at a healthy host with default buffer.
            transport._cli_bin = cli2
            transport._stdout_buffer_limit_bytes = DEFAULT_STDOUT_BUFFER_LIMIT_BYTES
            result = await transport.invoke(_TEST_OP, {'query': 'again'})
            assert result == {'v': 'reconnected'}
            assert transport.state == 'CONNECTED'
            await transport.dispose()
        finally:
            _cleanup_wrapper(cli2)
