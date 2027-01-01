"""Versioned network isolation installed before executing task commands."""

import os
import subprocess
import tempfile
from functools import cache
from pathlib import Path


@cache
def guard_binary():
    """Build a private static binary from this release's source, once per process."""
    source = Path(__file__).with_name('guard.c')
    with tempfile.TemporaryDirectory(prefix='cf-network-guard-') as directory:
        binary = Path(directory) / 'cf-no-network'
        subprocess.run([os.environ.get('CC', 'cc'), '-O2', '-Wall', '-Werror', '-static',
                        str(source), '-o', str(binary)], check=True, capture_output=True, timeout=60)
        return binary.read_bytes()


async def install_guard(call, pod):
    import asyncio

    binary = await asyncio.to_thread(guard_binary)
    await call(['exec', '-i', pod, '--', '/bin/sh', '-ec',
                'mkdir -p /opt/cosmosforge; cat > /opt/cosmosforge/no-network; '
                'chmod 755 /opt/cosmosforge/no-network'], data=binary)
