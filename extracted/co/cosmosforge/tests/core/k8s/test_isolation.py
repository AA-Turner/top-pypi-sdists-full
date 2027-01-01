import subprocess
import sys
import tempfile
from pathlib import Path

import pytest

from cosmosforge.core.k8s.isolation import guard_binary


def test_guard_preserves_unix_ipc_but_blocks_network(tmp_path):
    guard = tmp_path / 'guard'
    guard.write_bytes(guard_binary())
    guard.chmod(0o755)
    script = '''
import errno, socket, subprocess, sys
a,b=socket.socketpair()
a.sendall(b'local ipc'); assert b.recv(9)==b'local ipc'
for family,kind in [(socket.AF_INET,socket.SOCK_STREAM),
                    (socket.AF_INET6,socket.SOCK_DGRAM),
                    (socket.AF_NETLINK,socket.SOCK_RAW)]:
    try: socket.socket(family,kind)
    except PermissionError: pass
    else: raise AssertionError(family)
subprocess.run([sys.executable,'-c',
    'import socket; a,b=socket.socketpair(); a.send(b"x"); assert b.recv(1)==b"x"'],check=True)
'''
    subprocess.run([str(guard), sys.executable, '-c', script], check=True, timeout=15)


def test_guard_closes_inherited_network_descriptor(tmp_path):
    import socket
    guard = tmp_path / 'guard'
    guard.write_bytes(guard_binary())
    guard.chmod(0o755)
    with socket.socket() as sock:
        script = f'''import os, errno
try: os.fstat({sock.fileno()})
except OSError as e: assert e.errno == errno.EBADF
else: raise AssertionError('inherited descriptor survived')
'''
        subprocess.run([str(guard), sys.executable, '-c', script],
                       pass_fds=(sock.fileno(),), check=True, timeout=15)


def test_model_guard_only_adds_ipv4_tcp(tmp_path):
    guard = tmp_path / 'guard'
    guard.write_bytes(guard_binary())
    guard.chmod(0o755)
    script = """
import socket
with socket.socket(socket.AF_INET, socket.SOCK_STREAM | socket.SOCK_NONBLOCK,
                   socket.IPPROTO_TCP), socket.socket(socket.AF_UNIX):
    pass
for family, kind in [(socket.AF_INET, socket.SOCK_DGRAM),
                     (socket.AF_INET6, socket.SOCK_STREAM),
                     (socket.AF_PACKET, socket.SOCK_RAW)]:
    try:
        socket.socket(family, kind)
    except PermissionError:
        continue
    raise AssertionError((family, kind))
"""
    subprocess.run([str(guard), '--model-loopback', sys.executable, '-c', script],
                   check=True, timeout=15)


def test_audit_socket_reports_unsupported_without_opening_network(tmp_path):
    guard = tmp_path / 'guard'
    guard.write_bytes(guard_binary())
    guard.chmod(0o755)
    script = '''
import errno, socket
for protocol, expected in [(9, errno.EAFNOSUPPORT), (0, errno.EPERM)]:
    try:
        socket.socket(socket.AF_NETLINK, socket.SOCK_RAW, protocol)
    except OSError as exc:
        assert exc.errno == expected, (protocol, exc.errno)
    else:
        raise AssertionError('netlink socket must remain blocked')
'''
    for mode in ([], ['--model-loopback']):
        subprocess.run([str(guard), *mode, sys.executable, '-c', script], check=True, timeout=15)



@pytest.mark.parametrize("outcome", ["success", "failure", "timeout", "missing"])
def test_guard_removes_temporary_files(tmp_path, monkeypatch, outcome):
    monkeypatch.setattr(tempfile, "tempdir", str(tmp_path))

    def compile_guard(args, **kwargs):
        if outcome != "missing":
            Path(args[-1]).write_bytes(b"compiled")
        if outcome == "failure":
            raise subprocess.CalledProcessError(1, args)
        if outcome == "timeout":
            raise subprocess.TimeoutExpired(args, 60)

    monkeypatch.setattr(subprocess, "run", compile_guard)
    errors = {"failure": subprocess.CalledProcessError, "timeout": subprocess.TimeoutExpired,
              "missing": FileNotFoundError}
    if outcome == "success":
        assert guard_binary.__wrapped__() == b"compiled"
    else:
        with pytest.raises(errors[outcome]):
            guard_binary.__wrapped__()
    assert not list(tmp_path.iterdir())
