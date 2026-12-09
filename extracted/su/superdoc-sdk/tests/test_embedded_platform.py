from __future__ import annotations

import os
import stat
import tempfile
import time
import unittest
from pathlib import Path

from superdoc import AsyncSuperDocClient, SuperDocClient
from superdoc.embedded_platform import ensure_executable
from superdoc.errors import SuperDocError
from superdoc.transport import build_host_environment, validate_host_heap_size_mb


def _metadata(path: Path) -> tuple[int, int]:
    info = path.stat()
    return stat.S_IMODE(info.st_mode), info.st_ctime_ns


@unittest.skipIf(os.name == 'nt', 'execute bits are POSIX-only')
class EnsureExecutableTests(unittest.TestCase):
    def setUp(self) -> None:
        self._directory = tempfile.TemporaryDirectory()
        self.addCleanup(self._directory.cleanup)

    def _binary_with_mode(self, mode: int) -> Path:
        binary = Path(self._directory.name) / f'superdoc-{mode:o}'
        binary.write_bytes(b'#!/bin/sh\n')
        binary.chmod(mode)
        # ctime has coarse resolution on some filesystems; a write after this
        # pause is guaranteed to land on a later timestamp.
        time.sleep(0.02)
        return binary

    def test_leaves_an_executable_binary_untouched(self) -> None:
        for mode in (0o755, 0o700, 0o555, 0o777):
            with self.subTest(mode=oct(mode)):
                binary = self._binary_with_mode(mode)
                before = _metadata(binary)

                ensure_executable(str(binary))

                self.assertEqual(_metadata(binary), before)

    def test_adds_only_the_execute_bits(self) -> None:
        for mode, repaired in ((0o644, 0o755), (0o600, 0o711), (0o640, 0o751)):
            with self.subTest(mode=oct(mode)):
                binary = self._binary_with_mode(mode)
                _, ctime_before = _metadata(binary)

                ensure_executable(str(binary))

                repaired_mode, ctime_after = _metadata(binary)
                self.assertEqual(repaired_mode, repaired)
                self.assertNotEqual(ctime_after, ctime_before)

    def test_does_not_raise_when_the_binary_cannot_be_prepared(self) -> None:
        ensure_executable(str(Path(self._directory.name) / 'missing' / 'superdoc'))


class BuildHostEnvironmentTest(unittest.TestCase):
    def test_passes_environments_through_without_a_heap_size(self) -> None:
        self.assertEqual(
            build_host_environment({'PATH': '/bin'}, {'TOKEN': 'a'}, None),
            {'PATH': '/bin', 'TOKEN': 'a'},
        )

    def test_sets_the_heap_size_in_bytes(self) -> None:
        self.assertEqual(
            build_host_environment({'PATH': '/bin'}, {}, 1024),
            {'PATH': '/bin', 'BUN_JSC_forceRAMSize': '1073741824'},
        )

    def test_keeps_a_heap_size_the_client_env_sets(self) -> None:
        self.assertEqual(
            build_host_environment({}, {'BUN_JSC_forceRAMSize': '536870912'}, 1024),
            {'BUN_JSC_forceRAMSize': '536870912'},
        )

    def test_keeps_a_heap_size_the_inherited_environment_sets(self) -> None:
        self.assertEqual(
            build_host_environment({'BUN_JSC_forceRAMSize': '2147483648'}, {}, 1024),
            {'BUN_JSC_forceRAMSize': '2147483648'},
        )

    def test_rewrites_a_differently_cased_heap_size_to_the_exact_name_on_windows(self) -> None:
        self.assertEqual(
            build_host_environment({'BUN_JSC_FORCERAMSIZE': '536870912'}, {}, 1024, windows=True),
            {'BUN_JSC_forceRAMSize': '536870912'},
        )
        self.assertEqual(
            build_host_environment(
                {'BUN_JSC_FORCERAMSIZE': '2147483648'}, {'bun_jsc_forceramsize': '536870912'}, 1024, windows=True,
            ),
            {'BUN_JSC_forceRAMSize': '536870912'},
        )

    def test_treats_a_differently_cased_name_as_different_outside_windows(self) -> None:
        self.assertEqual(
            build_host_environment({'BUN_JSC_FORCERAMSIZE': '536870912'}, {}, 1024, windows=False),
            {'BUN_JSC_FORCERAMSIZE': '536870912', 'BUN_JSC_forceRAMSize': '1073741824'},
        )


class ValidateHostHeapSizeTest(unittest.TestCase):
    def test_accepts_unset_and_in_range_integers(self) -> None:
        for value in (None, 128, 1024, 1_048_576):
            validate_host_heap_size_mb(value)

    def test_rejects_out_of_range_and_non_integer_sizes(self) -> None:
        for value in (0, 127, 1_048_577, 512.5, True, '1024', -1024):
            with self.subTest(value=value):
                with self.assertRaises(SuperDocError) as raised:
                    validate_host_heap_size_mb(value)
                self.assertEqual(raised.exception.code, 'INVALID_ARGUMENT')
                self.assertEqual(raised.exception.details, {'hostHeapSizeMb': value})

    def test_clients_reject_an_invalid_size_when_created(self) -> None:
        for client_type in (SuperDocClient, AsyncSuperDocClient):
            with self.subTest(client=client_type.__name__):
                with self.assertRaises(SuperDocError) as raised:
                    client_type(env={'SUPERDOC_CLI_BIN': '/unused'}, host_heap_size_mb=64)
                self.assertEqual(raised.exception.code, 'INVALID_ARGUMENT')


if __name__ == '__main__':
    unittest.main()
