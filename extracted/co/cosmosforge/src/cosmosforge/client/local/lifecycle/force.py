"""Bounded shutdown of one installation, including sibling Harbor containers."""
import json
import subprocess
from pathlib import Path

import typer


def docker(cfg, *args, check=True, timeout=30):
    result = subprocess.run(['docker', '--host', 'unix://' + cfg['socket'], *args],
                            capture_output=True, text=True, timeout=timeout, check=False)
    if check and result.returncode:
        raise RuntimeError(f'Docker {args[0]} failed: {result.stderr[-1000:]}')
    return result


def within(value, root):
    return isinstance(value, str) and Path(value).is_absolute() and Path(value).is_relative_to(root)


def owned_container(container, root):
    labels = container.get('Config', {}).get('Labels') or {}
    paths = labels.get('com.docker.compose.project.config_files', '').split(',')
    paths.append(labels.get('com.docker.compose.project.working_dir', ''))
    return any(within(path, root) for path in paths)


def cleanup(cfg):
    root = Path(cfg['root']) / 'state'
    evidence = root / 'force-stop'
    evidence.mkdir(exist_ok=True)
    ids = docker(cfg, 'ps', '-aq').stdout.split()
    projects = set()
    count = 0
    # Inspect individually: unrelated containers can disappear during shutdown.
    for cid in ids:
        result = docker(cfg, 'inspect', cid, check=False)
        if result.returncode:
            if 'No such' in result.stderr:
                continue
            raise RuntimeError(result.stderr[-1000:])
        item = json.loads(result.stdout)[0]
        if not owned_container(item, root):
            continue
        labels = item['Config'].get('Labels') or {}
        project = labels.get('com.docker.compose.project')
        if project:
            projects.add(project)
        (evidence / f'{cid}.json').write_text(json.dumps({
            'Id': cid, 'Name': item.get('Name'), 'State': item.get('State'),
            'Labels': labels}, indent=2))
        # Force means do not wait for successful artifact collection. A never-started
        # container has no /logs; retain diagnostics and still remove it.
        try:
            copied = docker(cfg, 'cp', f'{cid}:/logs', str(evidence / cid), check=False, timeout=10)
            if copied.returncode:
                (evidence / f'{cid}.log').write_text(copied.stderr[-2000:])
        except subprocess.TimeoutExpired:
            (evidence / f'{cid}.log').write_text('Artifact copy timed out during forced shutdown.\n')
        removed = docker(cfg, 'rm', '-f', cid, check=False)
        if removed.returncode and 'No such' not in removed.stderr:
            raise RuntimeError(removed.stderr[-1000:])
        count += 1
    # Existing finished trials can own networks even if their containers are gone.
    for log in (root / 'runs').glob('*/harbor/**/trial.log'):
        name = log.parent.name.lower()
        projects.update((name + '__env', name + '__verifier__trial'))
    for nid in docker(cfg, 'network', 'ls', '-q').stdout.split():
        result = docker(cfg, 'network', 'inspect', nid, check=False)
        if result.returncode:
            if 'not found' in result.stderr.lower():
                continue
            raise RuntimeError(result.stderr[-1000:])
        net = json.loads(result.stdout)[0]
        labels = net.get('Labels') or {}
        if not (within(labels.get('com.cosmosforge.attempt-root'), root / 'runs') or
                labels.get('com.docker.compose.project') in projects):
            continue
        if net.get('Containers'):
            raise RuntimeError(f'Owned network still has attached containers: {net["Name"]}')
        removed = docker(cfg, 'network', 'rm', nid, check=False)
        if removed.returncode and 'not found' not in removed.stderr.lower():
            raise RuntimeError(removed.stderr[-1000:])
    return count


SQL = """BEGIN;
LOCK TABLE cf_jobs IN EXCLUSIVE MODE;
UPDATE cf_jobs SET state=CASE WHEN cancel_requested THEN 'cancelled' ELSE 'error' END,
    error='Interrupted by cf local down --force; inspect retained artifacts before resubmitting',
    finished_at=now(), lease_expires_at=NULL, worker_pid=NULL, worker_tid=NULL,
    runner_pid=NULL, worker_host=NULL, restart_requested=false
WHERE state='running';
UPDATE cf_capacity SET active=(SELECT count(*) FROM cf_jobs WHERE state='running');
UPDATE cf_user_capacity SET active=(SELECT count(*) FROM cf_jobs
    WHERE state='running' AND owner=cf_user_capacity.owner);
COMMIT;"""


def stop(cfg):
    from ..runtime import compose
    try:
        typer.echo('Force stopping local execution; queued tasks and saved results are retained.')
        compose(cfg, 'stop', '--timeout', '5', 'api', 'worker')
        count = cleanup(cfg)
        # Database stays up until interrupted attempts are terminal, preventing replay.
        compose(cfg, 'up', '-d', '--no-deps', '--no-build', '--wait', 'db')
        docker(cfg, 'compose', '-p', cfg['project'], '-f',
                        str(Path(cfg['root']) / 'compose.yaml'), 'exec', '-T', 'db',
                        'psql', '-U', 'cf', '-d', 'cf', '-v', 'ON_ERROR_STOP=1', '-c', SQL)
        compose(cfg, 'down', '--timeout', '5')
        typer.echo(f'Local service stopped; removed {count} task containers. '
                   'Interrupted tasks are errors (or cancelled if cancellation was requested); '
                   'queued tasks resume on `cf local up`.')
    except (RuntimeError, OSError, subprocess.TimeoutExpired) as exc:
        raise typer.BadParameter(f'Forced shutdown incomplete: {exc}. '
                                 'Data is retained; retry `cf local down --force`.') from exc
