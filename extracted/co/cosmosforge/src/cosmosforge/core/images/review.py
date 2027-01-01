"""Prepare Harbor rubric tasks and extract reports for both execution backends."""

import asyncio
import shutil
import tempfile
from pathlib import Path

import toml

from cosmosforge.core.agents import CODEX, harbor_agent
from cosmosforge.core.environment.harbor_timeouts import rubric_agent_timeout


async def run_checks(*, path, jobs_dir, agent, model, agent_kwargs=None,
                     agent_env=None, environment_kwargs=None, n_concurrent=1, quiet=True, analysis=None):
    reviewer = harbor_agent(agent, model, agent_kwargs or {}, agent_env or {},
                            import_path=CODEX if agent == "codex" else None)
    return await review_job(Path(path), jobs_dir, reviewer, docker_kwargs=environment_kwargs,
                            n_concurrent=n_concurrent, quiet=quiet, analysis=analysis)


async def review_job(path, jobs_dir, reviewer, *, docker_kwargs=None, cluster_setup=None,
                     n_concurrent=1, quiet=True, analysis=None):
    from harbor.analyze import checker
    from harbor.job import Job
    from harbor.models.job.config import JobConfig

    from cosmosforge.core.internal_analysis import harbor

    prefix = "cf-k8s-rubrics-" if cluster_setup else "cf-rubrics-"
    with tempfile.TemporaryDirectory(prefix=prefix) as temporary:
        wrapper = Path(temporary) / ("check-" + path.name)
        if analysis:
            evidence = harbor.stage(path, wrapper, analysis)
        else:
            from cosmosforge.core.environment.harbor_settings import _setting_path
            rubric_path = _setting_path("COSMOSFORGE_RUBRIC", "rubrics/terminal-bench-science.toml",
                                        "terminal-bench-science.toml")
            shutil.copy2(rubric_path, jobs_dir / f"rubric{rubric_path.suffix}")
            rubric = checker.load_rubric(rubric_path)
            schema = checker.build_check_response_model(rubric)
            template = (checker.PROMPTS_DIR / "check.txt").read_text()
            checker.assemble_check_task(path, rubric, template, schema.model_json_schema(), wrapper)
        config_path = wrapper / "task.toml"
        task = toml.load(config_path)
        task.setdefault("agent", {})["timeout_sec"] = rubric_agent_timeout(audit=analysis == "trace-audit")
        if cluster_setup:
            environment, timeout = cluster_setup(config_path, task)
        else:
            config_path.write_text(toml.dumps(task))
            environment = {"import_path": "cosmosforge.core.images.docker:DownloadEnvironment",
                           "kwargs": docker_kwargs or {}}
        config = {"tasks": [{"path": str(wrapper)}], "jobs_dir": jobs_dir,
                  "n_concurrent_trials": n_concurrent, "quiet": quiet,
                  "agents": [reviewer], "environment": environment}
        if analysis or cluster_setup:
            config["job_name"] = "cosmosforge-rubrics"
        job = await Job.create(JobConfig.model_validate(config))
        if analysis:
            shutil.copytree(wrapper / "environment/skill", job.job_dir / "skill")
            shutil.copyfile(wrapper / "instruction.md", job.job_dir / "instruction.md")
        result = await asyncio.wait_for(job.run(), timeout=timeout) if cluster_setup else await job.run()
        if analysis:
            return harbor.extract(result, job.job_dir, evidence, analysis), job.job_dir
        results = []
        for trial in result.trial_results:
            try:
                entry = checker._extract_check_result(trial, job.job_dir / trial.trial_name, schema)
                entry.task_name = path.name
            except (ValueError, RuntimeError) as exc:
                entry = checker.QualityCheckResult(task_name=path.name, error=str(exc))
            results.append(entry)
        report = checker.CheckReport(results=results)
        (job.job_dir / "check_report.json").write_text(report.model_dump_json(indent=2))
        return report, job.job_dir
