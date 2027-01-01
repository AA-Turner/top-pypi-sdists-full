"""Retry failed and truncated logical trials within separate task budgets."""

import copy
import json
import os
from contextlib import nullcontext
from pathlib import Path

from cosmosforge.core.k8s.capacity_wait import CapacityWait
from cosmosforge.core.rollouts.harbor_runner import run_job
from cosmosforge.core.rollouts.metrics import metrics
from cosmosforge.core.images.policy.gpu import rejected
from cosmosforge.core.images.policy.dependencies import reported_dependency_error
from cosmosforge.core.providers import cooldown, deepseek, health
from cosmosforge.core.report import CheckResult

RETRY_LIMIT = 2
PARTIAL_RETRY_LIMIT = 4


def _failed(trial):
    return trial.get('error') or trial['reward'] is None


def _save(path, report):
    temporary = path.with_suffix('.tmp')
    temporary.write_text(json.dumps(report, indent=2))
    temporary.replace(path)


def _record_route(trial, route, model):
    trial.update(model=model, provider=deepseek.provider(model))
    details = "\n".join(str(trial.get(k) or "") for k in ("agent_error", "agent_error_detail")).strip()
    if not details:
        details = trial.get("error") or ""
    reason = health.classify(details)
    if reason:
        trial["provider_fault"] = reason
        # Preserve the verifier output for audit without scoring an interrupted agent.
        trial["verifier_reward"] = trial.get("reward")
        trial["reward"] = None
        trial["error"] = trial.get("error") or f"Agent API failure ({reason})"
        if route.attempt:
            from cosmosforge.server.queue.admission import providers
            if not trial.get("provider_reported"):
                providers.observe(model, reason, details)
            return model
        following = route.after(model, details)
        cooldown.observe(model, CheckResult("rollout", "error", [details]),
                         default_delay=120 if following != model else 20)
        return following
    return model


def recover(task_id, output, n, settings, payload, proc, timeout, *, reserve_retry=None,
            release_retry=None, capacity_check=None, route=None, retry_setup=None):
    from cosmosforge.core.rollout import rollout_result

    output = Path(output)
    task_dir = (payload.get("tasks") or [{}])[0].get("path")
    report = rollout_result(task_id, output / payload['job_name'], n, {**settings, "task_dir": task_dir}, proc)
    if rejected(report):
        return report
    if capacity_check and capacity_check(output):
        report["error"] = ("Kubernetes capacity wait expired after the agent started: "
                           + (report.get("error") or "no verifier result"))
        return report
    # A failed job with no attributable trial is a job error, not a trial retry.
    if len(report['trials']) != n:
        return report
    report.update(retry_limit=RETRY_LIMIT, retries_used=0, partial_retries_used=0, failovers_used=0, retrying_trial=None)
    journal = output / 'rollout-progress.json'
    following = {}
    for trial in report['trials']:
        if route:
            following[trial["index"]] = _record_route(trial, route, route.model)
        trial['attempts'] = [{**trial}]
    pending = [t['index'] for t in report['trials']]
    capacity_error = None
    while pending:
        index = pending.pop(0)
        trial = report['trials'][index - 1]
        if route and route.attempt and trial.get("provider_fault"):
            continue  # The queue owns the independent provider retry budget.
        truncated = trial.get('agent_usage', {}).get('partial') is True
        if (reported_dependency_error(trial.get('error'))
                or ('Pod ephemeral local storage usage exceeds' in (trial.get('error') or '')
                    and not trial.get('retry_verifier_storage_mb'))
                or (not truncated and not _failed(trial))):
            continue
        counter, limit = ('partial_retries_used', PARTIAL_RETRY_LIMIT) if truncated else (
            'retries_used', RETRY_LIMIT)
        options = {'truncated': True} if truncated else {}
        # The route switches at most once per trial, independently of sibling trials.
        switching = route and following[index] != trial["model"]
        if switching:
            counter, limit, options = "failovers_used", 1, {"failover": True}
        if not switching and report[counter] >= limit:
            continue
        selected = following.get(index)
        if route and route.attempt:
            selected = deepseek.configured_route(route.model, "rollout", os.environ["COSMOSFORGE_PROVIDER_BACKEND"]).model
        if reserve_retry is not None and not reserve_retry(limit, **options):
            continue
        report[counter] += 1
        execution = report['retries_used'] + report['partial_retries_used'] + report['failovers_used']
        report['retrying_trial'] = index
        report['error'] = None
        _save(journal, report)
        retry = copy.deepcopy(payload)
        retry.update(job_name=f"cosmosforge-rollout-retry-{execution}", n_attempts=1,
                     retry={'max_retries': 0})
        if storage := trial.get('retry_verifier_storage_mb'):
            retry['environment']['kwargs']['verifier_storage_mb'] = storage
        if capacity_check:
            capacity_path = output / 'capacity' / retry['job_name']
            capacity_path.mkdir(parents=True, exist_ok=True)
            retry['environment']['kwargs'].update(capacity_path=str(capacity_path.resolve()),
                                                  wait_for_retry_capacity=True)
        config_path = output / f"retry-{execution}.yaml"
        if route and not route.attempt:
            cooldown.wait(selected)
        setup = (retry_setup(retry, selected) if route and selected != route.model
                 else nullcontext(settings))
        with setup as attempt_settings:
            result = run_job(config_path, retry, timeout, timeout_label="Harbor retry")
        recovered = rollout_result(task_id, output / retry['job_name'], 1,
                                   {**attempt_settings, "task_dir": task_dir}, result)
        replacement = (recovered['trials'][0] if recovered['trials'] else
                       {'reward': None, 'error': recovered['error'], 'trace': None})
        replacement = {**replacement, 'index': index}
        if result.returncode and not replacement.get('error'):
            replacement['error'] = recovered['error']
        if route:
            following[index] = _record_route(replacement, route, selected)
        attempts = trial['attempts'] + [replacement.copy()]
        try:
            if capacity_check and capacity_check(capacity_path):
                capacity_error = "Kubernetes capacity wait expired after the agent started"
        except CapacityWait as exc:
            capacity_error = f"Kubernetes capacity wait ended before the retry agent started ({exc})"
            trial['attempts'] = attempts
            if reserve_retry is None or (release_retry and release_retry(**options)):
                report[counter] -= 1
            break
        trial.clear()
        trial.update(replacement, attempts=attempts)
        pending.append(index)
        _save(journal, report)
        if capacity_error or rejected(trial.get('error')):
            break
    report['retrying_trial'] = None
    if route:
        models = {t['model'] for t in report['trials']}
        report['model'] = next(iter(models)) if len(models) == 1 else "mixed"
    failed = [t for t in report['trials'] if _failed(t)]
    # Do not hide an unrelated nonzero Harbor job exit without any failed trial.
    complete = not failed and (proc.returncode == 0 or
                               report['retries_used'] + report['partial_retries_used'] + report['failovers_used'] > 0)
    rewards = [t['reward'] for t in report['trials']]
    scores = metrics(rewards, complete)
    report.update(scores, passed=bool(scores["pass_at_n"]))
    if complete:
        report['error'] = None
    elif failed or capacity_error:
        if all(reported_dependency_error(t.get("error")) for t in failed):
            reason = "Build failed without retry"
        elif all("Pod ephemeral local storage usage exceeds" in (t.get("error") or "") for t in failed):
            reason = "Verifier exceeded its declared ephemeral storage limit"
        else:
            reason = (f"Task retry budget exhausted ({RETRY_LIMIT} regular and {PARTIAL_RETRY_LIMIT} partial)"
                      f"; this job used {report['retries_used']} regular and {report['partial_retries_used']} partial retries")
        if any(t.get("provider_fault") for t in failed):
            reason = "Agent provider failure"
        prefix = capacity_error or reason
        report['error'] = prefix + "; " + '; '.join(
            f"trial {t['index']}: {t.get('error') or 'missing reward'}"
            for t in failed)
    _save(journal, report)
    return report
