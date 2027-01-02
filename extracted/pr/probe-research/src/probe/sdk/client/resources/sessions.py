"""SessionsResource (client.sessions, typed reads) and SessionsMixin, Client's methods: captured
coding-agent sessions, their transcripts and ATIF export (twin: app/capture/sessions)."""

from __future__ import annotations

from probe.generated.api_paths import (
    SESSION,
    SESSIONS,
    SESSION_CREATED,
    SESSION_DELETION,
    SESSION_MEDIA_BY_SHA256,
    SESSION_MEDIA_BY_SHA256_CONTENT,
    SESSION_MESSAGES,
    SESSION_MESSAGES_SENT,
    SESSION_RUN_ALERTS,
    SESSION_SUBSCRIPTIONS,
    SESSION_TRAJECTORY,
    SESSION_TRANSCRIPT,
    SESSION_UNDELETE,
    SESSION_WORK,
)

from ....generated.sdk_models import (
    SessionCreatedOut,
    SessionListOut,
    SessionMediaOut,
    SessionRunAlertsOut,
    SessionTrajectoryOut,
    SessionTranscriptOut,
    SessionWorkOut,
)
from ..renamed import make_renamed
from ..resource import Resource

from ... import errors


#: The agent a captured session belongs to when a caller names none: the
#: harness that was first and is still the most common. Part of the session
#: document's identity server-side, not a filter.
DEFAULT_SESSION_SOURCE = "claude_code"


class SessionsMixin:
    """Part of Client: its methods run with `self` the Client; compose() folds them into Client."""

    # -- captured coding-agent sessions ---------------------------------------

    def list_team_sessions(
        self, *, project_id: str | None = None, limit: int | None = None, cursor: str | None = None,
        query: str | None = None, order: str | None = None, owner: str | None = None, since: str | None = None,
        until: str | None = None,
    ) -> dict:
        """``GET /v1/sessions``: the team's captured agent sessions (one project's with ``project_id``), a page
        at a time; ``owner``/``since``/``until``/``query`` narrow it as in ``list_runs``."""
        filters = {
            key: value
            for key, value in {
                "project_id": project_id, "limit": limit, "cursor": cursor, "query": query, "order": order,
                "owner": owner, "since": since, "until": until,
            }.items()
            if value is not None
        }
        return self.transport.get(SESSIONS, params=filters or None)

    def get_session_media(self, session_id: str, sha256: str, *, source: str | None = None) -> dict:
        """``GET /v1/sessions/{id}/media/{sha256}``: an image pasted into a session (a short-lived URL to it)."""
        filters = {"source": source} if source is not None else None
        return self.transport.get(SESSION_MEDIA_BY_SHA256.format(session_id=session_id, sha256=sha256), params=filters)

    def download_session_media(self, session_id: str, sha256: str, *, source: str | None = None) -> bytes:
        """``GET /v1/sessions/{id}/media/{sha256}/content``: a keyed team's pasted image, its bytes (the URL
        `get_session_media` gives such a team; another team's URL is storage's own)."""
        filters = {"source": source} if source is not None else None
        return self.transport.request(
            "GET", SESSION_MEDIA_BY_SHA256_CONTENT.format(session_id=session_id, sha256=sha256), params=filters, idempotent=True
        ).content

    def get_session_run_alerts(self, session_id: str) -> dict:
        """``GET /v1/sessions/{id}/run-alerts``: the alerts owed to a session: its runs', and what it is subscribed to
        (``run_id`` is None for a machine's)."""
        return self.transport.get(SESSION_RUN_ALERTS.format(session_id=session_id))

    def subscribe(self, session_id: str, kind: str, subject_id: str, *, alerts: list[str] | None = None) -> dict:
        """``POST /v1/sessions/{id}/subscriptions``: tell this chat what happens on a ``thread``, ``run``, ``project`` or
        ``machine`` (``alerts``: only these kinds). Again changes the kinds alone, so it is safe to resend."""
        body = {"kind": kind, "id": subject_id, "alerts": alerts}
        return self.transport.request(
            "POST", SESSION_SUBSCRIPTIONS.format(session_id=session_id), json_body=body, idempotent=True
        ).json()

    def list_subscriptions(self, session_id: str) -> dict:
        """``GET /v1/sessions/{id}/subscriptions``: what this chat is subscribed to, oldest first."""
        return self.transport.get(SESSION_SUBSCRIPTIONS.format(session_id=session_id))

    def unsubscribe(self, session_id: str, kind: str, subject_id: str) -> dict:
        """``DELETE /v1/sessions/{id}/subscriptions``: ``{"removed": False}`` when it was not subscribed."""
        return self.transport.request(
            "DELETE", SESSION_SUBSCRIPTIONS.format(session_id=session_id), params={"kind": kind, "id": subject_id}, idempotent=True
        ).json()

    # The old names, one release: each warns.
    follow_alerts = make_renamed(subscribe, "follow_alerts")
    list_followed_alerts = make_renamed(list_subscriptions, "list_followed_alerts")
    stop_following_alerts = make_renamed(unsubscribe, "stop_following_alerts")

    def session_work(self, session_id: str, *, limit: int | None = None) -> dict:
        """``GET /v1/sessions/{id}/work`` — everything one captured session
        touched, grouped by entity type.

        An unknown well-formed id answers EMPTY rather than 404 (the route is
        deliberately not an oracle for another product's ids), so absence of
        work is not proof the session never existed -- the transcript read is
        the existence check.
        """
        params = {"limit": limit} if limit is not None else None
        return self.transport.get(SESSION_WORK.format(session_id=session_id), params=params)

    def send_session_message(self, session_id: str, body: str) -> dict | None:
        """``POST /v1/sessions/{id}/messages`` — a message for a running session
        of your own: Probe on its computer hands it to the agent at the agent's next
        prompt or tool call (and wakes an idle Claude Code or pi). Sent with a
        token, it reaches the agent as from one of your agent sessions (this
        one, when the request names it), never as from you. 403 for another
        person's session, 429 past 20 a minute. Returns the message with its
        ``state`` (``queued``, ``unreachable``: Probe on its computer did not
        check in for 2.5 min, ...) and ``reachable``. Probe not answering: queued under its own key,
        sent once Probe is back and said once however often it is resent
        (None; outbox T9.20). A refusal raises."""
        return self.send("POST", SESSION_MESSAGES.format(session_id=session_id), {"body": body}, raise_permanent=True)

    def list_session_messages(self, session_id: str) -> dict:
        """``GET /v1/sessions/{id}/messages/sent`` -- the newest 20 messages sent to one of your chats, newest
        first, by anyone: each with its ``sender``, ``state`` and the agent's ``answer``. A chat you may not read
        has ``can_send`` false, its ``reason`` and no messages."""
        return self.transport.get(SESSION_MESSAGES_SENT.format(session_id=session_id))

    def delete_session(self, session_id: str, *, dry_run: bool = False) -> dict:
        """``DELETE /v1/sessions/{id}`` -- delete one of your captured sessions
        (research-os 0411). It is hidden from search at once and deleted for
        good after ``purge_after`` (7 days), unless ``undelete_session`` undoes
        it first; the owner is emailed. Answers the request (``state``,
        ``purge_after``, ``can_undo``, ``note``); an existing request is
        answered again, never doubled. ``dry_run`` checks and describes, and
        writes nothing. 403 for a teammate's session or an agent's credential,
        and (``detail.code`` ``workspace_write_denied``) for one linked to a
        project you cannot write: its deletion would roll that project's page
        back, so ask one of its writers or an admin. 404 for an id the team has
        never seen."""
        resp = self.transport.request(
            "DELETE",
            SESSION.format(session_id=session_id),
            params={"dry_run": "true"} if dry_run else None,
            idempotent=True,
        )
        return resp.json()

    def undelete_session(self, session_id: str) -> dict:
        """``POST /v1/sessions/{id}/undelete`` -- undo ``delete_session`` while
        its window is open. 409 once the deletion has started."""
        return self.transport.post(SESSION_UNDELETE.format(session_id=session_id), None, idempotent=True)

    def session_deletion(self, session_id: str) -> dict:
        """``GET /v1/sessions/{id}/deletion`` -- where your deletion of this
        session stands. 404 when you asked for none."""
        return self.transport.get(SESSION_DELETION.format(session_id=session_id))

    def session_created(self, session_id: str) -> dict:
        """``GET /v1/sessions/{id}/created`` — the ids of every project,
        experiment and run that session CREATED (research-os 0291), not merely
        touched: ``{session_id, project_ids, run_ids, truncated}``. An unknown
        well-formed id answers empty, as ``session_work`` does."""
        return self.transport.get(SESSION_CREATED.format(session_id=session_id))

    def session_transcript(self, session_id: str, *, source: str = DEFAULT_SESSION_SOURCE) -> dict:
        """``GET /v1/sessions/{id}/transcript`` — the complete normalized
        transcript captured for one session.

        ``source`` names the agent that recorded it (``claude_code`` /
        ``codex``) and is part of the document's identity, not a filter: the
        same id under the wrong source 404s. The content is the normalized,
        secret-gated document the engine indexed, not the agent's raw local
        JSONL -- the capture pipeline strips bookkeeping payloads first.
        """
        return self.transport.get(
            SESSION_TRANSCRIPT.format(session_id=session_id), params={"source": source}
        )

    def session_trajectory(
        self,
        session_id: str,
        *,
        source: str = DEFAULT_SESSION_SOURCE,
        step_from: int = 1,
        step_limit: int = 200,
    ) -> dict:
        """``GET /v1/sessions/{id}/trajectory`` — one page of the session as an
        ATIF trajectory (Harbor's Agent Trajectory Interchange Format), written
        when the session ends: ``{session_id, agent, total_steps, step_from,
        next_step_from, trajectory}``. 404 with ``reason`` ``not_built`` means
        there is none to serve (still running, or too large); read the transcript."""
        return self.transport.get(
            SESSION_TRAJECTORY.format(session_id=session_id),
            params={"source": source, "step_from": step_from, "step_limit": step_limit},
        )

    def export_session_trajectory(self, session_id: str, *, source: str = DEFAULT_SESSION_SOURCE) -> dict:
        """The whole trajectory as one ATIF document: every page of
        ``session_trajectory`` with the steps joined in order. Valid ATIF for
        Harbor, Phoenix or Transluce. The trajectory never carries tool
        arguments or tool output. Raises ``errors.ServerError`` when the pages
        do not add up to the document (a cursor that stops early, or a
        trajectory rewritten between pages), never a silently partial one."""
        step_from = 1
        document: dict | None = None
        total: int | None = None
        steps: list = []
        while True:
            page = self.session_trajectory(
                session_id, source=source, step_from=step_from, step_limit=2000
            )
            trajectory = page["trajectory"]
            if document is None:
                document = {k: v for k, v in trajectory.items() if k != "steps"}
                total = page.get("total_steps")
            elif page.get("total_steps") != total:
                raise errors.ServerError("the session's trajectory changed while it was read")
            steps.extend(trajectory.get("steps") or [])
            following = page.get("next_step_from")
            if following is None:
                break
            if following <= step_from:
                raise errors.ServerError(f"trajectory paging stopped at step {step_from}")
            step_from = following
        assert document is not None
        if total is not None and len(steps) != total:
            raise errors.ServerError(f"trajectory pages held {len(steps)} of {total} steps")
        document["steps"] = steps
        return document


class SessionsResource(Resource):
    """`client.sessions`: typed reads of one captured coding-agent session."""

    __slots__ = ()

    def list(
        self, *, project_id: str | None = None, limit: int | None = None, cursor: str | None = None,
        query: str | None = None, order: str | None = None, owner: str | None = None, since: str | None = None,
        until: str | None = None,
    ) -> SessionListOut:
        """`Client.list_team_sessions` as a `SessionListOut`."""
        return self._to_model(SessionListOut, self._client.list_team_sessions(
            project_id=project_id, limit=limit, cursor=cursor, query=query, order=order, owner=owner, since=since,
            until=until))

    def get_media(self, session_id: str, sha256: str, *, source: str | None = None) -> SessionMediaOut:
        """`Client.get_session_media` as a `SessionMediaOut`."""
        return self._to_model(SessionMediaOut, self._client.get_session_media(session_id, sha256, source=source))

    def get_run_alerts(self, session_id: str) -> SessionRunAlertsOut:
        """`Client.get_session_run_alerts` as a `SessionRunAlertsOut`."""
        return self._to_model(SessionRunAlertsOut, self._client.get_session_run_alerts(session_id))

    def get_work(self, session_id: str, *, limit: int | None = None) -> SessionWorkOut:
        """`Client.session_work` as a `SessionWorkOut`."""
        return self._to_model(SessionWorkOut, self._client.session_work(session_id, limit=limit))

    def get_created(self, session_id: str) -> SessionCreatedOut:
        """`Client.session_created` as a `SessionCreatedOut`."""
        return self._to_model(SessionCreatedOut, self._client.session_created(session_id))

    def get_transcript(
        self, session_id: str, *, source: str = DEFAULT_SESSION_SOURCE,
    ) -> SessionTranscriptOut:
        """`Client.session_transcript` as a `SessionTranscriptOut`."""
        return self._to_model(
            SessionTranscriptOut,
            self._client.session_transcript(session_id, source=source),
        )

    def get_trajectory(
        self, session_id: str, *, source: str = DEFAULT_SESSION_SOURCE, step_from: int = 1,
        step_limit: int = 200,
    ) -> SessionTrajectoryOut:
        """`Client.session_trajectory` as a `SessionTrajectoryOut`."""
        return self._to_model(
            SessionTrajectoryOut,
            self._client.session_trajectory(
                session_id, source=source, step_from=step_from, step_limit=step_limit,
            ),
        )
