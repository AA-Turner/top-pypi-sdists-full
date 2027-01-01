"""The `ovok.chat` namespace: chat between patients and their care team."""

from __future__ import annotations

import secrets
from collections.abc import Mapping
from typing import Any

from ovok_sdk.config import OvokSettings
from ovok_sdk.errors import OvokConnectionError, OvokErrorDetails, OvokServiceError
from ovok_sdk.http.client import HttpClient
from ovok_sdk.http.request import HttpRequest, RequestOptions, timeout_for
from ovok_sdk.http.transport import OvokRequest
from ovok_sdk.http.url import path_segment, to_search_query
from ovok_sdk.paging import Page, cursor_pages

JsonObject = Mapping[str, Any]
CHAT_PATH = "v1/chat"
THREADS_PATH = "threads"
ATTACHMENTS_PATH = "attachments"
CLIENT_ID_BYTES = 16
CRLF = "\r\n"


def _thread_path(thread_id: str) -> str:
    return f"{THREADS_PATH}/{path_segment(thread_id)}"


def _messages_path(thread_id: str) -> str:
    return f"{_thread_path(thread_id)}/messages"


class ChatThreadsResource:
    """Threads the signed-in person takes part in; access it as `ovok.chat.threads`.

    Args:
        chat: The HTTP client scoped to the chat routes.
    """

    def __init__(self, chat: HttpClient) -> None:
        self._chat = chat

    def open(self, body: JsonObject, *, options: RequestOptions | None = None) -> Any:
        """Open a thread about a patient, or return the open one with the same people.

        Args:
            body: `patient` and `participants` as references, and an optional `title`.
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            The thread.
        """
        return self._chat.post(THREADS_PATH, body, options=options)

    def list(self, params: JsonObject | None = None, *, options: RequestOptions | None = None) -> Page[Any]:
        """List threads, most recently active first.

        Args:
            params: Optional `patient` reference, `updatedSince` (ISO time) and `limit`.
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            A page of threads that loads later pages on demand.
        """
        query = dict(params or {})
        return cursor_pages(
            lambda cursor: self._chat.get(
                f"{THREADS_PATH}{to_search_query({**query, 'cursor': cursor})}", options=options
            )
        )

    def retrieve(self, thread_id: str, *, options: RequestOptions | None = None) -> Any:
        """Read one thread.

        Args:
            thread_id: The thread ID.
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            The thread, with its last message and unread count.
        """
        return self._chat.get(_thread_path(thread_id), options=options)


class ChatThreadMessagesResource:
    """Messages in a thread; access it as `ovok.chat.messages`.

    Args:
        chat: The HTTP client scoped to the chat routes.
    """

    def __init__(self, chat: HttpClient) -> None:
        self._chat = chat

    def list(
        self,
        thread_id: str,
        params: JsonObject | None = None,
        *,
        options: RequestOptions | None = None,
    ) -> Page[Any]:
        """List a thread's messages, newest first.

        Args:
            thread_id: The thread ID.
            params: Optional `since` (ISO time) and `limit`.
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            A page of messages that loads older pages on demand.
        """
        path = _messages_path(thread_id)
        query = dict(params or {})
        return cursor_pages(
            lambda cursor: self._chat.get(f"{path}{to_search_query({**query, 'cursor': cursor})}", options=options)
        )

    def send(self, thread_id: str, body: JsonObject, *, options: RequestOptions | None = None) -> Any:
        """Send a message; a retry with the same `clientId` answers the message already sent.

        Args:
            thread_id: The thread ID.
            body: `text`, optional `attachments` (IDs from `ovok.chat.attachments.upload`),
                `replyTo` and `clientId`; a random `clientId` is added when there is none.
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            The message.
        """
        client_id = body.get("clientId")
        message = {**body, "clientId": secrets.token_hex(CLIENT_ID_BYTES) if client_id is None else client_id}
        request = HttpRequest("POST", _messages_path(thread_id), message, idempotent=True)
        return self._chat.send(request, options=options)

    def attachment_link(
        self,
        thread_id: str,
        message_id: str,
        attachment_id: str,
        *,
        options: RequestOptions | None = None,
    ) -> Any:
        """Get a link that downloads a message's attachment.

        Args:
            thread_id: The thread ID.
            message_id: The message ID.
            attachment_id: The attachment ID.
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            `url`, usable without a bearer, and `expiresAt`.
        """
        path = f"{_messages_path(thread_id)}/{path_segment(message_id)}/attachments/{path_segment(attachment_id)}"
        return self._chat.get(path, options=options)


class ChatAttachmentsResource:
    """Files to send in chat messages; access it as `ovok.chat.attachments`.

    Args:
        chat: The HTTP client scoped to the chat routes.
        settings: The client's settings; the file goes to the store through its transport.
    """

    def __init__(self, chat: HttpClient, settings: OvokSettings) -> None:
        self._chat = chat
        self._settings = settings

    def upload(self, *, file: bytes, file_name: str, content_type: str, options: RequestOptions | None = None) -> Any:
        """Upload a file to send with a message.

        Args:
            file: The file's content.
            file_name: The file's name.
            content_type: `application/pdf`, `image/png`, `image/jpeg` or `image/webp`.
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            The attachment: `id`, `title` and `contentType`. Send its `id` in a message's `attachments`.

        Raises:
            OvokConnectionError: The file store could not be reached.
            OvokServiceError: The file store refused the file.
        """
        file_details = {"fileName": file_name, "contentType": content_type}
        target = dict(self._chat.post(ATTACHMENTS_PATH, file_details, options=options))
        upload = target.pop("upload")
        body, form_type = _multipart_form(upload["fields"], file, file_name, content_type)
        self._store(upload["url"], body, form_type, options=options)
        return target

    def link(self, attachment_id: str, *, options: RequestOptions | None = None) -> Any:
        """Get a link that downloads an attachment you uploaded.

        Args:
            attachment_id: The attachment ID.
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            `url`, usable without a bearer, and `expiresAt`.
        """
        return self._chat.get(f"{ATTACHMENTS_PATH}/{path_segment(attachment_id)}", options=options)

    def _store(self, url: str, body: bytes, form_type: str, *, options: RequestOptions | None = None) -> None:
        timeout = timeout_for(options, self._settings.timeout)
        request = OvokRequest("POST", url, {"Content-Type": form_type}, body, timeout)
        try:
            stored = self._settings.transport(request)
        except OvokConnectionError as error:
            raise OvokConnectionError(OvokErrorDetails("Could not reach the file store.")) from error
        if not stored.is_success:
            message = f"The file store refused the file ({stored.status})."
            raise OvokServiceError(OvokErrorDetails(message, status=stored.status))


class ChatResource:
    """Chat between patients and their care team.

    Created by `Ovok`; access it as `ovok.chat`.

    Args:
        http: The client's HTTP client.
        settings: The client's settings.
    """

    def __init__(self, http: HttpClient, settings: OvokSettings) -> None:
        self._chat = http.under(CHAT_PATH)
        self.threads = ChatThreadsResource(self._chat)
        self.messages = ChatThreadMessagesResource(self._chat)
        self.attachments = ChatAttachmentsResource(self._chat, settings)

    def read(self, thread_id: str, body: JsonObject | None = None, *, options: RequestOptions | None = None) -> None:
        """Mark a thread read for the signed-in person.

        Args:
            thread_id: The thread ID.
            body: Optional `readAt` (ISO time); defaults to now.
            options: Per-request options; `timeout` overrides the client's.
        """
        self._chat.post(f"{_thread_path(thread_id)}/read", body or {}, options=options)


def _multipart_form(fields: Mapping[str, str], file: bytes, file_name: str, content_type: str) -> tuple[bytes, str]:
    boundary = secrets.token_hex(CLIENT_ID_BYTES)
    parts = [_form_part(boundary, f'name="{_quoted(name)}"', str(value).encode()) for name, value in fields.items()]
    file_disposition = f'name="file"; filename="{_quoted(file_name)}"'
    parts.append(_form_part(boundary, file_disposition, file, content_type))
    return b"".join([*parts, f"--{boundary}--{CRLF}".encode()]), f"multipart/form-data; boundary={boundary}"


def _form_part(boundary: str, disposition: str, content: bytes, content_type: str | None = None) -> bytes:
    type_line = "" if content_type is None else f"Content-Type: {content_type}{CRLF}"
    head = f"--{boundary}{CRLF}Content-Disposition: form-data; {disposition}{CRLF}{type_line}{CRLF}"
    return head.encode() + content + CRLF.encode()


def _quoted(value: str) -> str:
    return value.replace('"', "%22").replace("\r", "%0D").replace("\n", "%0A")
