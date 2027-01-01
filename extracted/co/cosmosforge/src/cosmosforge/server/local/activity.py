"""Read bounded local trace tails without Docker socket access in the API."""
import json


def latest_step(root):
    paths = sorted(root.rglob('agent/codex.txt'), key=lambda p: p.stat().st_mtime, reverse=True)
    for path in paths[:1]:
        with path.open('rb') as stream:
            stream.seek(max(0, path.stat().st_size - 65536))
            lines = stream.read().decode(errors='replace').splitlines()
        for line in reversed(lines):
            try:
                event = json.loads(line)
            except ValueError:
                continue
            item = event.get('item') or {}
            text = item.get('command') or item.get('text') or event.get('message')
            if isinstance(text, str) and text:
                return text[:500]
    return None


def review_activity(root):
    """Read only the active check and retry, even when older attempts have logs."""
    from datetime import datetime, timezone

    from cosmosforge.server import store
    from cosmosforge.server.local.build_progress import read_build

    marker = root / 'review-progress.json'
    snapshot = store.read_optional_json(marker, {})
    if not isinstance(snapshot, dict):
        return None
    checks = snapshot.get('current') or []
    if not checks:
        return None
    check = checks[0]
    attempt = snapshot.get('attempt') or 1
    directory = root if attempt == 1 else root / 'retries' / check / f'attempt-{attempt}'
    directory /= check
    try:
        stamp = marker.stat().st_mtime
        progress = {'check': check, 'attempt': attempt, 'stage': 'waiting_for_output'}
        builds = ('build-mirrors.log', 'build-mirrors-pypi-fallback.log', 'build-overseas.log',
                  'build-upstream-acr.log', 'compose.log')
        candidates = []
        for name in ('trial.log', 'codex.txt', *builds, 'pull-mirrors.log', 'pull-overseas.log',
                     'pull-upstream.log', 'upstream-acr.log'):
            for path in directory.rglob(name):
                if not path.is_symlink():
                    try:
                        candidates.append((path.stat().st_mtime_ns, path))
                    except OSError:
                        continue
        if candidates:
            modified, path = max(candidates)
            stamp = modified / 1e9
            if path.name in builds:
                progress['stage'] = 'docker_build'
                progress.update(read_build(path, path.with_suffix('.Dockerfile')))
            elif path.name.startswith('pull-') or path.name == 'upstream-acr.log':
                progress['stage'] = 'image_pull'
            else:
                progress['stage'] = 'harbor_trial'
        progress['updated_at'] = datetime.fromtimestamp(stamp, timezone.utc).isoformat()
        return progress
    except OSError:
        return None
