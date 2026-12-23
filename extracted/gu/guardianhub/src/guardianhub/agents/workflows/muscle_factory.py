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
    def interceptors(temporal_client=None) -> list:
        """Tracing (opens the envelope), then the mission-step intent/result events (guardianhub.agents.step_events;
        STEP_EVENTS=off disables them). Tracing is mission-aware (a mission's workflows in the mission trace,
        mission_trace_interceptor.py) and left out when the client already brings it: a worker also runs its client's
        worker interceptors, and two tracers wrote every span twice."""
        from guardianhub.agents.workflows.mission_trace_interceptor import MissionTracingInterceptor, has_tracing
        client_interceptors = []
        try:
            client_interceptors = list(temporal_client.config().get("interceptors") or []) if temporal_client else []
        except Exception:
            pass
        found = []
        if not has_tracing(client_interceptors):
            found.append(MissionTracingInterceptor() if MissionTracingInterceptor is not None else TracingInterceptor())
        try:                                        # before the step events: a refused step never "started"
            from guardianhub.agents.mission_stop import MissionStopInterceptor
            if MissionStopInterceptor is not None:
                found.append(MissionStopInterceptor())
        except Exception as e:
            logger.warning(f"Mission stop not installed: {type(e).__name__}: {e}")
        try:
            from guardianhub.agents.step_events import StepEventsInterceptor
            if StepEventsInterceptor is not None:
                found.append(StepEventsInterceptor())
        except Exception as e:                      # never stop a worker over the timeline
            logger.warning(f"Step events not installed: {type(e).__name__}: {e}")
        return found

    @staticmethod
    def worker_client(temporal_client):
        """The client the worker runs on: the agent's own, except that a plain TracingInterceptor (each agent's main.py
        connects with one) is left out, so the worker traces once, mission-aware (interceptors() adds that). The copy
        shares the connection; the agent keeps its client for everything else."""
        try:
            from temporalio.client import Client
            from temporalio.contrib.opentelemetry import TracingInterceptor
            from guardianhub.agents.workflows.mission_trace_interceptor import MissionTracingInterceptor
            config = temporal_client.config()
            interceptors = list(config.get("interceptors") or [])
            plain = [i for i in interceptors if isinstance(i, TracingInterceptor)
                     and not (MissionTracingInterceptor and isinstance(i, MissionTracingInterceptor))]
            if not plain:
                return temporal_client
            return Client(**{**config, "interceptors": [i for i in interceptors if i not in plain]})
        except Exception as e:                      # never stop a worker over tracing
            logger.warning(f"Worker client not adjusted for tracing: {type(e).__name__}: {e}")
            return temporal_client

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
        temporal_client = MuscleFactory.worker_client(temporal_client)
        worker = Worker(
            temporal_client,
            task_queue=task_queue,
            workflows=workflows,
            activities=activities,
            workflow_runner=UnsandboxedWorkflowRunner(),
            interceptors=MuscleFactory.interceptors(temporal_client)
        )
        logger.info(f"Worker created successfully for {agent_instance.__class__.__name__}")
        return worker