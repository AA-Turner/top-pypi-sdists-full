import enum
import re

import msgspec

from uncountable.integration.executors.email_ingest.parsed_email import ParsedEmail

RESINFO_SEPARATOR = ";"
DMARC_PASS_RESULT = "pass"
DMARC_RESULT_PATTERN = re.compile(
    r"^\s*dmarc\s*(?:/\s*\d+\s*)?=\s*(?P<result>[\w-]+)", re.IGNORECASE
)
HEADER_FROM_PATTERN = re.compile(
    r'"(?:\\.|[^"\\])*"|(?:^|\s)header\s*\.\s*from\s*=\s*'
    r'(?:"(?P<quoted>[^"\\]*)"|(?P<unquoted>[^\s";]+))(?=\s|$)',
    re.IGNORECASE,
)


class SenderTrustFailureReason(enum.StrEnum):
    SENDER_NOT_SINGLE_ADDRESS = "sender_not_single_address"
    AUTHENTICATION_RESULTS_MALFORMED = "authentication_results_malformed"
    RECEIVER_RESULT_MISSING = "receiver_result_missing"
    DMARC_NOT_PASSED = "dmarc_not_passed"
    HEADER_FROM_MISMATCH = "header_from_mismatch"
    SENDER_DOMAIN_NOT_ALLOWED = "sender_domain_not_allowed"


class TrustedSender(msgspec.Struct, kw_only=True, frozen=True):
    sender_domain: str


class SenderTrustFailure(msgspec.Struct, kw_only=True, frozen=True):
    reason: SenderTrustFailureReason


type SenderTrustResult = TrustedSender | SenderTrustFailure


def _sender_domain(*, from_addresses: tuple[str, ...]) -> str | SenderTrustFailure:
    match from_addresses:
        case (address,) if "@" in address:
            return address.rpartition("@")[2].lower()
        case _:
            return SenderTrustFailure(
                reason=SenderTrustFailureReason.SENDER_NOT_SINGLE_ADDRESS
            )


def _split_resinfos(*, header: str) -> list[str] | SenderTrustFailure:
    malformed = SenderTrustFailure(
        reason=SenderTrustFailureReason.AUTHENTICATION_RESULTS_MALFORMED
    )
    depth = 0
    quoted = False
    escaped = False
    segment: list[str] = []
    segments: list[str] = []
    for character in header:
        if escaped:
            if depth == 0:
                segment.append(character)
            escaped = False
        elif character == "\\" and (quoted or depth > 0):
            if depth == 0:
                segment.append(character)
            escaped = True
        elif character == '"' and depth == 0:
            quoted = not quoted
            segment.append(character)
        elif character == "(" and not quoted:
            segment.append(" ")
            depth += 1
        elif character == ")" and not quoted:
            if depth == 0:
                return malformed
            depth -= 1
        elif character == RESINFO_SEPARATOR and depth == 0 and not quoted:
            segments.append("".join(segment))
            segment = []
        elif depth == 0:
            segment.append(character)
    if depth != 0 or quoted or escaped:
        return malformed
    segments.append("".join(segment))
    return segments


def _receiver_resinfos(
    *, authentication_results: tuple[str, ...], authserv_id: str
) -> list[str] | SenderTrustFailure:
    for header in authentication_results:
        segments = _split_resinfos(header=header)
        if isinstance(segments, SenderTrustFailure):
            return segments
        authserv_segment, *resinfos = segments
        authserv_tokens = authserv_segment.split()
        if (
            len(authserv_tokens) > 0
            and authserv_tokens[0].strip('"').lower() == authserv_id.lower()
        ):
            return resinfos
    return SenderTrustFailure(reason=SenderTrustFailureReason.RECEIVER_RESULT_MISSING)


def _dmarc_pass_domain(*, resinfos: list[str]) -> str | SenderTrustFailure:
    not_passed = SenderTrustFailure(reason=SenderTrustFailureReason.DMARC_NOT_PASSED)
    dmarc_results = [
        dmarc_result
        for resinfo in resinfos
        if (dmarc_result := DMARC_RESULT_PATTERN.match(resinfo)) is not None
    ]
    if len(dmarc_results) != 1:
        return not_passed
    [dmarc_result] = dmarc_results
    domains = [
        match["quoted"] if match["quoted"] is not None else match["unquoted"]
        for match in HEADER_FROM_PATTERN.finditer(dmarc_result.string)
        if match["quoted"] is not None or match["unquoted"] is not None
    ]
    if dmarc_result["result"].lower() != DMARC_PASS_RESULT or len(domains) != 1:
        return not_passed
    return domains[0].lower()


def check_sender_trust(
    *,
    parsed_email: ParsedEmail,
    authserv_id: str,
    allowed_sender_domains: frozenset[str],
) -> SenderTrustResult:
    sender_domain = _sender_domain(from_addresses=parsed_email.from_addresses)
    if isinstance(sender_domain, SenderTrustFailure):
        return sender_domain
    resinfos = _receiver_resinfos(
        authentication_results=parsed_email.authentication_results,
        authserv_id=authserv_id,
    )
    if isinstance(resinfos, SenderTrustFailure):
        return resinfos
    dmarc_domain = _dmarc_pass_domain(resinfos=resinfos)
    if isinstance(dmarc_domain, SenderTrustFailure):
        return dmarc_domain
    if dmarc_domain != sender_domain:
        return SenderTrustFailure(reason=SenderTrustFailureReason.HEADER_FROM_MISMATCH)
    if sender_domain not in {domain.lower() for domain in allowed_sender_domains}:
        return SenderTrustFailure(
            reason=SenderTrustFailureReason.SENDER_DOMAIN_NOT_ALLOWED
        )
    return TrustedSender(sender_domain=sender_domain)
