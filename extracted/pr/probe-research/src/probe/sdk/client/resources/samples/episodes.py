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
                      limit: int | None = None, evidence_snapshot: str | None = None) -> dict:  # fmt: skip
        """`GET /v1/runs/{id}/episodes`: one step's episodes (the latest when no ``step``) and the run's steps
        (`EpisodeList`). ``group_by``: episode, environment or recent_rollouts; ``order`` recent: newest first;
        pass back `next_cursor`."""
        values = (("step", step), ("split", split), ("group_by", group_by), ("order", order), ("cursor", cursor),
                  ("limit", limit), ("evidence_snapshot", evidence_snapshot))
        query = {name: value for name, value in values if value is not None}
        return self.transport.get(f"/v1/runs/{_quote(run_id)}/episodes", params=query or None)

    def get_episode_rewards(self, run_id: str, *, split: str | None = None, evidence_snapshot: str | None = None) -> dict:
        """Recorded mean episode reward per step and how many episodes were graded."""
        query = {k: v for k, v in (("split", split), ("evidence_snapshot", evidence_snapshot)) if v is not None}
        return self.transport.get(f"/v1/runs/{_quote(run_id)}/episode-rewards", params=query or None)

    def get_episode_task_history(self, run_id: str, task_key: str, *, evidence_snapshot: str | None = None) -> dict:
        """Passed and failed episode counts at every recorded step for one task."""
        query = {"task_key": task_key}
        if evidence_snapshot is not None:
            query["evidence_snapshot"] = evidence_snapshot
        return self.transport.get(f"/v1/runs/{_quote(run_id)}/episode-task-history", params=query)

    def get_episode(self, run_id: str, episode_key: str, *, step: int | None = None,
                    evidence_snapshot: str | None = None, text: int | None = None) -> dict:  # fmt: skip
        """`GET /v1/runs/{id}/episodes/{key}`: one episode whole, its rollouts, branches and turns (`EpisodeDetail`).
        ``step``, the list's step, numbers it as the list does. ``text``: the outline, every message's text cut to
        that many characters (`text_chars` and `is_cut` mark a cut); read a turn whole with `get_branch_turns`."""
        if episode_key in (".", ".."):  # the client resolves a dot segment away: it would read another route
            raise errors.ValidationError(f"episode key {episode_key!r} cannot be read by key: read it by a branch")
        values = (("step", step), ("evidence_snapshot", evidence_snapshot or None), ("text", text))
        query: dict[str, Any] = {name: value for name, value in values if value is not None}
        return self.transport.get(f"/v1/runs/{_quote(run_id)}/episodes/{_quote(episode_key)}", params=query or None)

    def get_branch_episode(self, run_id: str, branch_id: str, *, step: int | None = None,
                           text: int | None = None) -> dict:  # fmt: skip
        """The episode one of its branches (its `id`) belongs to, whole: `episodes/find`, then that episode at
        ``step``, else the step the link names (`EpisodeDetail`)."""
        link = self.find_episode(run_id, sample_id=branch_id)
        if not link.get("episode_key"):
            raise errors.NotFoundError(f"no episode holds branch {branch_id}", status=404)
        return self.get_episode(run_id, link["episode_key"], step=link.get("step") if step is None else step,
                                text=text)  # fmt: skip

    def find_episode(self, run_id: str, *, sample_id: str | None = None, key: str | None = None,
                     span_id: str | None = None) -> dict:  # fmt: skip
        """`GET /v1/runs/{id}/episodes/find`: the episode a sample id, a producer/attempt key or an old trial link's
        rollout span belongs to (`EpisodeLink`)."""
        values = (("sample", sample_id), ("key", key), ("span", span_id))
        query = {name: value for name, value in values if value is not None}
        return self.transport.get(f"/v1/runs/{_quote(run_id)}/episodes/find", params=query)
