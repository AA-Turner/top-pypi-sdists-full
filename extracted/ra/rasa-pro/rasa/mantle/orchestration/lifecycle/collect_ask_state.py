"""Per-turn state of collect asks.

Step positions in, booleans out. Finding the active collect on the tracker
stays on ``SkillLifecycle``; advancing steps lives on ``StepRunner`` and
``StepNavigator``.
"""

from __future__ import annotations

from typing import Optional, Sequence, Tuple

from rasa.dialogue_understanding.stack.frames.mantle_stack_frames import (
    OrderedBlockStackFrame,
)

CollectStepPosition = Tuple[str, str]
"""``(frame_id, step_id)`` identifying one collect step on the stack."""


class CollectAskTurnState:
    """Track what happened to collect asks during one user turn.

    Three signals decide whether an empty collect field is a question still
    waiting for its answer (hand the message to the model) or a new question
    (ask deterministically):

    * ``parked``: the step the conversation was already parked on when the
      turn began. The incoming message is the user's reaction to that ask and
      must reach the model once before the step may speak again.
    * ``consumed``: steps that advanced with a value this turn. Landing back
      on one later in the same turn is a new question (paging loops).
    * ``reask``: steps the engine must ask again this turn because the user's
      message was handled as something other than an answer: it queued
      another skill under the resolver that owns the ask, a digression was
      handled and the collect resumed after the model replied, or the model
      answered in prose after the collect's authored ask had already been
      delivered.

    ``SkillExecutor.begin_user_turn`` replaces the instance, which resets it.
    """

    def __init__(self, parked: Optional[CollectStepPosition] = None) -> None:
        self._parked = parked
        self._consumed: set[CollectStepPosition] = set()
        self._reask: set[CollectStepPosition] = set()

    def is_parked_at(self, position: CollectStepPosition) -> bool:
        """Return whether the turn began parked on *position* and still counts so."""
        return self._parked == position

    def release_parked(self, position: CollectStepPosition) -> None:
        """Forget the parked marker when it points at *position*."""
        if self._parked == position:
            self._parked = None

    def consume(self, position: CollectStepPosition) -> None:
        """Record that the ask at *position* advanced with a value.

        The parked marker is released too: once the answer has been taken, a
        later lap of the turn landing back here is a new question.
        """
        self.release_parked(position)
        self._consumed.add(position)

    def was_consumed(self, position: CollectStepPosition) -> bool:
        """Return whether the ask at *position* advanced with a value this turn."""
        return position in self._consumed

    def request_reask(self, position: CollectStepPosition) -> None:
        """Ask *position* again on the next lap of this turn.

        The parked marker is released too: the message that would have been
        handed to the model has already been handled.
        """
        self.release_parked(position)
        self._reask.add(position)

    def reask_requested(self, position: CollectStepPosition) -> bool:
        """Return whether the ask at *position* must be repeated this turn."""
        return position in self._reask

    def needs_fresh_ask(self, position: CollectStepPosition) -> bool:
        """Return whether an empty field at *position* is a new question.

        True when the ask already took its answer this turn or a re-ask was
        requested; either way the answered-but-unrecorded history check must
        not hand the turn back to the model.
        """
        return self.was_consumed(position) or self.reask_requested(position)


def authored_collect_repeats_when_delivered_or_queued(
    utterance: Optional[str],
    queued_consumer_skill_ids: Sequence[str],
    *,
    ask_already_delivered: bool,
) -> bool:
    """Return whether an authored collect repeats for these facts.

    Does not look up the active frame. The caller passes the utterance, the
    consumers queued under the live resolver, and whether that ask was already
    delivered. The question repeats after delivery, and also while a consumer
    is queued, including before the first delivery. With no consumer queued, a
    message that arrives before the ask was delivered stays with the model.
    """
    return bool(utterance) and (
        ask_already_delivered or bool(queued_consumer_skill_ids)
    )


def waiting_consumer_note(
    consumer_skill_id: str,
    resolver_skill_id: str,
    collect_field: Optional[str],
    *,
    question_repeated: bool,
) -> str:
    """Return the ``activate`` result for a consumer queued under a live resolver.

    Tells the model what the queued skill waits for and what happens next, so
    a result with no visible change is not read as a failure. Only claims the
    question was repeated when the engine actually sends it; otherwise the
    model has to carry the conversation forward itself.
    """
    if collect_field is None:
        return (
            f"'{consumer_skill_id}' will start once '{resolver_skill_id}' "
            f"completes. Continue with '{resolver_skill_id}'."
        )
    waiting = f"'{consumer_skill_id}' will start once '{collect_field}' is collected."
    if question_repeated:
        return (
            f"{waiting} The current question has been asked again; wait for the "
            "user's answer."
        )
    return f"{waiting} Ask the user for '{collect_field}'."


def queued_consumer_decline_note(
    consumer_skill_ids: Sequence[str],
    resolver_skill_id: str,
    collect_field: Optional[str],
) -> str:
    """Return the ``cannot_help`` result that holds back a decline once.

    A repeated request for a queued skill reads like something the agent
    cannot do, because the skill cannot start yet. The model gets one chance
    to route it back to ``activate`` before the decline goes through.
    """
    names = ", ".join(f"'{skill_id}'" for skill_id in consumer_skill_ids)
    several = len(consumer_skill_ids) > 1
    task = "are supported tasks" if several else "is a supported task"
    pronoun = "them" if several else "it"
    waits_for = (
        f"'{collect_field}' is collected"
        if collect_field is not None
        else f"'{resolver_skill_id}' completes"
    )
    return (
        f"Not declined: {names} {task} queued until {waits_for}. "
        f"If the user is asking about {pronoun}, call `activate` with {pronoun} "
        f"again. Call `cannot_help` again only if the request is unrelated to "
        f"{pronoun}."
    )


def collect_position_of(frame: OrderedBlockStackFrame) -> CollectStepPosition:
    """Return the ``(frame_id, step_id)`` key of the collect step on *frame*."""
    return frame.frame_id, frame.step_id
