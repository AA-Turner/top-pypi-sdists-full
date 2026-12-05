"""Describe a Vibe Agents product Session row as a Harness Session."""

from datetime import datetime

from mistralai.vibe.harness.app_server import session as harness_session
from mistralai.vibe_agents.sessions_client import AgentSessionResponse, AgentSessionStatus


def build_session_from_product(product: AgentSessionResponse) -> harness_session.Session:
    """Describe a product session row as a Harness session, before any event is folded."""

    status: harness_session.SessionStatus | harness_session.UnknownValue
    if product.has_ended:
        # Ended: the row carries a termination, even under a status a newer control plane added.
        status = "terminated"
    elif product.status is AgentSessionStatus.UNKNOWN:
        # A status a newer control plane added: kept, so a reader sees it is not one it knows.
        status = harness_session.UnknownValue(product.status_text)
    elif product.status is AgentSessionStatus.WAITING:
        status = "waiting"
    else:
        status = "running"
    session_id = str(product.agent_session_id)
    return harness_session.Session(
        id=session_id,
        root_session_id=str(product.root_session_id or product.agent_session_id),
        parent_session_id=str(product.parent_session_id) if product.parent_session_id is not None else None,
        title=product.title if "title" in product.model_fields_set else product.generated_title,
        archived_at=_datetime_ms(product.archived_at) if product.archived_at is not None else None,
        status=status,
        termination=product.termination,
        created_at=_datetime_ms(product.created_at),
        updated_at=_datetime_ms(product.updated_at),
        content_encrypted=product.content_encrypted,
    )


def _datetime_ms(value: datetime) -> int:
    return int(value.timestamp() * 1000)
