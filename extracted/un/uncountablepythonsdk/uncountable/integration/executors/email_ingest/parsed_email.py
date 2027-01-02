import enum
import pathlib
import subprocess
import sys
import tempfile

import msgspec

PARSE_WALL_CLOCK_LIMIT_SECONDS = 30
RESULT_BYTES_PER_MESSAGE_BYTE = 2
PARSE_WORKER_PATH = pathlib.Path(__file__).with_name("parse_worker.py")


class EmailParseFailureReason(enum.StrEnum):
    # SYNC: the failure reasons that parse_worker.py writes
    PART_LIMIT_EXCEEDED = "part_limit_exceeded"
    DEPTH_LIMIT_EXCEEDED = "depth_limit_exceeded"
    WORKER_FAILED = "worker_failed"
    TIMEOUT = "timeout"
    RESULT_TOO_LARGE = "result_too_large"


class EmailAttachment(msgspec.Struct, kw_only=True, frozen=True):
    file_name: str | None
    content_type: str
    content: bytes


class ParsedEmail(
    msgspec.Struct, kw_only=True, frozen=True, tag_field="kind", tag="parsed"
):
    from_addresses: tuple[str, ...]
    to_addresses: tuple[str, ...]
    cc_addresses: tuple[str, ...]
    subject: str | None
    date: str | None
    message_id: str | None
    plain_text_body: str | None
    authentication_results: tuple[str, ...]
    attachments: tuple[EmailAttachment, ...]


class EmailParseFailure(
    msgspec.Struct, kw_only=True, frozen=True, tag_field="kind", tag="failure"
):
    reason: EmailParseFailureReason


type EmailParseResult = ParsedEmail | EmailParseFailure


def _wait_for_worker(*, worker: subprocess.Popen[bytes]) -> int | EmailParseFailure:
    try:
        return worker.wait(timeout=PARSE_WALL_CLOCK_LIMIT_SECONDS)
    except subprocess.TimeoutExpired:
        worker.kill()
        worker.wait()
        return EmailParseFailure(reason=EmailParseFailureReason.TIMEOUT)


def parse_email_message(
    *, raw_message: bytes, message_byte_cap: int
) -> EmailParseResult:
    max_result_bytes = message_byte_cap * RESULT_BYTES_PER_MESSAGE_BYTE
    with (
        tempfile.TemporaryFile() as message_file,
        tempfile.TemporaryFile() as result_file,
    ):
        message_file.write(raw_message)
        message_file.seek(0)
        with subprocess.Popen(
            [sys.executable, "-I", str(PARSE_WORKER_PATH)],
            stdin=message_file,
            stdout=result_file,
        ) as worker:
            match _wait_for_worker(worker=worker):
                case EmailParseFailure() as timeout_failure:
                    return timeout_failure
                case 0:
                    pass
                case _:
                    return EmailParseFailure(
                        reason=EmailParseFailureReason.WORKER_FAILED
                    )
        result_file.seek(0)
        result = result_file.read(max_result_bytes + 1)
    if len(result) > max_result_bytes:
        return EmailParseFailure(reason=EmailParseFailureReason.RESULT_TOO_LARGE)
    return msgspec.json.decode(result, type=EmailParseResult)
