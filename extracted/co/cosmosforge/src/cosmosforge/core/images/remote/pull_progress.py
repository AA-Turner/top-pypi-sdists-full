"""Capture Docker's layer progress while keeping existing pull timeouts."""

import errno
import os
import re
import selectors
import subprocess
from time import monotonic

from cosmosforge.core.images.policy.gpu import _stop

_ANSI = re.compile(rb"\x1b\[[0-?]*[ -/]*[@-~]")


def docker_pull(args, stream, *, env, timeout):
    try:
        reader, writer = os.openpty()
    except OSError:
        return subprocess.run(args, stdout=stream, stderr=subprocess.STDOUT,
                              env=env, timeout=timeout, check=False)
    deadline = monotonic() + timeout
    try:
        try:
            proc = subprocess.Popen(args, stdout=writer, stderr=writer, env=env, start_new_session=True)
        finally:
            os.close(writer)
        with proc, selectors.DefaultSelector() as selector:
            selector.register(reader, selectors.EVENT_READ)
            carry = b""
            try:
                while True:
                    remaining = deadline - monotonic()
                    if remaining <= 0 or not selector.select(remaining):
                        raise subprocess.TimeoutExpired(args, timeout)
                    try:
                        chunk = os.read(reader, 65536)
                    except OSError as exc:
                        if exc.errno != errno.EIO:
                            raise
                        break
                    if not chunk:
                        break
                    parts = (carry + chunk).split(b"\n")
                    carry = parts.pop()[-65536:]
                    for line in parts:
                        line = _ANSI.sub(b"", line).strip()
                        if line:
                            stream.write(line + b"\n")
                    stream.flush()
                if carry := _ANSI.sub(b"", carry).strip():
                    stream.write(carry + b"\n")
                    stream.flush()
                return subprocess.CompletedProcess(args, proc.wait(timeout=max(0, deadline - monotonic())))
            finally:
                _stop(proc)
    finally:
        os.close(reader)
