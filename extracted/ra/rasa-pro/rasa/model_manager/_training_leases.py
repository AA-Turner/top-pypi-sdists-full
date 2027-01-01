"""Link Copilot trainings to the leases on the deployments they start.

A training keeps the lease holders waiting on its deployment. These helpers
keep that list right as trainings are requested, re-armed and deployed, and
make room in a full pool for a holder's new deployment. They work on the
``trainings`` and ``running_bots`` maps the caller passes in and do no HTTP.
"""

from typing import Dict, Optional

import structlog

from rasa.model_manager import config
from rasa.model_manager.deployment_lease import (
    INVALID_LEASE_HOLDER_MESSAGE,
    LEASE_HOLDER_FIELD,
    is_valid_lease_holder,
)
from rasa.model_manager.deployment_metadata import (
    AGENT_FIELD,
    DeploymentKind,
    DeploymentMetadata,
)
from rasa.model_manager.lease_service import (
    LeaseNotAllowedError,
    acquire_lease,
    deployments_stopped_by_leases,
    release_holder,
    release_other_leases,
)
from rasa.model_manager.runner_service import (
    AllBotsRecentlyActiveError,
    BotSession,
    NoFreeSlotError,
    evict_oldest_inactive_bot,
)
from rasa.model_manager.trainer_service import TrainingSession

structlogger = structlog.get_logger()


def lease_holder_error(
    lease_holder: Optional[str],
    deploy: bool,
    deployment_metadata: DeploymentMetadata,
) -> Optional[str]:
    """Return why the request may not carry ``lease_holder``, or ``None``."""
    if lease_holder is None:
        return None
    if not is_valid_lease_holder(lease_holder):
        return INVALID_LEASE_HOLDER_MESSAGE
    if not deploy:
        return f"'{LEASE_HOLDER_FIELD}' requires deploy=true."
    if deployment_metadata.kind != DeploymentKind.COPILOT:
        return f"'{LEASE_HOLDER_FIELD}' requires kind=copilot."
    if deployment_metadata.agent is None:
        return f"'{LEASE_HOLDER_FIELD}' requires '{AGENT_FIELD}'."
    return None


def claim_lease_holder(
    trainings: Dict[str, TrainingSession], training: TrainingSession, holder: str
) -> None:
    """Make ``holder`` wait on ``training`` instead of the agent's other trainings.

    Without this, an older commit whose training finishes last would take the
    lease back from the newer deployment. A training left without holders is
    not deployed.
    """
    agent = training.deployment_metadata.agent
    for other in trainings.values():
        if other is not training and other.deployment_metadata.agent == agent:
            _drop_holder(other, holder)
    if holder not in training.lease_holders:
        training.lease_holders.append(holder)


def release_lease_holder(
    trainings: Dict[str, TrainingSession],
    running_bots: Dict[str, BotSession],
    holder: str,
    agent: str,
) -> None:
    """End ``holder``'s use of ``agent``: drop it from trainings, release its leases.

    A training left without holders is not deployed, so a session that ends
    while its training runs does not leave a deployment nobody uses.
    """
    for training in trainings.values():
        if training.deployment_metadata.agent == agent:
            _drop_holder(training, holder)
    release_holder(running_bots, holder, agent)


def rearm_lease_holders(
    trainings: Dict[str, TrainingSession],
    training: TrainingSession,
    sent_lease_holder: Optional[str],
) -> None:
    """Update who waits on a re-armed training's deployment.

    Holders not yet deployed for keep waiting, so an older Studio re-arming
    the builder's training does not drop the builder's lease. Holders whose
    deployment already ran are dropped: they may have moved on since. A
    training that already deployed is no longer superseded, because the re-arm
    asks for a new deploy, for example after a switch back to its branch.
    """
    if training.deploy_attempted:
        training.lease_holders = []
        training.superseded = False
    if sent_lease_holder is not None:
        claim_lease_holder(trainings, training, sent_lease_holder)


def acquire_training_leases(
    running_bots: Dict[str, BotSession],
    deployment: BotSession,
    training: TrainingSession,
) -> None:
    """Give each lease holder waiting on the training a lease on ``deployment``."""
    for holder in training.lease_holders:
        try:
            acquire_lease(running_bots, deployment, holder)
        except LeaseNotAllowedError as exc:
            structlogger.warning(
                "model_api.auto_deploy.lease_not_taken",
                deployment_id=deployment.deployment_id,
                holder=holder,
                reason=str(exc),
            )


def ensure_free_bot_slot(
    running_bots: Dict[str, BotSession], training: TrainingSession
) -> bool:
    """Make room for the training's deployment, evicting a bot if needed.

    An idle unleased bot is evicted first. Only when none can be evicted do
    the lease holders give up their own old deployments at once, instead of
    keeping them until the new one runs. Records the reason on the training
    and returns False when no slot can be freed.
    """
    max_bots = int(config.MAX_PARALLEL_BOT_RUNS)
    alive_count = sum(
        1 for bot in running_bots.values() if bot.is_status_indicating_alive()
    )
    if alive_count < max_bots:
        return True
    try:
        evict_oldest_inactive_bot(running_bots)
        return True
    except NoFreeSlotError:
        event = "model_api.auto_deploy.skipped_all_slots_leased"
        reason = (
            f"All {config.MAX_PARALLEL_BOT_RUNS} deployment slots are in use "
            f"by Copilot sessions."
        )
    except AllBotsRecentlyActiveError:
        event = "model_api.auto_deploy.skipped_capacity"
        reason = (
            "Deployment failed due to high volume of requests. "
            "Wait a few minutes or increase the 'MAX_PARALLEL_BOT_RUNS' "
            "environment variable."
        )
    agent = training.deployment_metadata.agent
    freed = deployments_stopped_by_leases(
        running_bots, training.lease_holders, agent, training.training_id
    )
    if alive_count - len(freed) < max_bots:
        release_other_leases(
            running_bots, training.lease_holders, agent, training.training_id
        )
        return True
    record_skipped_deploy(training, event, reason)
    return False


def record_skipped_deploy(training: TrainingSession, event: str, reason: str) -> None:
    """Log why the training was not deployed and keep the reason for Studio."""
    structlogger.warning(
        event,
        deployment_id=training.training_id,
        max_parallel_bot_runs=config.MAX_PARALLEL_BOT_RUNS,
    )
    training.auto_deploy_error = reason


def _drop_holder(training: TrainingSession, holder: str) -> None:
    """Stop ``holder`` waiting on ``training``; a training left with none is skipped."""
    if holder in training.lease_holders:
        training.lease_holders.remove(holder)
        training.superseded = not training.lease_holders
