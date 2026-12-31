"""EpisodesMixin, Client's methods: a run's episodes one step at a time, one episode whole, and the episode an old
rollout link opens, each a dict as the route answers it (twin: app/runs/samples/episodes)."""

from __future__ import annotations

from collections.abc import Callable, Sequence
from typing import Any
from urllib.parse import quote

from probe.generated.api_paths import (
    RUN_EPISODE,
    RUN_EPISODES,
    RUN_EPISODES_FIND,
    RUN_EPISODE_DATASET_SCORES,
    RUN_EPISODE_REWARDS,
    RUN_EPISODE_TASKS,
    RUN_EPISODE_TASK_COVERAGE,
    RUN_EPISODE_TASK_HISTORY,
    RUN_EPISODE_TASK_TOTALS,
)

from .... import errors


def _quote(value: Any) -> str:
    return quote(str(value), safe="")


def _check_was_read(answer: dict, rows: str, was_read: Callable[[dict], bool], **asked: Any) -> dict:
    """An older server drops an argument it does not know and answers everything as if it were what was asked.
    `was_read`: whether a row comes from a server that knows it."""
    named = [name for name, value in asked.items() if value is not None]
    if named and not all(map(was_read, (answer or {}).get(rows) or ())):
        raise errors.ValidationError(f"this Probe server predates `{'` and `'.join(named)}` here, and answered as if not asked: "
                                     "update the server, or read without it")
    return answer


class EpisodesMixin:
    """Part of Client: its methods run with `self` the Client; compose() folds them into Client."""

    def list_episodes(self, run_id: str, *, step: int | None = None, split: str | None = None,
                      group_by: str | None = None, order: str | None = None, cursor: str | None = None,
                      limit: int | None = None, evidence_snapshot: str | None = None, task_key: str | None = None,
                      filter_id: str | None = None, search: str | None = None, sort: str | None = None,
                      direction: str | None = None, then_by: str | None = None,
                      dataset: str | None = None) -> dict:  # fmt: skip
        """`GET /v1/runs/{id}/episodes`: one step's episodes (the latest when no ``step``) and the run's steps
        (`EpisodeList`). ``group_by``: episode, environment or recent_rollouts; ``order`` recent: newest first
        (the server ignores it with ``task_key``, ``filter_id``, ``search`` or a sort). ``sort``: a column,
        ``direction`` ascending or descending, ``then_by`` `column:direction` tie-breakers, comma-separated, as the
        Episodes table sorts; pass back `next_cursor`. ``dataset``: only episodes of tasks from it ("": from none)."""
        values = (("step", step), ("split", split), ("group_by", group_by), ("order", order), ("cursor", cursor),
                  ("limit", limit), ("evidence_snapshot", evidence_snapshot), ("task_key", task_key),
                  ("filter_id", filter_id), ("search", search), ("sort", sort), ("direction", direction),
                  ("then_by", then_by), ("dataset", dataset))
        query = {name: value for name, value in values if value is not None}
        answer = self.transport.get(RUN_EPISODES.format(run_ref=_quote(run_id)), params=query or None)
        return _check_was_read(answer, "episodes", lambda row: row.get("dataset_name") == dataset, dataset=dataset or None)

    def list_all_episodes(self, run_id: str, *, split: str | None = None, filter_id: str | None = None,
                          task_key: str | None = None, cursor: str | None = None, limit: int | None = None,
                          evidence_snapshot: str | None = None, dataset: str | None = None) -> dict:  # fmt: skip
        """`GET /v1/runs/{id}/episodes?step=all`: every step's episodes, newest step first and newest first inside a
        step (`EpisodeList`, each row naming its `step`), narrowed by ``split``, ``filter_id``, ``task_key`` and ``dataset``. A page
        reads at most 16 steps, so a rare filter can answer few rows and a `next_cursor`: pass it back."""
        values = (("split", split), ("filter_id", filter_id), ("task_key", task_key), ("cursor", cursor),
                  ("limit", limit), ("evidence_snapshot", evidence_snapshot), ("dataset", dataset))
        query = {"step": "all", "order": "recent", **{name: value for name, value in values if value is not None}}
        answer = self.transport.get(RUN_EPISODES.format(run_ref=_quote(run_id)), params=query)
        return _check_was_read(answer, "episodes", lambda row: row.get("dataset_name") == dataset, dataset=dataset or None)

    def list_episode_tasks(self, run_id: str, *, step: int | None = None, split: str | None = None,
                           cursor: str | None = None, limit: int | None = None, search: str | None = None,
                           sort: str | None = None, direction: str | None = None, show_mixed_only: bool | None = None,
                           filter_id: str | None = None, name_search: str | None = None,
                           selected_task_key: str | None = None, evidence_snapshot: str | None = None,
                           then_by: str | None = None, coverage_source: str | None = None) -> dict:
        """One page of task headers with grading totals for the selected step; ``then_by``: `column:direction`
        tie-breakers, comma-separated; ``coverage_source`` `native_mixed`: a `scoredSteps` sort counts archived
        steps too, as the page sorts."""
        values = (("step", step), ("split", split), ("cursor", cursor), ("limit", limit), ("search", search),
                  ("sort", sort), ("direction", direction), ("then_by", then_by), ("mixed_only", show_mixed_only),
                  ("filter_id", filter_id),
                  ("name_search", name_search), ("selected_task_key", selected_task_key), ("evidence_snapshot", evidence_snapshot),
                  ("coverage_source", coverage_source))
        query = {key: value for key, value in values if value is not None}
        return self.transport.get(RUN_EPISODE_TASKS.format(run_ref=_quote(run_id)), params=query or None)

    def get_episode_rewards(self, run_id: str, *, split: str | None = None, evidence_snapshot: str | None = None,
                            step_from: int | None = None, step_to: int | None = None) -> dict:
        """Recorded mean episode reward per step and how many episodes were graded; `step_from`/`step_to`
        (inclusive) read only those steps."""
        pairs = (("split", split), ("evidence_snapshot", evidence_snapshot), ("step_from", step_from),
                 ("step_to", step_to))
        query = {k: v for k, v in pairs if v is not None}
        return self.transport.get(RUN_EPISODE_REWARDS.format(run_ref=_quote(run_id)), params=query or None)

    def get_episode_task_history(self, run_id: str, task_key: str, *, evidence_snapshot: str | None = None,
                                 part: str | None = None, dataset: str | None = None) -> dict:
        """Passed and failed episode counts at every recorded step for one task. ``part`` (train or eval) adds
        `rows`: one per (step, writing) with its data pass, time (`time_source`: server or producer, never mixed),
        outcome counts, rewards, learning signal and what broke. ``task_key`` may be the task's `stable_id`; ``dataset``
        reads only its episodes in that one ("": in none)."""
        query = {"task_key": task_key}
        if evidence_snapshot is not None:
            query["evidence_snapshot"] = evidence_snapshot
        if part is not None:
            query["part"] = part
        if dataset is not None:
            query["dataset"] = dataset
        answer = self.transport.get(RUN_EPISODE_TASK_HISTORY.format(run_ref=_quote(run_id)), params=query)
        return _check_was_read(answer, "rows", lambda row: "breaks" in row, dataset=dataset)

    def list_episode_task_totals(self, run_id: str, *, part: str | None = None, sort: str | None = None,
                                 direction: str | None = None, search: str | None = None, outcome: str | None = None,
                                 cursor: str | None = None, limit: int | None = None,
                                 evidence_snapshot: str | None = None, dataset: str | None = None,
                                 broke: str | None = None, stable_ids: Sequence[str] = (),
                                 has_facts: bool | None = None) -> dict:  # fmt: skip
        """`GET /v1/runs/{id}/episode-task-totals`: one part's (train or eval) tasks over the whole run
        (`EpisodeTaskTotals`), worst first by default: train by least learning signal, eval by last validation
        failed. ``sort``: worst, name, episodes, rate, scored_steps, signal_steps or newly_passing (improved by more
        than luck first, then first passes); ``direction`` descending flips it; pass back `next_cursor`. ``dataset``:
        only its tasks ("": tasks with none); ``outcome`` never_passed: failed and never passed; ``broke``: a break
        code (`breaks`' keys); ``stable_ids``: only these tasks, at most 50; ``search`` also finds a whole stable ID.
        ``has_facts`` adds what the whole part has: its resumes and `break_codes` (None: not counted yet)."""
        values = (("part", part), ("sort", sort), ("direction", direction), ("search", search), ("outcome", outcome),
                  ("cursor", cursor), ("limit", limit), ("evidence_snapshot", evidence_snapshot), ("dataset", dataset),
                  ("broke", broke), ("stable_id", list(stable_ids) or None), ("facts", has_facts))
        query = {name: value for name, value in values if value is not None}
        answer = self.transport.get(RUN_EPISODE_TASK_TOTALS.format(run_ref=_quote(run_id)), params=query or None)
        return _check_was_read(answer, "tasks", lambda row: "stable_id" in row, dataset=dataset, broke=broke, stable_ids=stable_ids or None)

    def get_episode_dataset_scores(self, run_id: str, *, part: str | None = None,
                                   evidence_snapshot: str | None = None) -> dict:  # fmt: skip
        """`GET /v1/runs/{id}/episode-dataset-scores`: one part's (eval by default) pass rate and average score at each
        step, per dataset and over all of them (`EpisodeDatasetScores`), whether each changed by more than luck, and
        where the run was resumed."""
        values = (("part", part), ("evidence_snapshot", evidence_snapshot))
        query = {name: value for name, value in values if value is not None}
        return self.transport.get(RUN_EPISODE_DATASET_SCORES.format(run_ref=_quote(run_id)), params=query or None)

    def get_episode_task_coverage(self, run_id: str, *, evidence_snapshot: str | None = None) -> dict:
        """The recorded steps and the steps where each task received a grade."""
        query = {"evidence_snapshot": evidence_snapshot} if evidence_snapshot is not None else None
        return self.transport.get(RUN_EPISODE_TASK_COVERAGE.format(run_ref=_quote(run_id)), params=query)

    def get_episode(self, run_id: str, episode_key: str, *, step: int | None = None,
                    evidence_snapshot: str | None = None, text: int | None = None,
                    epoch_of: str | None = None, dataset: str | None = None) -> dict:  # fmt: skip
        """`GET /v1/runs/{id}/episodes/{key}`: one episode whole, its rollouts, samples and turns (`EpisodeDetail`).
        ``step``, the list's step, numbers it as the list does. ``text``: the outline, every message's text cut to
        that many characters (`text_chars` and `is_cut` mark a cut); read a turn whole with `get_sample_turns`.
        ``epoch_of``: a sample id; a resumed run can write the key at one step twice, and the read is that sample's.
        ``dataset``: not found when the episode is another dataset's."""
        if episode_key in (".", ".."):  # the client resolves a dot segment away: it would read another route
            raise errors.ValidationError(f"episode key {episode_key!r} cannot be read by key: read it by a sample")
        values = (("step", step), ("evidence_snapshot", evidence_snapshot or None), ("text", text),
                  ("epoch_of", epoch_of), ("dataset", dataset))
        query: dict[str, Any] = {name: value for name, value in values if value is not None}
        return self.transport.get(RUN_EPISODE.format(run_ref=_quote(run_id), episode_key=_quote(episode_key)), params=query or None)

    def get_sample_episode(self, run_id: str, sample_id: str, *, step: int | None = None,
                           text: int | None = None, evidence_snapshot: str | None = None) -> dict:  # fmt: skip
        """The episode one of its samples (its `id`) belongs to, whole: `episodes/find`, then that episode at
        ``step``, else the step the link names (`EpisodeDetail`), read at ``evidence_snapshot`` when given, in the
        sample's own write epoch (a resumed run's other writing of the key at that step is another rollout)."""
        link = self.find_episode(run_id, sample_id=sample_id)
        if not link.get("episode_key"):
            raise errors.NotFoundError(f"no episode holds sample {sample_id}", status=404)
        return self.get_episode(run_id, link["episode_key"], step=link.get("step") if step is None else step,
                                evidence_snapshot=evidence_snapshot, text=text, epoch_of=sample_id)  # fmt: skip

    def find_episode(self, run_id: str, *, sample_id: str | None = None, key: str | None = None,
                     timeline_event_id: str | None = None) -> dict:  # fmt: skip
        """`GET /v1/runs/{id}/episodes/find`: the episode a sample id, a producer/attempt key or an old trial link's
        rollout event belongs to (`EpisodeLink`)."""
        values = (("sample", sample_id), ("key", key), ("timeline_event_id", timeline_event_id))
        query = {name: value for name, value in values if value is not None}
        return self.transport.get(RUN_EPISODES_FIND.format(run_ref=_quote(run_id)), params=query)
