"""
What the signals of one round start: each is new, a repeat of a mission that is there, or held.

Dhruv ran this loop after resolving each signal's DNA. It is here so that Sutram's intake and Dhruv's step decide by the
same code while sentinels move from one to the other (local_ai_guardian docs/plans/active/one-way-into-sutram-2027-01-02.md).
The rules are in repeats.py and admission.py; the caller brings the way a mission is started (`ignite`).
"""
import uuid
from typing import Any, Awaitable, Callable, Dict, List, Optional

from guardianhub import get_logger
from guardianhub.agents.mission_ledger import MissionLedgerClient, make_ref
from guardianhub.sentinels.admission import Policy, decide, rank, running_missions, started_today
from guardianhub.sentinels.envelope import signal_view
from guardianhub.sentinels.repeats import (
    HANDLED_OUTCOMES, UNANSWERED_RETRIES_PER_SCAN, admission_facts, began_with, candidate_of,
    close_intake_rows, consolidation_base, fresh_run_session, hold_decision, ignite_all, ignition_record,
    is_alert_lineage, is_replay, latest_run_session, line_timestamp, mission_record, model_outage, occurrence_state,
    open_mission_state, recent_diagnoses, record_mission_dna, record_recurrence, record_still_firing, record_turn,
    recurrence_of, rollout_near, thread_base, thread_turns, unanswered_runs)

logger = get_logger(__name__)


# What Dhruv hands downstream (Sutram -> specialists) is a mission input that Temporal copies into every activity
# of the mission. The full DNA went three times (mission_dna, upstream_context.dna_blueprint and again inside
# target_entity), each carrying the ~5 KB LLM-written canonical_intent that no downstream agent reads: about half
# of a 46 KB input and ~1.3 MB of history per mission. The full record still goes to the ledger's DNA step.
_CANONICAL_INTENT_EXCERPT = 400
NOT_STARTED = ("DEFERRED", "FAILED")


def downstream_dna(dna: Any) -> Any:
    """The DNA blueprint as sent downstream: canonical_intent shortened to an excerpt."""
    if not isinstance(dna, dict):
        return dna
    meta = dna.get("metadata")
    if not isinstance(meta, dict) or not meta.get("canonical_intent"):
        return dna
    meta = dict(meta)
    intent = str(meta.pop("canonical_intent"))
    meta["canonical_intent_excerpt"] = intent[:_CANONICAL_INTENT_EXCERPT]
    return {**dna, "metadata": meta}


def mailbox_owner(content_payload: Dict[str, Any], raw_attrs: Dict[str, Any]) -> Dict[str, Any]:
    """{"requested_by": <owner>} for mail mailroom collected: the mailbox's owner, so the mission is theirs in the
    studio. A user's own mailbox ("asha@firm.in"): that user. The firm's ("tenant:office@firm.in", or "tenant" with
    the account alongside): the firm mailbox's account. The sender stays source_user (whose DPDP consent the
    CONSENT_VALIDATION gate checks); the reply still goes out from the mailbox the mail came to (raw `mailbox`)."""
    if not isinstance(content_payload, dict) or content_payload.get("source_pod") != "mailroom":
        return {}
    raw = raw_attrs or {}
    mailbox = str(raw.get("mailbox") or "").strip().lower()
    if mailbox.startswith("tenant"):
        account = mailbox.partition(":")[2] or str(raw.get("account") or "").strip().lower()
        return {"requested_by": account} if "@" in account else {}
    return {"requested_by": mailbox} if "@" in mailbox else {}


def downstream_record(record: Any) -> Any:
    """The incident record as sent downstream, without the copies that ride alongside it: its dna_blueprint
    (sent once, separately) and the lexicon's batch_step (a second copy of content_payload)."""
    if not isinstance(record, dict):
        return record
    slim = {k: v for k, v in record.items() if k != "dna_blueprint"}
    lex = slim.get("ashtadhyayi_lexicon")
    if isinstance(lex, dict) and "batch_step" in lex:
        slim["ashtadhyayi_lexicon"] = {k: v for k, v in lex.items() if k != "batch_step"}
    return slim


async def hand_off(client: MissionLedgerClient, tenant_id: str, session_id: str, context: Dict[str, Any], *,
                             parent_session_id: str, template_id: str, sub_objective: str,
                             trace_id: str, metadata: Dict[str, Any], lineage_key: Optional[str] = None):
    """
    Register the child Sutram mission (linked to its parent) and store its upstream context as
    step 'upstream_context'. Returns a ledger reference, or None if the ledger is unavailable.
    """
    try:
        if client is None:
            return None
        # lineage_key: Ashtadhyayi lineage (lin:…); template_id: the DNA version (dna:…:v<n>)
        await client.link_lineage(
            session_id, lineage_key, template_id,
            agent_name="sutram", sub_objective=sub_objective,
            parent_session_id=parent_session_id, trace_id=trace_id, metadata_info=metadata,
        )
        await client.put_step(session_id, "upstream_context", status="COMPLETED", attained=True,
                              step_name="Upstream context (Dhruv)", agent_name="dhruv-service",
                              summary=str(context.get("fault_pattern") or "upstream context")[:500], data=context)
        return make_ref("upstream_context", context, session_id=session_id)
    except Exception as e:
        logger.warning(f"⚠️ [LEDGER] Hand-off for {session_id} not stored ({e}); sending inline")
        return None


async def never_started(ledger: MissionLedgerClient, session_id: str, mission: Dict[str, Any]) -> bool:
    """The mission was recorded, and its start failed, was put off, or was cut short before anything was noted of it."""
    started = await ignition_record(ledger, session_id)
    if started is None:
        return str(mission.get("status") or "").upper() == "PENDING"
    return started.get("outcome") in NOT_STARTED


async def start_missions(dna_map: Dict[str, Any], *, tenant_id: str, ledger: Optional[MissionLedgerClient],
                         ignite: Callable[[Dict[str, Any]], Awaitable[Dict[str, Any]]],
                         heartbeat: Callable[[str], None] = lambda said: None,
                         board: Optional[Dict[str, Any]] = None, request: Optional[Dict[str, Any]] = None,
                         default_source_user: str = "NO_USER_PASSED", again: bool = False,
                         policy: Optional[Policy] = None) -> Dict[str, Any]:
    """dna_map: {entity: the signal with its lineage and DNA (Dhruv's analyze_mission_dna)}. board, request: the round's
    mission board and request, for what its missions have in common. again: these signals were sent before, so one whose mission
    never started is no duplicate. policy: how many may run, else the environment's (admission.Policy). Returns every entity's outcome, and the counts."""
    mission_board, mission_request = board or {}, request or {}
    global_context_frame = mission_board.get("global_context_frame") or mission_request.get("global_context_frame", "GENERIC_AUDIT")
    dna_contract = mission_request.get("dna_expectation_contract") or mission_board.get("dna_expectation_contract", {}) or {}
    purpose_label = dna_contract.get("purpose_label", "DPDP_COMPLIANCE_AUDIT")

    items: List[Dict[str, Any]] = []
    task_map: Dict[str, str] = {}
    outcomes: Dict[str, Dict[str, Any]] = {}
    model_down, model_checked = None, False   # runs the model never answered: see hold_decision
    due: Dict[str, Dict[str, Any]] = {}       # incident base -> a fault that may start a run in this scan
    repeats: Dict[str, List[Any]] = {}        # incident base -> its further sightings in this scan
    once: List[str] = []                      # sessions of the signals that arrive once, started by this scan
    intake_refs: Dict[str, str] = {}   # entity_key -> incident ref (Akshi intake row LOKI-<ref>)
    if isinstance(dna_map, dict) and dna_map:
        async def _hold(key: str, session_id: str, decision: Dict[str, Any], sighting: Dict[str, Any], line_ts) -> None:
            """The finished run keeps absorbing this sighting."""
            n = await record_recurrence(ledger, session_id, sighting, line_ts=line_ts, kind="held",
                                        regression=bool(decision.get("regression")))
            outcomes[key] = {"outcome": "CONSOLIDATED", "session_id": session_id,
                             "detail": f"{decision['reason']}; {n} occurrence(s) recorded"}
            logger.info(
                f"🧷 [SIGHTING_CONSOLIDATED] {session_id} | {decision['reason']} | occurrence #{n} | "
                f"lineage={sighting.get('lineage_key')} workload={sighting.get('workload')}")

        async def _start(*, entity_key, record, mode, thread_key, signal_ref, entity_session_id,
                         incident_base, sighting, line_ts, occ, turns, previous,
                         entity_context, lineage_key, template_id, dna_template, title, trace_id,
                         item_source_user, mission_ref_id, item_purpose, content_payload, raw_attrs, dna_blueprint,
                         reasoning, candidate=None) -> str:
            """Give the mission its session, its ledger records and its envelope; ignited with the others below."""
            if ledger:
                # Never start a new mission on a Sutram thread that already ran (its state would carry over)
                # (a thread's earlier turn is not superseded: it closes on its own result)
                entity_session_id = await fresh_run_session(ledger, entity_session_id, incident_base,
                                                            supersede=mode == "sightings")
                task_map[entity_key] = entity_session_id
                if mode == "sightings":
                    # The sighting that starts this run is a sighting too: record it on the run, carrying the
                    # previous run's record. Without it a fault's record stopped at the last absorbed sighting
                    # (E86BEC30: "last 3.3 d ago" while R3 had just been started by the same alert).
                    await record_recurrence(ledger, entity_session_id, sighting, line_ts=line_ts, kind="new_run",
                                            regression=bool(previous and previous.get("regression")), seed=occ)
                else:
                    n = await record_turn(ledger, entity_session_id, mode, thread_key, signal_ref, seed=turns)
                    logger.info(
                        f"🧵 [THREAD_TURN] {entity_session_id} | mode={mode} | thread={thread_key} | turn {n} "
                        f"| signal {signal_ref}")
            if previous:
                entity_context["previous_run"] = previous  # the run this one follows (regression / rate jump / hold over)

            context_ref = await hand_off(
                ledger,
                tenant_id, entity_session_id, entity_context,
                parent_session_id=mission_board.get("session_id"),
                lineage_key=lineage_key, template_id=dna_template or template_id,
                sub_objective=title, trace_id=trace_id,
                metadata={"tenant_id": tenant_id, "source_user": item_source_user,
                          "mission_reference_id": mission_ref_id, "purpose_code": item_purpose,
                          **mailbox_owner(content_payload, raw_attrs)},
            )

            unified_envelope = {
                "session_id": entity_session_id,
                "trace_id": trace_id,
                "tenant_id": tenant_id,
                "source_user": item_source_user,
                "mission_reference_id": mission_ref_id,
                "mission_dna": downstream_dna(dna_blueprint) or None,     # None: Sutram's DNA_RESOLUTION gate
                # whether it can wait for a place, and how important it is (Sutram's waiting list)
                "admission": admission_facts(record, mode, candidate),
                "global_context_frame": global_context_frame,
                "purpose_code": item_purpose,
                "template_id": template_id,
                "sub_objective": title,
                "reasoning": reasoning,
                "agent_name": mission_request.get("agent_name", "akshi-agent-service"),
                "callback_url": mission_request.get("callback_url"),
                "sutram_base_url": mission_request.get("sutram_base_url"),
                "dna_expectation_contract": dna_contract,
                "intent": title,  # Sutram stores this as the mission's sub_objective
                "lineage_key": lineage_key,
                "parent_session_id": mission_board.get("session_id"),
                # Used locally to build the briefing (detected errors); not forwarded to Sutram
                "target_entity": downstream_record(record),
                # Context for Sutram and the specialists it dispatches: a ledger reference when the
                # hand-off was stored, otherwise just this entity's record inline (never the whole board)
                "mission_board": {"anchored_data": {"upstream_context": context_ref or entity_context}},
                "context_ref": {"session_id": entity_session_id, "step_id": "upstream_context"} if context_ref else None,
            }

            # The mission's DNA is a first-class ledger step: Sutram (and anyone reading the mission) works from it
            if ledger and dna_blueprint:
                await record_mission_dna(ledger, entity_session_id, record, item_purpose)
            items.append({"entity_key": entity_key, "session_id": entity_session_id,
                          "envelope": unified_envelope, "client": ledger})
            return entity_session_id

        for idx, (entity_key, record) in enumerate(dna_map.items()):
            if not isinstance(record, dict) or entity_key in ["attained", "status", "step_id", "summary_narrative"]:
                continue
            status = record.get("resolution_status")
            if status and status != "SUCCESS":
                logger.warning(
                    f"⏭️ [SUTRAM_SKIP] {entity_key} | resolution_status={status} | "
                    f"{record.get('error') or ''} | not dispatched"
                )
                continue

            content_payload = record.get("content_payload", record) if isinstance(record.get("content_payload"), dict) else record
            raw_attrs = content_payload.get("raw_attributes", {}) or record.get("raw_attributes", {}) or {}
            dna_blueprint = record.get("dna_blueprint", {}) or {}
            fault_pattern = record.get("fault_pattern", "unclassified_fault")

            mission_ref_id = (
                    record.get("mission_reference_id") or
                    content_payload.get("mission_reference_id") or
                    f"REF-{uuid.uuid4().hex[:8]}"
            )

            template_id = mission_board.get("template_id") or mission_request.get("template_id", "aiops-telemetry-governance")
            template_prefix = str(template_id).replace("-", "_").upper()
            entity_session_id = f"{template_prefix}-{mission_ref_id}"
            intake_refs[entity_key] = mission_ref_id
            trace_id = mission_board.get("trace_id") or mission_request.get("trace_id") or f"tr_{mission_ref_id}"

            item_source_user = (
                    record.get("source_user") or
                    content_payload.get("source_user") or
                    raw_attrs.get("sender") or
                    default_source_user
            )

            title = content_payload.get("short_description") or raw_attrs.get("title") or f"Mission_{entity_key}"
            # The entity's own DPDP purpose (mailroom sets it on mail) wins over the pipeline's label: Sutram's
            # CONSENT_VALIDATION gate checks the source user's consent for exactly this purpose.
            item_purpose = content_payload.get("purpose_code") or purpose_label
            reasoning = content_payload.get("description") or raw_attrs.get("reasoning") or fault_pattern

            # 📒 Hand the entity's context to the new Sutram mission through the ledger
            # (stored under the child session) instead of carrying it in the request.
            entity_context = {
                "target_entity": downstream_record(record),
                "entity_key": entity_key,
                "dna_blueprint": downstream_dna(dna_blueprint),
                "fault_pattern": fault_pattern,
                "parent_session_id": mission_board.get("session_id"),
                "source_template_id": template_id,
            }
            lineage_key = record.get("pure_lineage_key") or (record.get("lineage") or {}).get("lineage_key")
            dna_template = dna_blueprint.get("template_id") if isinstance(dna_blueprint, dict) else None
            task_map[entity_key] = entity_session_id

            # One mission per fault family on a workload (DNA lineage + workload), not per CNN fingerprint.
            # A sighting is added to that mission's "still happening" record (ledger step 'recurrences') while the
            # run is live, or while a finished run holds it (hold_decision); only otherwise does a new run start.
            workload = (record.get("canonical_id") or content_payload.get("canonical_id")
                        or raw_attrs.get("container") or raw_attrs.get("pod"))
            workload_ns = content_payload.get("namespace") or raw_attrs.get("namespace")
            # What a repeat means is the DNA's call (metadata.recurrence): sightings (above), a thread (one mission
            # per thread key, each signal a new turn) or none (one mission per signal)
            recurrence = recurrence_of(record)
            mode, thread_key = recurrence["mode"], recurrence["key"]
            errors = (content_payload.get("detected_errors") or [])[:1]
            signal_ref = signal_view(record).get("reference") or mission_ref_id
            if mode == "thread":
                incident_base = thread_base(template_prefix, lineage_key, thread_key)
            elif mode == "none":
                incident_base = entity_session_id
            else:
                incident_base = consolidation_base(template_prefix, lineage_key, workload, workload_ns,
                                                   entity_session_id, error=errors[0] if errors else None)
            error_line = content_payload.get("log_chunk_trace") or (errors[0] if errors else "")
            line_ts = line_timestamp(error_line)
            verdict = content_payload.get("verdict") if isinstance(content_payload.get("verdict"), dict) else {}
            sighting = {"parent_session_id": mission_board.get("session_id"), "incident_id": mission_ref_id,
                        "fingerprint": verdict.get("fingerprint"), "lineage_key": lineage_key,
                        "workload": workload, "error": str(errors[0])[:300] if errors else None}
            occ: Dict[str, Any] = {}
            turns: Dict[str, Any] = {}
            previous = None
            if ledger and mode != "sightings":
                entity_session_id = await latest_run_session(ledger, incident_base)
                task_map[entity_key] = entity_session_id
                prior = await mission_record(ledger, entity_session_id)
                turns = await thread_turns(ledger, entity_session_id) if prior else {}
                if prior and again and await never_started(ledger, entity_session_id, prior):
                    logger.info(f"🔁 [SIGNAL_AGAIN] {entity_session_id} | {signal_ref} | its mission never started")
                elif prior and (mode == "none" or signal_ref in (turns.get("refs") or [])):
                    outcomes[entity_key] = {"outcome": "DUPLICATE_SIGNAL", "session_id": entity_session_id,
                                            "detail": f"signal {signal_ref} already started {entity_session_id} "
                                                      f"(recurrence {mode})"}
                    logger.info(
                        f"🪞 [DUPLICATE_SIGNAL] {entity_session_id} | {signal_ref} | mode={mode} | not started again")
                    continue
                if prior and mode == "thread":
                    previous = {"session_id": entity_session_id, "status": prior.get("status"),
                                "reason": f"next turn of thread {thread_key}", "regression": False,
                                "occurrences": turns.get("turns")}
            elif ledger:
                entity_session_id = await latest_run_session(ledger, incident_base)
                task_map[entity_key] = entity_session_id
                occ = await occurrence_state(ledger, entity_session_id)
                if is_replay(occ, line_ts):
                    if is_alert_lineage(lineage_key):
                        # A re-sent alert is not a new sighting, but the alert is still firing now
                        await record_still_firing(ledger, entity_session_id)
                    outcomes[entity_key] = {"outcome": "REPLAYED_LINE", "session_id": entity_session_id,
                                            "detail": f"log line at {line_ts.isoformat()} is not newer than "
                                                      f"{occ.get('last_line_ts')}; not counted"}
                    logger.info(
                        f"⏪ [SIGHTING_REPLAY] {entity_session_id} | line {line_ts.isoformat()} <= last "
                        f"{occ.get('last_line_ts')} | ignored | lineage={lineage_key} workload={workload}")
                    continue
            else:
                occ = {}
            if incident_base in due:      # the same fault twice in one scan: it shares the first one's fate
                repeats.setdefault(incident_base, []).append((entity_key, sighting, line_ts))
                continue
            live = await open_mission_state(ledger, entity_session_id) if ledger and mode == "sightings" else None
            if live:
                n = await record_recurrence(ledger, entity_session_id, sighting, line_ts=line_ts, kind="open")
                outcomes[entity_key] = {"outcome": "ALREADY_ACTIVE", "session_id": entity_session_id,
                                        "detail": f"last ignition {live.get('outcome')} at {live.get('at')}; "
                                                  f"{n} occurrence(s) recorded"}
                logger.info(
                    f"♻️ [SUTRAM_ALREADY_ACTIVE] {entity_session_id} | {live.get('outcome')} since {live.get('at')} "
                    f"| occurrence #{n} added to the open mission | lineage={lineage_key} workload={workload}")
                continue
            if ledger and mode == "sightings":
                mission_row = await mission_record(ledger, entity_session_id)
                diagnoses = await recent_diagnoses(ledger, incident_base, entity_session_id)
                unanswered = await unanswered_runs(ledger, incident_base, entity_session_id, diagnoses)
                if any(unanswered[:1]) and not model_checked:
                    model_down, model_checked = await model_outage(ledger), True
                decision = hold_decision(mission_row, await ignition_record(ledger, entity_session_id), occ,
                                         diagnoses=diagnoses, unanswered=unanswered, model_down=model_down)
                if decision["hold"]:
                    await _hold(entity_key, entity_session_id, decision, sighting, line_ts)
                    continue
                rollout = None if is_alert_lineage(lineage_key) else await rollout_near(
                    errors[0] if errors else None, error_line, line_ts, workload_ns, workload)
                if rollout and rollout["expected"]:
                    # Nothing to investigate unless it goes on: its next line, after the rollout, starts the run
                    if mission_row:
                        await record_recurrence(ledger, entity_session_id, {**sighting, "rollout": rollout["of"]},
                                                line_ts=line_ts, kind="rollout")
                    outcomes[entity_key] = {"outcome": "DURING_ROLLOUT", "rollout": rollout, "detail": rollout["note"],
                                            "session_id": entity_session_id if mission_row else None}
                    logger.info(f"🚚 [DURING_ROLLOUT] no mission | {rollout['note']} | "
                                                  f"lineage={lineage_key} workload={workload}")
                    continue
                if began_with(rollout, occ):
                    # aiops starts from it (its investigator's first hypothesis)
                    content_payload["recent_rollout"] = entity_context["recent_rollout"] = rollout
                    logger.info(f"🚚 [AFTER_ROLLOUT] {entity_session_id} | {rollout['note']}")
                if mission_row:
                    previous = {"session_id": entity_session_id, "status": mission_row.get("status"),
                                "reason": decision["reason"], "regression": bool(decision.get("regression")),
                                "occurrences": occ.get("count")}

            mission = dict(entity_key=entity_key, record=record, mode=mode, thread_key=thread_key,
                        signal_ref=signal_ref, entity_session_id=entity_session_id, incident_base=incident_base, sighting=sighting,
                        line_ts=line_ts, occ=occ, turns=turns, previous=previous,
                        entity_context=entity_context, lineage_key=lineage_key, template_id=template_id, dna_template=dna_template,
                        title=title, trace_id=trace_id, item_source_user=item_source_user, mission_ref_id=mission_ref_id,
                        item_purpose=item_purpose, content_payload=content_payload, raw_attrs=raw_attrs, dna_blueprint=dna_blueprint,
                        reasoning=reasoning)
            if ledger and mode == "sightings":
                # Chosen below, together with this round's other due missions
                due[incident_base] = {"mission": mission, "decision": decision, "candidate": candidate_of(
                    incident_base, record, mode, entity_session_id, mission_row, occ, diagnoses,
                    await ignition_record(ledger, entity_session_id))}
            else:
                # A mail, a post, a request: it arrives once and nothing keeps it for later, so it starts now
                # whatever its DNA's when_full says, and takes a place before the faults are considered
                once.append(await _start(**mission))

        # Faults that a model outage left without an answer all come due together: a few per scan
        extra = rank([d["candidate"] for d in due.values() if d["decision"].get("retry")])[UNANSWERED_RETRIES_PER_SCAN:]
        waits = {c.key: f"{due[c.key]['decision']['reason']}; waits for the next scan "
                        f"({UNANSWERED_RETRIES_PER_SCAN} retries started in this one)" for c in extra}
        policy = policy or Policy.from_env()
        ready = [d["candidate"] for k, d in due.items() if k not in waits]
        running = await running_missions(ledger) | set(once) if ready and policy.max_running else set()
        today = await started_today(ledger, policy.timezone) + len(once) if ready and policy.max_per_day else 0
        limited = set()
        for d in decide(ready, policy, running, today):
            key, reason = d.candidate.key, due[d.candidate.key]["decision"]["reason"]
            if not d.start:
                waits[key] = f"{d.reason}; number {d.place} of {len(ready)} due, waits for its next sighting ({reason})"
                limited.add(key)
                continue
            mission = due[key]["mission"]
            if mission["previous"]:
                logger.info(
                    f"🔁 [NEW_RUN] {key} | {reason} | previous {mission['previous']['session_id']}")
            sid = await _start(**mission, candidate=d.candidate)
            for again_key, again, again_ts in repeats.get(key, []):
                n = await record_recurrence(ledger, sid, again, line_ts=again_ts, kind="open")
                task_map[again_key] = sid
                outcomes[again_key] = {"outcome": "ALREADY_ACTIVE", "session_id": sid,
                                       "detail": f"being started by this scan; {n} occurrence(s) recorded"}
        for key, reason in waits.items():
            mission = due[key]["mission"]
            # Held by the limit: not dated by its log line, so the same alert, sent again, may start the run later
            for held_key, held, held_ts in [(mission["entity_key"], mission["sighting"], mission["line_ts"]),
                                            *repeats.get(key, [])]:
                await _hold(held_key, mission["entity_session_id"], {**due[key]["decision"], "reason": reason},
                            {**held, "waiting": True} if key in limited else held,
                            None if key in limited else held_ts)


    if items and ledger is None:
        for it in items:
            outcomes[it["entity_key"]] = {"outcome": "DEFERRED", "session_id": it["session_id"],
                                          "detail": "mission ledger unavailable: not started without a record"}
    elif items:
        outcomes.update(await ignite_all(items, ignite, heartbeat))

    if ledger is not None:
        await close_intake_rows(ledger, outcomes, intake_refs)

    counts: Dict[str, int] = {}
    for o in outcomes.values():
        counts[o["outcome"]] = counts.get(o["outcome"], 0) + 1
    handled = sum(n for k, n in counts.items() if k in HANDLED_OUTCOMES)
    summary = " · ".join(f"{k.lower()} {n}" for k, n in sorted(counts.items())) or "nothing to start"
    (logger.info if handled == len(outcomes) else logger.warning)(
        f"{'✅' if handled == len(outcomes) else '⚠️'} [START_MISSIONS] {len(outcomes)} mission(s): {summary}")

    return {"status": "COMPLETED" if handled == len(outcomes) else "PARTIAL" if handled else "FAILED",
            "attained": handled > 0 or not outcomes, "summary": summary, "counts": counts, "outcomes": outcomes,
            "dispatched_missions_count": counts.get("IGNITED", 0) + counts.get("HIBERNATING", 0),
            "task_map": task_map}
