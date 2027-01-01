"""The workload environment contract: every deploy target either sets the variables a deploy hands it, or declares it has no workload to set them on."""

from __future__ import annotations

from collections.abc import Collection, Mapping

from action_platform.abc.deploy_target import DeployTarget
from action_platform.core.context import Context
from action_platform.core.exception import DeployError
from action_platform.core.security.redact import redact
from action_platform.runtime.logging import logger


def receives_environment(target: DeployTarget | type[DeployTarget]) -> bool:
    """Whether `target` implements `environment` itself rather than inheriting the base that refuses."""
    kind = target if isinstance(target, type) else type(target)

    return kind.environment is not DeployTarget.environment


def applies_environment(target: DeployTarget | type[DeployTarget]) -> bool:
    """Whether `target` writes the variables to its provider on its own, without running its deploy."""
    kind = target if isinstance(target, type) else type(target)

    return kind.apply_environment is not DeployTarget.apply_environment


def has_no_workload(target: DeployTarget | type[DeployTarget]) -> bool:
    """Whether `target` declared `no_workload = True`: it ships nothing that runs, so it has no environment to set."""
    return getattr(target, "no_workload", False) is True


def conforms(target: DeployTarget | type[DeployTarget]) -> bool:
    """Whether `target` honours the contract: it implements `environment` or declares `no_workload`."""
    return receives_environment(target) or has_no_workload(target)


def missing_hook(name: str) -> str:
    return f"{name} cannot receive the workload environment: the target implements no environment(ctx, variables) hook and does not declare no_workload; update its plugin before deploying an app with platform secrets"


def missing_apply(name: str, runner: str) -> str:
    return f"{name} is deployed by {runner} and its plugin cannot set the workload environment outside its own deploy: it implements no apply_environment(ctx, variables) hook; update the plugin, or set run_by to platform"


def problem_of(target: DeployTarget) -> str | None:
    """Why `target` could not receive the variables; None when it can, when it has no workload to set them on, or when it follows a run that already has them."""
    if has_no_workload(target) or target.resumes():
        return None

    if not receives_environment(target):
        return missing_hook(target.name)

    return target.environment_problem()


def problems_of(
    targets: list[DeployTarget], variables: Collection[str]
) -> dict[str, str]:
    """By name, why each of `targets` could not receive `variables`; empty when nothing is handed."""
    if not variables:
        return {}

    return {t.name: problem for t in targets if (problem := problem_of(t))}


def require_environment(
    targets: list[DeployTarget], variables: Mapping[str, str]
) -> None:
    """Refuse the deploy before any target is touched when one of `targets` could not receive non-empty `variables`."""
    if not variables:
        return

    problems = problems_of(targets, variables)

    for name in problems:
        logger.info("workload environment: refused, %s cannot receive it", name)

    if problems:
        raise DeployError("; ".join(problems.values()))


def hand_environment(
    target: DeployTarget, ctx: Context, variables: Mapping[str, str]
) -> None:
    """Give `target` the `variables` for its workload and log the outcome, by name only; a failure is a DeployError naming the target, with every value masked."""
    if not variables:
        return

    if has_no_workload(target):
        logger.info("workload environment: skipped, %s ships no workload", target.name)
        return

    if target.resumes():
        logger.info(
            "workload environment: skipped, the run %s follows already has it",
            target.name,
        )
        return

    require_environment([target], variables)

    try:
        target.environment(ctx, dict(variables))
    except Exception as e:
        reason = redact(str(e), variables.values())
        logger.info("workload environment: refused by %s", target.name)

        raise DeployError(
            f"{target.name} could not set the workload environment: {reason}"
        ) from None

    logger.info(
        "workload environment: handed over to %s (%s)",
        target.name,
        ", ".join(sorted(variables)),
    )
