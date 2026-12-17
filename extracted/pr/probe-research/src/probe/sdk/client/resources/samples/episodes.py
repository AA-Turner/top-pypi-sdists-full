"""EpisodesMixin, Client's methods: a run's episodes one step at a time, one episode whole, and the episode an old
rollout link opens, each a dict as the route answers it (twin: app/runs/samples/episodes)."""

from __future__ import annotations

from typing import Any
from urllib.parse import quote

from .... import errors


def _quote(value: Any) -> str:
    return quote(str(value), safe="")


class EpisodesMixin:
    """Part of Client: its methods run with `self` the Client; compose() folds them into Client."""

    def list_episodes(self, run_id: str, *, step: int | None = None, split: str | None = None,
                      group_by: str | None = None, order: str | None = None, cursor: str | None = None,
                      limit: int | None = None, evidence_snapshot: str | None = None, task_key: str | None = None,
                      filter_id: str | None = None, search: str | None = None, sort: str | None = None,
                      direction: str | None = None, then_by: str | None = None) -> dict:  # fmt: skip
        """`GET /v1/runs/{id}/episodes`: one step's episodes (the latest when no ``step``) and the run's steps
        (`EpisodeList`). ``group_by``: episode, environment or recent_rollouts; ``order`` recent: newest first
        (the server ignores it with ``task_key``, ``filter_id``, ``search`` or a sort). ``sort``: a column,
        ``direction`` ascending or descending, ``then_by`` `column:direction` tie-breakers, comma-separated, as the
        Episodes table sorts; pass back `next_cursor`."""
        values = (("step", step), ("split", split), ("group_by", group_by), ("order", order), ("cursor", cursor),
                  ("limit", limit), ("evidence_snapshot", evidence_snapshot), ("task_key", task_key),
                  ("filter_id", filter_id), ("search", search), ("sort", sort), ("direction", direction),
                  ("then_by", then_by))
        query = {name: value for name, value in values if value is not None}
        return self.transport.get(f"/v1/runs/{_quote(run_id)}/episodes", params=query or None)

    def list_all_episodes(self, run_id: str, *, split: str | None = None, filter_id: str | None = None,
                          task_key: str | None = None, cursor: str | None = None, limit: int | None = None,
                          evidence_snapshot: str | None = None) -> dict:  # fmt: skip
        """`GET /v1/runs/{id}/episodes?step=all`: every step's episodes, newest step first and newest first inside a
        step (`EpisodeList`, each row naming its `step`), narrowed by ``split``, ``filter_id`` and ``task_key``. A page
        reads at most 16 steps, so a rare filter can answer few rows and a `next_cursor`: pass it back."""
        values = (("split", split), ("filter_id", filter_id), ("task_key", task_key), ("cursor", cursor),
                  ("limit", limit), ("evidence_snapshot", evidence_snapshot))
        query = {"step": "all", "order": "recent", **{name: value for name, value in values if value is not None}}
        return self.transport.get(f"/v1/runs/{_quote(run_id)}/episodes", params=query)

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
        return self.transport.get(f"/v1/runs/{_quote(run_id)}/episode-tasks", params=query or None)

    def get_episode_rewards(self, run_id: str, *, split: str | None = None, evidence_snapshot: str | None = None,
                            step_from: int | None = None, step_to: int | None = None) -> dict:
        """Recorded mean episode reward per step and how many episodes were graded; `step_from`/`step_to`
        (inclusive) read only those steps."""
        pairs = (("split", split), ("evidence_snapshot", evidence_snapshot), ("step_from", step_from),
                 ("step_to", step_to))
        query = {k: v for k, v in pairs if v is not None}
        return self.transport.get(f"/v1/runs/{_quote(run_id)}/episode-rewards", params=query or None)

    def get_episode_task_history(self, run_id: str, task_key: str, *, evidence_snapshot: str | None = None,
                                 part: str | None = None) -> dict:
        """Passed and failed episode counts at every recorded step for one task. ``part`` (train or eval) adds
        `rows`: one per (step, writing) with its data pass, time (`time_source`: server or producer, never mixed),
        outcome counts, rewards and learning signal."""
        query = {"task_key": task_key}
        if evidence_snapshot is not None:
            query["evidence_snapshot"] = evidence_snapshot
        if part is not None:
            query["part"] = part
        return self.transport.get(f"/v1/runs/{_quote(run_id)}/episode-task-history", params=query)

    def list_episode_task_totals(self, run_id: str, *, part: str | None = None, sort: str | None = None,
                                 direction: str | None = None, search: str | None = None, outcome: str | None = None,
                                 cursor: str | None = None, limit: int | None = None,
                                 evidence_snapshot: str | None = None) -> dict:  # fmt: skip
        """`GET /v1/runs/{id}/episode-task-totals`: one part's (train or eval) tasks over the whole run
        (`EpisodeTaskTotals`), worst first by default: train by least learning signal, eval by last validation
        failed. ``sort``: worst, name, episodes, rate or scored_steps; ``direction`` descending flips it; pass back
        `next_cursor`."""
        values = (("part", part), ("sort", sort), ("direction", direction), ("search", search), ("outcome", outcome),
                  ("cursor", cursor), ("limit", limit), ("evidence_snapshot", evidence_snapshot))
        query = {name: value for name, value in values if value is not None}
        return self.transport.get(f"/v1/runs/{_quote(run_id)}/episode-task-totals", params=query or None)

    def get_episode_task_coverage(self, run_id: str, *, evidence_snapshot: str | None = None) -> dict:
        """The recorded steps and the steps where each task received a grade."""
        query = {"evidence_snapshot": evidence_snapshot} if evidence_snapshot is not None else None
        return self.transport.get(f"/v1/runs/{_quote(run_id)}/episode-task-coverage", params=query)

    def get_episode(self, run_id: str, episode_key: str, *, step: int | None = None,
                    evidence_snapshot: str | None = None, text: int | None = None,
                    epoch_of: str | None = None) -> dict:  # fmt: skip
        """`GET /v1/runs/{id}/episodes/{key}`: one episode whole, its rollouts, branches and turns (`EpisodeDetail`).
        ``step``, the list's step, numbers it as the list does. ``text``: the outline, every message's text cut to
        that many characters (`text_chars` and `is_cut` mark a cut); read a turn whole with `get_branch_turns`.
        ``epoch_of``: a branch id; a resumed run can write the key at one step twice, and the read is that branch's."""
        if episode_key in (".", ".."):  # the client resolves a dot segment away: it would read another route
            raise errors.ValidationError(f"episode key {episode_key!r} cannot be read by key: read it by a branch")
        values = (("step", step), ("evidence_snapshot", evidence_snapshot or None), ("text", text),
                  ("epoch_of", epoch_of))
        query: dict[str, Any] = {name: value for name, value in values if value is not None}
        return self.transport.get(f"/v1/runs/{_quote(run_id)}/episodes/{_quote(episode_key)}", params=query or None)

    def get_branch_episode(self, run_id: str, branch_id: str, *, step: int | None = None,
                           text: int | None = None, evidence_snapshot: str | None = None) -> dict:  # fmt: skip
        """The episode one of its branches (its `id`) belongs to, whole: `episodes/find`, then that episode at
        ``step``, else the step the link names (`EpisodeDetail`), read at ``evidence_snapshot`` when given, in the
        branch's own write epoch (a resumed run's other writing of the key at that step is another rollout)."""
        link = self.find_episode(run_id, sample_id=branch_id)
        if not link.get("episode_key"):
            raise errors.NotFoundError(f"no episode holds branch {branch_id}", status=404)
        return self.get_episode(run_id, link["episode_key"], step=link.get("step") if step is None else step,
                                evidence_snapshot=evidence_snapshot, text=text, epoch_of=branch_id)  # fmt: skip

    def find_episode(self, run_id: str, *, sample_id: str | None = None, key: str | None = None,
                     span_id: str | None = None) -> dict:  # fmt: skip
        """`GET /v1/runs/{id}/episodes/find`: the episode a sample id, a producer/attempt key or an old trial link's
        rollout span belongs to (`EpisodeLink`)."""
        values = (("sample", sample_id), ("key", key), ("span", span_id))
        query = {name: value for name, value in values if value is not None}
        return self.transport.get(f"/v1/runs/{_quote(run_id)}/episodes/find", params=query)
