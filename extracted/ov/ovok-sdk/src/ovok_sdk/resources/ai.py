"""AI features: translation, natural-language FHIR search and chat."""

from __future__ import annotations

from typing import Any

from ovok_sdk.http.client import HttpClient
from ovok_sdk.http.request import RequestOptions
from ovok_sdk.http.url import QueryParams, path_segment, to_query_string

Resource = dict[str, Any]


class ChatSessionsResource:
    """AI chat sessions; access it as `ovok.ai.chat.sessions`.

    Args:
        http: The HTTP client scoped to the AI routes.
    """

    def __init__(self, http: HttpClient) -> None:
        self._http = http

    def create(self, body: Resource, *, options: RequestOptions | None = None) -> Resource:
        """Start a chat session.

        Args:
            body: The session as the API takes it.
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            The created session.
        """
        return self._http.post("session", body, options=options)

    def list(self, params: QueryParams | None = None, *, options: RequestOptions | None = None) -> Resource:
        """List chat sessions.

        Args:
            params: Optional query parameters passed to the API.
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            The API's list response.
        """
        return self._http.get(f"session{to_query_string(params or {})}", options=options)

    def retrieve(
        self,
        session_id: str,
        params: QueryParams | None = None,
        *,
        options: RequestOptions | None = None,
    ) -> Resource:
        """Read one chat session.

        Args:
            session_id: The session ID.
            params: Optional query parameters passed to the API.
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            The session.
        """
        path = f"session/{path_segment(session_id)}{to_query_string(params or {})}"
        return self._http.get(path, options=options)


class ChatMessagesResource:
    """Messages in an AI chat session; access it as `ovok.ai.chat.messages`.

    Args:
        http: The HTTP client scoped to the AI routes.
    """

    def __init__(self, http: HttpClient) -> None:
        self._http = http

    def list(
        self,
        session_id: str,
        params: QueryParams | None = None,
        *,
        options: RequestOptions | None = None,
    ) -> Resource:
        """List a session's messages.

        Args:
            session_id: The session ID.
            params: Optional query parameters passed to the API.
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            The API's list response.
        """
        path = (
            f"session/{path_segment(session_id)}/message{to_query_string(params or {})}"
        )
        return self._http.get(path, options=options)

    def send(self, session_id: str, body: Resource, *, options: RequestOptions | None = None) -> Resource:
        """Send a message to a session.

        Args:
            session_id: The session ID.
            body: The message as the API takes it.
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            The API's reply.
        """
        return self._http.post(f"session/{path_segment(session_id)}/message", body, options=options)


class AiChatResource:
    """AI chat sessions and their messages; access it as `ovok.ai.chat`.

    Args:
        http: The HTTP client scoped to the AI routes.
    """

    def __init__(self, http: HttpClient) -> None:
        self.sessions = ChatSessionsResource(http)
        self.messages = ChatMessagesResource(http)


class AiResource:
    """Translation, natural-language FHIR search and chat.

    Created by `Ovok`; access it as `ovok.ai`.
    """

    def __init__(self, http: HttpClient) -> None:
        self._ai = http.under("ai")
        self.chat = AiChatResource(self._ai)

    def translate(self, body: Resource, *, options: RequestOptions | None = None) -> Resource:
        """Translate text.

        Args:
            body: The translation request as the API takes it.
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            The translation.
        """
        return self._ai.post("translation", body, options=options)

    def fhir_search(self, body: Resource, *, options: RequestOptions | None = None) -> Resource:
        """Search FHIR data with a natural-language query.

        Args:
            body: The search request as the API takes it.
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            The search result.
        """
        return self._ai.post("fhir/search", body, options=options)
