import logging

from temporalio.worker import Worker
from temporalio.worker import Worker, UnsandboxedWorkflowRunner # 🚀 Import this
from guardianhub.config.settings import settings
from temporalio.contrib.opentelemetry import TracingInterceptor # 👈 CRITICAL IMPORT

logger = logging.getLogger(__name__)
from guardianhub.agents.workflows.temporal_interceptors import WorkerHeaderInterceptor

class MuscleFactory:
    """
    Utilities to turn a Brain into a Worker.
    The Agent Service calls this to get a pre-configured Temporal Worker.
    """

    @staticmethod
    def interceptors() -> list:
        """Tracing (opens the envelope), then the mission-step intent/result events (guardianhub.agents.step_events;
        STEP_EVENTS=off disables them)."""
        found = [TracingInterceptor()]
        try:
            from guardianhub.agents.step_events import StepEventsInterceptor
            if StepEventsInterceptor is not None:
                found.append(StepEventsInterceptor())
        except Exception as e:                      # never stop a worker over the timeline
            logger.warning(f"Step events not installed: {type(e).__name__}: {e}")
        return found

    @staticmethod
    def create_worker(temporal_client, agent_instance) -> Worker:
        """
        Assembles the worker using:
        1. The Global SDK Skeleton (Mission Governance)
        2. The Agent's Internal Workflows (Tactical Intervention)
        3. The Fused Muscle Activities (Domain Tools)
        """

        # 🚀 THE HARVEST:
        # SpecialistB\
        # ase.get_workflows() now returns [SpecialistMissionWorkflow, AgentChildWorkflow]
        logger.info(f"Creating worker for agent: {agent_instance.name}")
        workflows = agent_instance.get_workflows()
        activities = agent_instance.get_activities()
        logger.debug(f"Collected {len(workflows)} workflows and {len(activities)} activities")

        task_queue = settings.specialist.task_queue
        logger.info(f"Initializing worker on task queue: {task_queue}")
        worker = Worker(
            temporal_client,
            task_queue=task_queue,
            workflows=workflows,
            activities=activities,
            workflow_runner=UnsandboxedWorkflowRunner(),
            interceptors=MuscleFactory.interceptors()
        )
        logger.info(f"Worker created successfully for {agent_instance.__class__.__name__}")
        return worker