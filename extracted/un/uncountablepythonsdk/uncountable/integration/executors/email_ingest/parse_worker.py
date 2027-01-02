import base64
import email.policy
import itertools
import json
import os
import resource
import sys
from collections.abc import Callable
from email.message import EmailMessage, MIMEPart
from email.parser import BytesParser
from email.policy import Policy
from typing import NoReturn

MEMORY_LIMIT_BYTES = 512 * 1024 * 1024
CPU_TIME_LIMIT_SECONDS = 10
MAX_MIME_PARTS = 200
MAX_MIME_DEPTH = 8
# SYNC: EmailParseFailureReason in parsed_email.py
PART_LIMIT_EXCEEDED = "part_limit_exceeded"
DEPTH_LIMIT_EXCEEDED = "depth_limit_exceeded"


def _limit_own_resources() -> None:
    resource.setrlimit(resource.RLIMIT_AS, (MEMORY_LIMIT_BYTES, MEMORY_LIMIT_BYTES))
    resource.setrlimit(
        resource.RLIMIT_CPU, (CPU_TIME_LIMIT_SECONDS, CPU_TIME_LIMIT_SECONDS)
    )


def _write_result(*, result: dict[str, object]) -> None:
    sys.stdout.write(json.dumps(result))
    sys.stdout.flush()


def _exit_with_failure(*, reason: str) -> NoReturn:
    _write_result(result={"kind": "failure", "reason": reason})
    os._exit(0)


def _part_counting_factory() -> Callable[..., EmailMessage]:
    part_numbers = itertools.count(1)

    def create_part(*, policy: Policy) -> EmailMessage:
        if next(part_numbers) > MAX_MIME_PARTS:
            _exit_with_failure(reason=PART_LIMIT_EXCEEDED)
        return EmailMessage(policy=policy)

    return create_part


def _tree_depth(*, message: EmailMessage) -> int:
    depth = 0
    level: list[MIMEPart] = [message]
    while level:
        depth += 1
        level = [child for part in level for child in part.iter_parts()]
    return depth


def _addresses(*, message: EmailMessage, header_name: str) -> list[str]:
    header = message[header_name]
    if header is None:
        return []
    return [address.addr_spec for address in header.addresses]


def _optional_header(*, message: EmailMessage, header_name: str) -> str | None:
    header = message[header_name]
    return None if header is None else str(header)


def _attachment_content(*, part: EmailMessage) -> bytes:
    if part.get_content_type() == "message/rfc822":
        return next(part.iter_parts()).as_bytes()
    if part.is_multipart():
        return part.as_bytes()
    content = part.get_payload(decode=True)
    assert isinstance(content, bytes)
    return content


def _attachment(*, part: EmailMessage) -> dict[str, object]:
    return {
        "file_name": part.get_filename(),
        "content_type": part.get_content_type(),
        "content": base64.b64encode(_attachment_content(part=part)).decode("ascii"),
    }


def _parsed_result(*, message: EmailMessage) -> dict[str, object]:
    body = message.get_body(preferencelist=("plain",))
    return {
        "kind": "parsed",
        "from_addresses": _addresses(message=message, header_name="From"),
        "to_addresses": _addresses(message=message, header_name="To"),
        "cc_addresses": _addresses(message=message, header_name="Cc"),
        "subject": _optional_header(message=message, header_name="Subject"),
        "date": _optional_header(message=message, header_name="Date"),
        "message_id": _optional_header(message=message, header_name="Message-ID"),
        "plain_text_body": None if body is None else body.get_content(),
        "authentication_results": [
            str(header) for header in message.get_all("Authentication-Results", [])
        ],
        "attachments": [_attachment(part=part) for part in message.iter_attachments()],
    }


def main() -> None:
    _limit_own_resources()
    parser = BytesParser(
        policy=email.policy.default.clone(
            message_factory=_part_counting_factory(), raise_on_defect=True
        )
    )
    message = parser.parse(sys.stdin.buffer)
    if _tree_depth(message=message) > MAX_MIME_DEPTH:
        _exit_with_failure(reason=DEPTH_LIMIT_EXCEEDED)
    _write_result(result=_parsed_result(message=message))


if __name__ == "__main__":
    main()
