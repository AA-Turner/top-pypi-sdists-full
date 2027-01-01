"""OpenSSH transport with normal host-key verification and bounded diagnostics."""
import base64
import json
import threading
import sys
import subprocess
import tempfile
from pathlib import Path

from .config import load


def call(request, stream=None, *, confirm_host=False, progress=None, connection=None):
    cfg = load() if connection is None else connection
    source = Path(__file__).with_name('remote.py').read_bytes()
    program = base64.b64encode(source).decode()
    command = "python3 -c \"import base64;exec(base64.b64decode('" + program + "'))\""
    args = ['ssh', '-o', 'StrictHostKeyChecking=' + ('ask' if confirm_host else 'yes'),
            '-o', 'BatchMode=' + ('no' if confirm_host else 'yes'),
            '-o', 'IdentitiesOnly=yes', '-o', 'ConnectTimeout=15',
            '-o', 'ServerAliveInterval=15', '-o', 'ServerAliveCountMax=3',
            '-p', str(cfg['port']), '-i', cfg['identity_file'],
            cfg['user'] + '@' + cfg['host'], command]
    # Regular output files avoid pipe deadlocks, even for large inventories.
    with tempfile.TemporaryFile() as output, tempfile.TemporaryFile() as errors:
        process = subprocess.Popen(args, stdin=subprocess.PIPE, stdout=output, stderr=subprocess.PIPE)
        def read_errors():
            for line in process.stderr:
                if progress and line.startswith(b'CF_PROGRESS '):
                    try:
                        event = json.loads(line[len(b'CF_PROGRESS '):])
                        progress(**event)
                        continue
                    except (ValueError, TypeError):
                        pass
                errors.write(line)
        reader = threading.Thread(target=read_errors, daemon=True)
        reader.start()
        try:
            try:
                process.stdin.write(json.dumps(request).encode() + b'\n')
                if stream is not None:
                    start = stream.tell()
                    stream.seek(0, 2)
                    total = stream.tell() - start
                    stream.seek(start)
                    sent = 0
                    if progress:
                        progress('upload', 0, total, 'Connecting / sending')
                    while chunk := stream.read(1024 * 1024):
                        process.stdin.write(chunk)
                        sent += len(chunk)
                        if progress:
                            progress('upload', sent, total,
                                     f'{sent / 1048576:.1f} / {total / 1048576:.1f} MiB')
                    process.stdin.flush()
                process.stdin.close()
            except BrokenPipeError:
                # Preserve the actual remote validation error instead of a local pipe traceback.
                pass
            process.wait()
        except BaseException:
            process.terminate()
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                process.kill(); process.wait()
            raise
        finally:
            try:
                process.stdin.close()
            except BrokenPipeError:
                pass
        reader.join()
        process.stderr.close()
        errors.seek(0)
        if process.returncode:
            message = errors.read(16384).decode(errors='replace').strip()
            raise ValueError(message or 'SSH storage operation failed; inspect before retrying.')
        diagnostics = errors.read(16384).decode(errors='replace').strip()
        if diagnostics:
            print(diagnostics, file=sys.stderr)
        output.seek(0)
        try:
            return json.load(output)
        except ValueError:
            raise ValueError('Invalid storage response; inspect the operation before retrying.') from None
