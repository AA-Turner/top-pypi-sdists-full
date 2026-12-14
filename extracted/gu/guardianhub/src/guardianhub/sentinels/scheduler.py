"""
Sentinel specs → Temporal schedules, reconciled.

    scheduler = SentinelScheduler(tenant_id, temporal_client, owner="mailroom-service", workflow=MailroomWorkflow.run,
                                  task_queue=settings.specialist.task_queue, spec_dir=SPEC_DIR)
    scheduled = await scheduler.schedule_all()

schedule_all registers every enabled scheduled pipeline of every enabled spec for the tenant, then reconciles: it
deletes the schedules in the tenant's namespace that this owner made (memo `sentinel_owner`) and that no longer
belong to an enabled sentinel (renamed, removed, switched off, pipeline disabled). Schedules made before the memo
existed are found by `retired_schedule_ids` (exact ids, "{{tenant}}" allowed): an owner lists the ids of the specs it
gave up, so moving a sentinel to another owner never leaves the old schedule running beside the new one.

A tenant an owner no longer serves (unsubscribed) is not visited by schedule_all; call `remove_owned()` for it when
the owner knows the tenant, otherwise its schedules fail harmlessly for want of a worker until someone deletes them.

`mission_hook(mission) -> mission` adjusts the mission dict before it becomes the workflow input (an owner's callback
URL, say). Paused specs get paused schedules (a round only by `temporal schedule trigger`).
"""
import inspect
import logging
from datetime import timedelta
from pathlib import Path
from typing import Any, Callable, Dict, Iterable, List, Optional, Set

from guardianhub.sentinels.spec import PIPELINES, build_pipeline, load_specs, render, to_mission_request

logger = logging.getLogger(__name__)

OWNER_MEMO = "sentinel_owner"
SENTINEL_MEMO = "sentinel_id"


class SentinelScheduler:
    def __init__(self, tenant_id: str, client: Any, *, owner: str, workflow: Any, task_queue: str,
                 spec_dir: Path, retired_schedule_ids: Iterable[str] = (),
                 mission_hook: Optional[Callable[[Dict[str, Any]], Dict[str, Any]]] = None,
                 specs: Optional[Dict[str, Dict[str, Any]]] = None):
        self.tenant_id = tenant_id
        self.client = client
        self.owner = owner
        self.workflow = workflow
        self.task_queue = task_queue
        self.spec_dir = Path(spec_dir)
        self.retired = [render(i, {"tenant": tenant_id}) for i in retired_schedule_ids]
        self.mission_hook = mission_hook
        self._specs = specs
        self._off: List[str] = []          # schedule ids of switched-off sentinels and pipelines (also pre-memo ones)

    def specs(self) -> Dict[str, Dict[str, Any]]:
        if self._specs is None:
            self._specs = load_specs(self.tenant_id, self.spec_dir)
        return self._specs

    def wanted(self) -> Dict[str, Dict[str, Any]]:
        """schedule_id → built pipeline, for every enabled scheduled pipeline of every enabled spec."""
        out: Dict[str, Dict[str, Any]] = {}
        self._off = []
        for sid, spec in self.specs().items():
            spec_on = spec.get("enabled", True)
            if not spec_on:
                logger.info(f"⏸️ [SENTINEL] {sid} is off for {self.tenant_id}")
            for name in PIPELINES:
                p = (spec.get("pipelines") or {}).get(name)
                if not p:
                    continue
                if not spec_on or not p.get("enabled", True):
                    self._off += self._schedule_id_of(spec, name)
                    continue
                if p.get("trigger") == "webhook":
                    logger.info(f"🔔 [SENTINEL] {sid}/{name} runs when its webhook is called (no schedule)")
                    continue
                try:
                    built = build_pipeline(spec, name, self.tenant_id, owner=self.owner)
                except Exception as e:
                    logger.error(f"❌ [SENTINEL] {sid}/{name} not buildable for {self.tenant_id}: {e}")
                    continue
                out[built["schedule_id"]] = {**built, "paused": bool(spec.get("paused"))}
        return out

    async def schedule_all(self) -> List[str]:
        """Registers the wanted schedules and reconciles. Returns the sentinel_ids scheduled."""
        wanted = self.wanted()
        done: List[str] = []
        for schedule_id, built in wanted.items():
            try:
                await self._register(built)
                if built["sentinel_id"] not in done:
                    done.append(built["sentinel_id"])
            except Exception as e:
                logger.error(f"❌ [SENTINEL] {built['sentinel_id']}/{built['pipeline']} not scheduled: {e}")
        await self.reconcile(set(wanted))
        return done

    async def reconcile(self, keep: Set[str]) -> List[str]:
        """Deletes this owner's schedules outside `keep`, and the retired ids. Returns the ids deleted."""
        stale: List[str] = [i for i in dict.fromkeys(self.retired + self._off) if i not in keep]
        try:
            async for desc in await self.client.list_schedules():
                try:
                    memo = desc.memo()
                    if inspect.isawaitable(memo):               # temporalio >= 1.x: memo() is async
                        memo = await memo
                    memo = memo or {}
                except Exception:
                    memo = {}
                if memo.get(OWNER_MEMO) == self.owner and desc.id not in keep and desc.id not in stale:
                    stale.append(desc.id)
        except Exception as e:
            logger.warning(f"⚠️ [SENTINEL] {self.owner}: schedules of {self.tenant_id} not listed ({e}); "
                           f"only the retired ids are removed")
        gone: List[str] = []
        for schedule_id in stale:
            try:
                await self.client.get_schedule_handle(schedule_id).delete()
                gone.append(schedule_id)
                logger.info(f"🗑️ [SENTINEL] {self.owner}: removed schedule {schedule_id} ({self.tenant_id}): "
                            f"no enabled sentinel of this owner wants it")
            except Exception:
                pass                                            # never existed, or already gone
        return gone

    def _schedule_id_of(self, spec: Dict[str, Any], name: str) -> List[str]:
        p = spec["pipelines"][name]
        if p.get("trigger") == "webhook":
            return []
        live = {**spec, "enabled": True, "pipelines": {**spec["pipelines"], name: {**p, "enabled": True}}}
        try:
            return [build_pipeline(live, name, self.tenant_id, owner=self.owner)["schedule_id"]]
        except Exception as e:
            logger.warning(f"⚠️ [SENTINEL] {spec.get('sentinel_id')}/{name}: schedule id not worked out ({e})")
            return []

    async def remove_owned(self) -> List[str]:
        """Every schedule of this owner in the tenant's namespace (the tenant is no longer served)."""
        return await self.reconcile(set())

    async def _register(self, built: Dict[str, Any]) -> None:
        from temporalio.client import (Schedule, ScheduleActionStartWorkflow, ScheduleIntervalSpec,
                                       ScheduleOverlapPolicy, SchedulePolicy, ScheduleSpec, ScheduleState)

        schedule_id = built["schedule_id"]
        try:
            await self.client.get_schedule_handle(schedule_id).delete()
            logger.info(f"🗑️ [SENTINEL] replaced schedule {schedule_id}")
        except Exception:
            pass

        sched = built["schedule"]
        if sched.get("cron"):
            spec, cadence = ScheduleSpec(cron_expressions=[sched["cron"]]), f"cron '{sched['cron']}'"
        else:
            every = int(sched["every_min"])
            spec = ScheduleSpec(intervals=[ScheduleIntervalSpec(every=timedelta(minutes=every))])
            cadence = f"every {every} min"
        pol = built.get("policy") or {}
        policy_kw = {}
        if pol:
            policy_kw["policy"] = SchedulePolicy(
                overlap=getattr(ScheduleOverlapPolicy, str(pol.get("overlap", "SKIP")).upper()),
                catchup_window=timedelta(minutes=int(pol.get("catchup_window_min", 30))))

        mission = dict(built["mission"])
        if self.mission_hook:
            mission = self.mission_hook(mission) or mission
        workflow_input = to_mission_request(mission).model_dump()
        state = ({"state": ScheduleState(paused=True, note="paused by the tenant's sentinel spec: run a round with "
                                                           "`temporal schedule trigger`")}
                 if built.get("paused") else {})
        await self.client.create_schedule(
            schedule_id,
            Schedule(action=ScheduleActionStartWorkflow(self.workflow, workflow_input, id=built["workflow_id"],
                                                        task_queue=self.task_queue),
                     spec=spec, **policy_kw, **state),
            memo={OWNER_MEMO: self.owner, SENTINEL_MEMO: built["sentinel_id"]},
        )
        logger.info(f"🛰️ [SENTINEL] {built['sentinel_id']}/{built['pipeline']} → {schedule_id} ({cadence}"
                    f"{', paused' if built.get('paused') else ''}) "
                    f"| steps={[s['step_id'] for s in built['mission']['macro_plan']['steps']]}")
