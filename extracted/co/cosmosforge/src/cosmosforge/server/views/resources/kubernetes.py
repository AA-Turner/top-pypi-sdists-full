"""Separate node measurements from namespace usage and quota ceilings."""
import json
import re
import subprocess
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone

_cache = {}
_lock = threading.Lock()


def quantity(value):
    match = re.fullmatch(r'([+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?)([a-zA-Z]*)', str(value))
    if not match:
        raise ValueError('Invalid Kubernetes quantity')
    scale = {'': 1, 'n': 1e-9, 'u': 1e-6, 'm': 1e-3,
             'k': 1e3, 'K': 1e3, 'M': 1e6, 'G': 1e9, 'T': 1e12, 'P': 1e15, 'E': 1e18,
             **{unit+'i': 1024**power for power, unit in enumerate('KMGTPE', 1)}}
    return float(match[1]) * scale[match[2]]


def _get(base, args):
    try:
        result = subprocess.run([*base, *args], capture_output=True, text=True, timeout=9)
        if result.returncode:
            error = result.stderr.lower()
            return None, 'permission_denied' if 'forbidden' in error or 'unauthorized' in error else 'unavailable'
        return json.loads(result.stdout), None
    except subprocess.TimeoutExpired:
        return None, 'timeout'
    except (OSError, ValueError):
        return None, 'unavailable'


def _amounts(mapping):
    return {'cpu_cores': quantity(mapping.get('cpu', 0)),
            'memory_bytes': quantity(mapping.get('memory', 0)),
            'ephemeral_storage_bytes': quantity(mapping.get('ephemeral-storage', 0)),
            'pods': quantity(mapping.get('pods', 0))}


def _sum(values):
    values = list(values)
    return {key: sum(row[key] for row in values) for key in _amounts({})}


def collect(settings):
    namespace = settings['namespace']
    base = ['kubectl', '--kubeconfig', settings.get('monitoring_kubeconfig', settings['kubeconfig']), '--request-timeout=7s']
    queries = {
        'nodes': ['get', 'nodes', '-o', 'json'],
        'node_metrics': ['get', '--raw', '/apis/metrics.k8s.io/v1beta1/nodes'],
        'pods': ['-n', namespace, 'get', 'pods', '-o', 'json'],
        'pod_metrics': ['get', '--raw', f'/apis/metrics.k8s.io/v1beta1/namespaces/{namespace}/pods'],
        'quotas': ['-n', namespace, 'get', 'resourcequota', '-o', 'json'],
    }
    namespace_only = settings.get('monitoring_namespace_only', False)
    if namespace_only:
        del queries['nodes'], queries['node_metrics']
    with ThreadPoolExecutor(max_workers=len(queries)) as executor:
        futures = {key: executor.submit(_get, base, args) for key, args in queries.items()}
        results = {key: future.result() for key, future in futures.items()}
    out = {'namespace': namespace, 'measured_at': datetime.now(timezone.utc).isoformat(),
           'nodes': None, 'namespace_usage': None, 'quotas': [],
           'unavailable': {key: error for key, (_, error) in results.items() if error}}
    if namespace_only:
        out['unavailable'].update(nodes='namespace_only', node_metrics='namespace_only')
    nodes = (results.get('nodes', (None,))[0] or {}).get('items')
    metrics = (results.get('node_metrics', (None,))[0] or {}).get('items')
    if nodes is not None:
        by_name = {m['metadata']['name']: m for m in metrics or []}
        entries = []
        for node in nodes:
            name = node['metadata']['name']; status = node['status']; sample = by_name.get(name)
            entries.append({'name': name, 'ready': any(c['type']=='Ready' and c['status']=='True' for c in status.get('conditions', [])),
                            'capacity': _amounts(status.get('capacity', {})),
                            'allocatable': _amounts(status.get('allocatable', {})),
                            'usage': _amounts(sample['usage']) if sample else None,
                            'timestamp': sample.get('timestamp') if sample else None})
        out['nodes'] = {'count': len(entries), 'ready': sum(n['ready'] for n in entries),
                        'capacity': _sum(n['capacity'] for n in entries),
                        'allocatable': _sum(n['allocatable'] for n in entries),
                        'usage': _sum(n['usage'] for n in entries) if entries and all(n['usage'] is not None for n in entries) else None,
                        'metrics_nodes': sum(n['usage'] is not None for n in entries), 'items': entries}
    pods = (results['pods'][0] or {}).get('items')
    pod_metrics = (results['pod_metrics'][0] or {}).get('items')
    if pods is not None:
        active = [p for p in pods if p.get('status', {}).get('phase') not in {'Succeeded','Failed'}]
        active_names = {p['metadata']['name'] for p in active}
        samples = [p for p in pod_metrics or [] if p['metadata']['name'] in active_names]
        measured = {p['metadata']['name'] for p in samples}
        sampled_usage = (_sum(_amounts(c['usage']) for p in samples for c in p['containers'])
                         if samples or (pod_metrics is not None and not active_names) else None)
        out['namespace_usage'] = {'active_pods': len(active),
            'running_pods': sum(p.get('status', {}).get('phase')=='Running' for p in active),
            'pending_pods': sum(p.get('status', {}).get('phase')=='Pending' for p in active),
            'metrics_pods': len(measured),
            'usage': sampled_usage if measured == active_names else None,
            'sampled_usage': sampled_usage,
            'timestamp': min((p['timestamp'] for p in samples), default=None)}
    for q in (results['quotas'][0] or {}).get('items', []):
        status = q.get('status', {})
        out['quotas'].append({'name': q['metadata']['name'], 'resources': {
            key: {'used': quantity(status.get('used', {}).get(key, 0)), 'hard': quantity(value)}
            for key, value in status.get('hard', {}).items()}})
    return out


def snapshot():
    from cosmosforge.core.k8s.cluster import settings
    try:
        cfg = settings()
    except (OSError, ValueError, KeyError):
        return {'unavailable': {'configuration': 'not_configured'}, 'nodes': None,
                'namespace_usage': None, 'quotas': []}
    key = (cfg.get('monitoring_kubeconfig', cfg['kubeconfig']), cfg['namespace'], cfg.get('monitoring_namespace_only', False))
    with _lock:
        cached = _cache.get(key)
        if cached and time.monotonic()-cached[0] < 30:
            return cached[1]
        try:
            value = collect(cfg)
        except (ValueError, KeyError, TypeError):
            value = {'unavailable': {'response': 'invalid_metrics'}, 'nodes': None,
                     'namespace_usage': None, 'quotas': []}
        _cache[key] = (time.monotonic(), value)
        return value
