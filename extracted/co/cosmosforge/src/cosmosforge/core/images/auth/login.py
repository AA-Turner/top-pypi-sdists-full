"""Bound Docker login retries without publishing credential-bearing diagnostics."""
import json
import os
import subprocess
import sys
import time


def classify(message):
    text = message.lower()
    if any(x in text for x in ('forbidden', 'denied', 'invalid username', 'incorrect username', 'incorrect password')):
        return 'authentication_denied', False
    if any(x in text for x in ('x509', 'certificate', 'tls: bad')):
        return 'tls_certificate_error', False
    if 'unauthorized' in text or 'token expired' in text:
        return 'authentication_required', False
    if any(x in text for x in ('timeout', 'timed out', 'connection reset', 'connection refused', 'temporary failure', 'no such host', 'unexpected eof', 'service unavailable', 'bad gateway', 'gateway timeout', 'too many requests')):
        return 'transient_network_or_registry_error', True
    return 'unclassified_login_error', False


def login(token_path, host, docker_config):
    with open(token_path) as stream:
        token = json.load(stream)
    if not all(isinstance(token.get(k), str) and token[k] for k in ('u', 'p')):
        raise ValueError('Invalid registry credential cache')
    env = {**os.environ, 'DOCKER_CONFIG': docker_config}
    for attempt in range(1, 4):
        try:
            result = subprocess.run(['docker', 'login', '--username', token['u'],
                                     '--password-stdin', host],
                                    input=token['p'] + '\n', text=True, capture_output=True,
                                    env=env, timeout=45, check=False)
            if result.returncode == 0:
                return 0
            reason, retry = classify(result.stderr + result.stdout)
        except subprocess.TimeoutExpired:
            reason, retry = 'login_timeout', True
        except OSError:
            reason, retry = 'local_docker_client_error', False
        print(f'Registry login attempt {attempt}/3: {reason}', file=sys.stderr, flush=True)
        if not retry or attempt == 3:
            return 1
        time.sleep(3 * attempt)
    return 1


if __name__ == '__main__':
    try:
        status = login(*sys.argv[1:])
    except Exception:
        # Never expose token contents, provider responses, or subprocess inputs.
        print('Registry login configuration error', file=sys.stderr)
        status = 1
    raise SystemExit(status)
