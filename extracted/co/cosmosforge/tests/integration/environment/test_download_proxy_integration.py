"""Exercise the build fallback and explicit runtime proxy through Harbor."""

import json
import os
import subprocess
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest

from cosmosforge.core.oracle_nop import run_oracle_nop


@pytest.mark.skipif(os.environ.get('COSMOSFORGE_DOCKER_TESTS') != '1',
                    reason='requires local Docker')
def test_build_agent_and_separate_verifier_use_proxy(tmp_path, monkeypatch):
    requests = []

    class Proxy(BaseHTTPRequestHandler):
        def do_GET(self):
            requests.append(self.path)
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b'proxy-smoke-ok\n')

        def log_message(self, *args):
            pass

    network = json.loads(subprocess.check_output(['docker', 'network', 'inspect', 'bridge']))
    gateway = network[0]['IPAM']['Config'][0]['Gateway']
    server = ThreadingHTTPServer(('0.0.0.0', 0), Proxy)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    proxy = f'http://{gateway}:{server.server_port}'
    monkeypatch.setenv('COSMOSFORGE_DOWNLOAD_PROXY', proxy)
    monkeypatch.setenv('COSMOSFORGE_FALLBACK_PROXY', proxy)
    # Use the builder's registry proxy for authentication. The fixture
    # proxy only serves the synthetic download used in the build and trials.
    monkeypatch.setenv('BUILDKIT_NO_CLIENT_TOKEN', '1')
    task = tmp_path / 'task'
    for directory in ('environment', 'solution', 'tests'):
        (task / directory).mkdir(parents=True)
    (task / 'instruction.md').write_text('Write done to /logs/artifacts/answer.\n')
    (task / 'task.toml').write_text('schema_version = "1.4"\n[verifier.environment]\n')
    probe = (
        "python -c 'import urllib.request; "
        'assert urllib.request.urlopen("http://downloads.example.invalid/smoke", timeout=5)'
        '.read().strip() == b"proxy-smoke-ok"\'\n'
    )
    dockerfile = 'FROM python:3.13-slim\nRUN test -n "$HTTPS_PROXY" && ' + probe
    (task / 'environment/Dockerfile').write_text(dockerfile)
    (task / 'tests/Dockerfile').write_text(dockerfile + 'COPY test.sh /tests/test.sh\n')
    (task / 'solution/solve.sh').write_text(
        'set -eu\n' + probe + 'mkdir -p /logs/artifacts\necho done > /logs/artifacts/answer\n')
    (task / 'tests/test.sh').write_text(
        'set -eu\n' + probe + 'if test -f /logs/artifacts/answer; then echo 1; '
        'else echo 0; fi > /logs/verifier/reward.txt\n')
    try:
        runs, error = run_oracle_nop(task, tmp_path / 'jobs', mirrors=False)
        assert error is None
        assert all(run.error is None for run in runs), runs
        assert {run.agent: run.reward for run in runs} == {'oracle': 1.0, 'nop': 0.0}
        assert len(requests) >= 3  # Oracle agent and both verifier executions.
        assert set(requests) == {'http://downloads.example.invalid/smoke'}
    finally:
        server.shutdown()
        server.server_close()
        thread.join()
