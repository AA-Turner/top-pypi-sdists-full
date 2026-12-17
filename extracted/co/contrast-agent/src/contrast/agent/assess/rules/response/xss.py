# Copyright © 2026 Contrast Security, Inc.
# See https://www.contrastsecurity.com/enduser-terms-0317a for more details.

# it is possible other forms (capital case) variants exist
SAFE_XSS_RESPONSE_CONTENT_TYPES = (
    "/csv",
    "/javascript",
    "/json",
    "/pdf",
    "/x-javascript",
    "/x-json",
    "+json",
    "/plain",
)


def is_safe_xss_content_type(content_type: str) -> bool:
    """
    The security team considers reflected xss within these content types to be a false
    positive, so reflected xss response analysis is skipped for them.

    Reflected xss analysis itself is performed by
    contrast.agent.assess.rules.response.analyze.ResponseAnalyzer.
    """
    return any(name in content_type for name in SAFE_XSS_RESPONSE_CONTENT_TYPES)
