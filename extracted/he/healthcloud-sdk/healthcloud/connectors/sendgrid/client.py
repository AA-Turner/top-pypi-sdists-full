"""SDK client for the Sendgrid connector.

Routes
------
POST /connectors/sendgrid/send-email
POST /connectors/sendgrid/list-templates
"""

from __future__ import annotations

from typing import Literal

from ...models.base import JsonValue
from ..base import ConnectorClient
from .generated_requests import (
    SendGridListTemplatesRequest,
    SendGridSendEmailRequest,
)
from .models import (
    SendgridListTemplatesResponse,
    SendgridSendEmailResponse,
)

#: Slug used in every gateway path for this connector.
_SLUG = "sendgrid"


class SendgridClient(ConnectorClient):
    """SDK client for the Sendgrid connector.

    Parameters
    ----------
    gateway_url:
        Resolved connectors base URL, e.g.
        ``https://dev-api-connectors.health.cloud``.  Do NOT hardcode a
        hostname here; use :func:`healthcloud.config.resolve_base_url` or
        the ``connectors_gateway_url`` override on ``HCSDK``.
    api_key:
        Sendgrid API key supplied explicitly by the application.
    mode:
        ``"sandbox"`` (default) or ``"live"``. Live mode must be selected
        explicitly when creating the connector client.
    """

    def __init__(
        self,
        gateway_url: str,
        *,
        api_key: str,
        mode: Literal["sandbox", "live"] = "sandbox",
        access_token: str | None = None,
        timeout: float = 30.0,
    ) -> None:
        super().__init__(gateway_url, access_token=access_token, timeout=timeout)
        self._require_credentials("sendgrid", api_key=api_key)
        self._validate_mode(mode)
        self._creds: dict[str, JsonValue] = {"api_key": api_key, "mode": mode}

    def send_email(self, request: SendGridSendEmailRequest) -> SendgridSendEmailResponse:
        to = request.to
        subject = request.subject
        from_email = request.from_email
        html_content = request.html_content
        text_content = request.text_content
        template_id = request.template_id
        dynamic_template_data = request.dynamic_template_data
        cc = request.cc
        bcc = request.bcc
        """Send a transactional email.

        Routes to ``POST /connectors/sendgrid/send-email``.

        Parameters
        ----------
        to:
            Recipient email address.
        subject:
            Email subject line.
        from_email:
            Sender address.  Omit to use the connector-configured default.
        html_content:
            HTML body of the email.
        text_content:
            Plain-text body of the email (fallback for HTML-disabled clients).
        template_id:
            Sendgrid dynamic template ID.  When set, ``html_content`` may be
            omitted and ``dynamic_template_data`` is used to fill the template.
        dynamic_template_data:
            Key-value pairs substituted into the dynamic template.
        cc:
            List of CC email addresses.
        bcc:
            List of BCC email addresses.
        """
        body = self._merge(
            self._creds,
            {
                "to": to,
                "subject": subject,
                "from_email": from_email,
                "html_content": html_content,
                "text_content": text_content,
                "template_id": template_id,
                "dynamic_template_data": dynamic_template_data,
                "cc": cc,
                "bcc": bcc,
            },
        )
        raw = self._post_raw(self._make_path(_SLUG, "send-email"), body)
        return SendgridSendEmailResponse.from_dict(raw)

    def list_templates(self, request: SendGridListTemplatesRequest) -> SendgridListTemplatesResponse:
        _generations = request.generations
        _page_size = request.page_size
        _page_token = request.page_token
        """List dynamic templates in the Sendgrid account.

        Routes to ``POST /connectors/sendgrid/list-templates``.

        Parameters
        ----------
        generations:
            Filter by generation: ``"legacy"``, ``"dynamic"``, or omit for
            both.
        page_size:
            Number of templates to return per page.
        page_token:
            Pagination cursor from the previous response.
        """
        # The gateway's list_templates method does not accept filters. Keep the
        # optional arguments for source compatibility, but do not forward them.
        body = dict(self._creds)
        raw = self._post_raw(self._make_path(_SLUG, "list-templates"), body)
        return SendgridListTemplatesResponse.from_dict(raw)
