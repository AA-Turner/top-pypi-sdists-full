"""Preflight alternate backends before dispatch; never migrate running jobs."""

import os
import shutil
from pathlib import Path


def _local_resources(owner, task_id, kind, settings):
    from cosmosforge.server.execution.routing import review_images_only
    from cosmosforge.server.queue.admission import local

    if kind == 'eval' and review_images_only(settings.get('checks')):
        # Docker runs Harbor's stock wrapper. Neither submitted environment starts.
        return list(local.DEFAULTS)
    try:
        from cosmosforge.core.environment.harbor_task import load_task_config
        from cosmosforge.server import store
        from harbor.models.task.paths import TaskPaths
        from harbor.models.task.verifier_mode import resolve_verifier_environment_definition

        directory = store.find_task_payload(owner, task_id)
        task = load_task_config(directory)
        paths = TaskPaths(directory)
        verifier = resolve_verifier_environment_definition(task, paths)
    except (ValueError, OSError, KeyError, TypeError):
        pass
    else:
        from cosmosforge.server.queue.admission import compose

        roles = [(task.environment, paths.environment_dir)]
        if verifier:
            roles.append((verifier.config, verifier.directory))
        footprints = [compose.footprint(directory, [
            float(getattr(env, key) or default)
            for key, default in (('cpus', 1), ('memory_mb', 1024), ('storage_mb', 1024))
        ]) for env, directory in roles]
        sequential = not task.steps and (kind == 'rollout' or settings.get('checks') == ['oracle-nop'])
        # DownloadEnvironment fences stage transitions for these job paths.
        # Keep storage additive: images and artifacts outlive stopped containers.
        return [
            max(values) if sequential and index < 2 else sum(values)
            for index, values in enumerate(zip(*footprints))]


def prepare(owner, task_id, kind, settings):
    result = dict(settings)
    # Eligibility is internal scheduler metadata, never accepted from a client.
    result.pop('capacity_fallback', None)
    result.pop('local_resources', None)
    if not os.environ.get('COSMOSFORGE_DATABASE_URL'):
        return result
    target = 'docker' if settings.get('k8s') else 'k8s'
    if resources := _local_resources(owner, task_id, kind, settings):
        result['local_resources'] = resources
    # Explicit Docker runs and operator retries still consume host resources.
    # They disable alternate routing, not resource accounting.
    if settings.get('local') or settings.get('manual_retry_of'):
        return result
    model = settings.get('model') if kind == 'rollout' or {'rubrics', 'tbs-analyze', 'trace-audit'}.intersection(settings.get('checks', [])) else None
    try:
        from cosmosforge.server.execution import model_channels, routing
        from cosmosforge.core.k8s.cluster import review_settings, settings as cluster_settings
        if model:
            model_channels.require_credentials(model)
            model_channels.require_channel(model, target)
        if target == 'k8s':
            review = kind == "eval"
            cfg = review_settings() if review else cluster_settings()
            harness = settings.get('harness', 'codex')
            checks = settings.get('checks', [])
            plan = routing.backend_plan(owner, [task_id], True, model=model, review=review,
                                        rollout_harness=harness if kind == 'rollout' else None,
                                        checks=checks)
            if plan.get('backend') != 'k8s':
                return result
            if routing.k8s_capability_error(
                    cfg, static=bool(set(checks) & {'format', 'ngrams'}), model=model,
                    rubrics=bool({'rubrics', 'tbs-analyze', 'trace-audit'}.intersection(checks)), harness=harness,
                    require_advertised_harness=True):
                return result
            if 'oracle-nop' in checks:
                registered = cfg.get('images', {}).get(owner, {}).get(task_id)
                if not registered:
                    build = cfg.get('build', {})
                    account = cfg.get('registry', {}).get('owners', {}).get(owner, {})
                    publisher = (account.get('publish_helper') or cfg["registry"].get("publish_helper"))
                    if (not account.get('prefix') or not Path(publisher or account.get("credentials", "")).is_file()
                            or not Path(build.get('network_guard', '')).is_file()):
                        return result
        result['capacity_fallback'] = target
    except (ValueError, OSError, KeyError, TypeError):
        # The selected backend was admitted independently; an unavailable alternate
        # must not prevent that job from queueing on its preferred backend.
        pass
    return result


def local_budget():
    from cosmosforge import config

    fields = dict(line.split(':', 1) for line in Path('/proc/meminfo').read_text().splitlines())
    total, available = (int(fields[key].split()[0]) / 1024
                        for key in ('MemTotal', 'MemAvailable'))
    roots = (config.SERVER_ROOT, Path(os.environ.get('COSMOSFORGE_DOCKER_ROOT', '/var/lib/docker')))
    free = []
    for root in roots:
        # statvfs only needs access to a parent when Docker owns its data directory.
        try:
            free.append(shutil.disk_usage(root).free / 2**20)
        except PermissionError:
            free.append(shutil.disk_usage(root.parent).free / 2**20)
    return (max(0, len(os.sched_getaffinity(0)) - 2), max(0, total - 4096),
            max(0, available - 4096), max(0, min(free) - 16384))


def docker_fallback_enabled():
    try:
        from cosmosforge.core.k8s.cluster import settings
        return settings().get('docker_fallback') is True
    except (ValueError, OSError, KeyError):
        return False


def switched(settings, target):
    preferred = 'k8s' if settings.get('k8s') else 'docker'
    return {**settings, 'requested_backend': settings.get('requested_backend', preferred),
            'backend': target, 'k8s': target == 'k8s',
            'fallback_reason': f'{preferred} capacity exhausted; dispatched to {target}'}


def controller_ready():
    """Leave work queued when this host cannot safely supervise another trial."""
    try:
        fields = dict(line.split(':', 1) for line in Path('/proc/meminfo').read_text().splitlines())
        available = int(fields['MemAvailable'].split()[0]) / 1024
        cores = len(os.sched_getaffinity(0))
        return available >= 6144 and os.getloadavg()[0] < cores * 1.5
    except (OSError, KeyError, ValueError):
        return False
