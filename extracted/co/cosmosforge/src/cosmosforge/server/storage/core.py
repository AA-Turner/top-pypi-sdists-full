"""Preserve result evidence before unlinking any user artifacts."""
import json
import os
import shutil
from cosmosforge import config
from . import state, usage

KEEP = {'result.json', 'check_report.json', 'config.json', 'reward.txt', 'reward.json',
        'rubric.json', 'rubric.toml', 'rubric.yaml', 'rubric.yml', 'rollout-progress.json', 'review-progress.json'}
PRUNE = {'build', 'mirror-task', 'normalized-task', '.git', 'node_modules', '__pycache__'}


def preserve(owner, run_id):
    from cosmosforge.server.views import run_views
    meta = run_views.owned_run_meta(owner, run_id)
    state.assert_idle(owner, run_ids=[run_id])
    base = config.run_dir(run_id)
    manifest_path = base / 'core/manifest.json'
    if manifest_path.is_file():
        manifest = state.read(manifest_path)
        if not (base / 'core/snapshot.json').is_file() or any(not (base / 'core' / f['stored_path']).is_file() for f in manifest['files']):
            state.fail('core_not_ready', 'Preserved core evidence is incomplete')
        return manifest
    rows = state.jobs(owner, run_id)
    for row in rows:
        report = row.get('report_path')
        if report and not (base / report).is_file():
            state.fail('core_not_ready', 'A persisted task report is missing')
        if row['state'] == 'done' and not report and not row.get('report') and not (base / 'report.json').exists():
            state.fail('core_not_ready', 'A completed job has no persisted report')
    snapshot = run_views.get_run(owner, run_id, include_activity=False)
    if snapshot['state'] not in {'done', 'error', 'cancelled'}:
        state.fail('resource_in_use', 'Run is not terminal')
    sources = list(usage.files(base / 'reports'))
    sources += [p for p in (base / 'meta.json', base / 'report.json') if p.is_file()]
    sources.extend(path for path in usage.files(base / 'harbor', prune=PRUNE, follow_root=True)
                   if path.name in KEEP)
    core = base / 'core'; core.mkdir(exist_ok=True)
    entries = []
    trial_records = []
    for i, source in enumerate(sources):
        if source.suffix == '.json':
            try:
                value = json.loads(source.read_text())
                if source.name == 'result.json' and isinstance(value, dict) and ('verifier_result' in value or 'agent_result' in value):
                    trial_records.append({'source_path': str(source.relative_to(base)), 'trial_id': value.get('trial_name') or source.parent.name,
                        'rewards': (value.get('verifier_result') or {}).get('rewards'),
                        'exception_info': value.get('exception_info'), 'started_at': value.get('started_at'),
                        'finished_at': value.get('finished_at'), 'result': value})
            except (ValueError, UnicodeError):
                state.fail('core_not_ready', 'Core JSON evidence is corrupt: ' + source.name)
        rel = 'files/' + str(i)
        dest = core / rel; dest.parent.mkdir(exist_ok=True)
        shutil.copyfile(source, dest)
        with dest.open('rb') as f:
            os.fsync(f.fileno())
        entries.append({'id': str(i), 'original_path': str(source.relative_to(base)),
                        'stored_path': rel, 'bytes': dest.stat().st_size})
    provenance = meta.get('task_provenance', [])
    for task_id in meta.get('task_ids') or [meta.get('task_id')]:
        if task_id and not any(p['task_id'] == task_id for p in provenance):
            record = state.task_record(owner, task_id)
            record['provenance_source'] = 'current_payload_at_archive'
            provenance.append(record)
    state.write(core / 'trial-records.json', trial_records)
    state.write(core / 'snapshot.json', snapshot)
    manifest = {'schema_version': 1, 'run_id': run_id, 'owner': owner,
                'metric_definition': 'cosmosforge-best-mean-any-pass-v1', 'files': entries,
                'artifact_paths': [str(p.relative_to(base/'harbor')) for p in usage.files(base/'harbor')],
                'tasks': provenance, 'trial_records': trial_records, 'jobs': json.loads(json.dumps(rows, default=str))}
    state.write(manifest_path, manifest)
    return manifest


def archived(snapshot):
    """Keep immutable original evidence, but do not advertise deleted trace paths."""
    if isinstance(snapshot, list):
        return [archived(v) for v in snapshot]
    if not isinstance(snapshot, dict):
        return snapshot
    out = {k: archived(v) for k, v in snapshot.items()}
    for key in ('trace', 'artifacts'):
        if out.get(key):
            out[key] = None
            out[key + '_availability'] = 'deleted'
    return out
