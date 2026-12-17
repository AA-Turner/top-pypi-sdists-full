# Copyright © 2026 Contrast Security, Inc.
# See https://www.contrastsecurity.com/enduser-terms-0317a for more details.
from __future__ import annotations

import xml.etree.ElementTree
from collections.abc import Callable, Mapping
from typing import TYPE_CHECKING, Any
from xml.etree.ElementTree import ParseError

from contrast_agent_lib import constants
from contrast_fireball import DocumentType

import contrast
from contrast.agent.agent_lib import input_tracing
from contrast_vendor import structlog as logging

if TYPE_CHECKING:
    from contrast.agent.context import WebContext
    from contrast.agent.exclusions import Exclusions
    from contrast.agent.protect.rule.base_rule import BaseRule
    from contrast_vendor.webob.multidict import MultiDict

logger = logging.getLogger("contrast")


def agentlib_rules_mask(rules: list[BaseRule]) -> int:
    """
    Converts a list of rules to an integer bitmask for agent-lib.
    """
    mask = 0
    for rule in rules:
        if not rule.enabled:
            continue
        mask |= constants.RuleType.get(rule.RULE_NAME, 0)
    return mask


def analyze_inputs(rules: list[BaseRule]) -> None:
    """
    Perform input analysis through agent-lib. Results are stored on
    context.user_input_analysis, which is reset every time this function is called.

    Some rules have a special "worth watching" analysis mode. In prefilter, we use this
    more liberal mode to ensure we don't miss attacks that should be blocked at trigger
    time. However, if we make it to the end of the request (without raising a
    SecurityException), we redo input analysis with worth watching mode disabled, which
    leads to more accurate PROBED results (fewer PROBED FPs).
    """
    web_context = contrast.WEB_CONTEXT.get()
    if web_context is None:
        return

    agentlib_rules = agentlib_rules_mask(rules)

    results: list[input_tracing.InputAnalysisResult] = []

    # Each input source is analyzed independently. A request input that we fail to
    # read or parse (e.g. an undecodable cookie or an unknown form charset) must not
    # prevent analysis of the remaining inputs.
    evaluators: list[
        tuple[str, Callable[[], list[input_tracing.InputAnalysisResult]]]
    ] = [
        ("headers", lambda: _evaluate_headers(web_context, agentlib_rules)),
        ("cookies", lambda: _evaluate_cookies(web_context, agentlib_rules)),
        ("body", lambda: _evaluate_body(web_context, agentlib_rules)),
        ("method", lambda: _call_check_method_tampering(web_context)),
        (
            "query string",
            lambda: _evaluate_query_string_params(web_context, agentlib_rules),
        ),
        (
            "uri path",
            lambda: _call_agent_lib_evaluate_input(
                constants.InputType["UriPath"],
                web_context.request.path,
                agentlib_rules,
            ),
        ),
        ("path parameters", lambda: _evaluate_path_params(web_context, agentlib_rules)),
        (
            "multipart names",
            lambda: _evaluate_multipart_request(web_context, agentlib_rules),
        ),
    ]

    try:
        for input_source, evaluator in evaluators:
            try:
                results.extend(evaluator())
            except Exception as ex:
                logger.debug(
                    "WARNING: Failed to analyze request input source; continuing with remaining inputs",
                    input_source=input_source,
                    exc_info=ex,
                )
    finally:
        web_context.user_input_analysis = results


def _evaluate_headers(
    web_context: WebContext, rules: int
) -> list[input_tracing.InputAnalysisResult]:
    results: list[input_tracing.InputAnalysisResult] = []
    for header_name, header_value in web_context.request.headers.items():
        if "cookie" in header_name.lower() or check_param_input_exclusions(
            web_context.exclusions, "HEADER", header_name
        ):
            continue

        input_analysis = input_tracing.evaluate_header_input(
            header_name,
            header_value,
            rules,
            prefer_worth_watching=True,
        )

        if input_analysis:
            results.extend(input_analysis)

    return results


def _evaluate_cookies(
    web_context: WebContext, rules: int
) -> list[input_tracing.InputAnalysisResult]:
    results: list[input_tracing.InputAnalysisResult] = []
    for cookie_name, cookie_value in web_context.request.cookies.items():
        if check_param_input_exclusions(web_context.exclusions, "COOKIE", cookie_name):
            continue

        results.extend(
            _call_agent_lib_evaluate_input(
                constants.InputType["CookieName"],
                cookie_name,
                rules,
            )
        )
        results.extend(
            _call_agent_lib_evaluate_input(
                constants.InputType["CookieValue"],
                cookie_value,
                rules,
                input_key=cookie_name,
            )
        )

    return results


def _evaluate_body(
    web_context: WebContext, rules: int
) -> list[input_tracing.InputAnalysisResult]:
    results: list[input_tracing.InputAnalysisResult] = []

    if not web_context.request.is_body_readable:
        return results
    if check_url_input_exclusion(
        web_context.exclusions, "BODY", web_context.request.url
    ):
        return results

    body_type = web_context.request._get_document_type()
    if body_type == DocumentType.JSON:
        try:
            json_body = web_context.request.json
        except Exception as e:
            logger.debug("WARNING: Failed to parse JSON in request body", exc_info=e)
            return results
        # "$" is the root identifier in JSONPath (RFC 9535)
        results.extend(
            _evaluate_body_json(web_context, rules, json_body, document_path="$")
        )
    elif body_type == DocumentType.XML:
        try:
            data = xml.etree.ElementTree.fromstring(web_context.request.body)
        except ParseError as e:
            logger.debug("WARNING: Failed to parse XML in request body", exc_info=e)
            return results

        text_list = [element.text for element in data]

        for text in text_list:
            if not str(text).startswith("\n"):
                results.extend(
                    _call_agent_lib_evaluate_input(
                        constants.InputType["XmlValue"],
                        str(text),
                        rules,
                    )
                )
    else:
        results.extend(_evaluate_key_value_parameters(web_context.request.POST, rules))

    return results


def _to_jsonpath_normalized_segment(key: int | str) -> str:
    r"""
    Converts a key to a JSONPath normalized path segment.
    See https://www.rfc-editor.org/rfc/rfc9535.html#name-normalized-paths.
    - Integers denote array index access. For example, `3` -> `[3]`
    - Strings denote key-value access. For example, `"my_key"` -> `['my_key']`
        - single-quotes in keys will be escaped with a backslash
        - backslashes will be escaped with a backslash
        - e.g. `"abc\def'ghi"` -> `['abc\\def\'ghi']`

    The JSONPath spec contains a more complete set of rules for escaping out special
    characters like whitespace and unicode. The simplified algorithm used here should be
    a good enough approximation for our purposes.
    """
    if isinstance(key, int):
        assert key >= 0
        return f"[{key}]"

    escaped = key.replace("\\", "\\\\").replace("'", "\\'")
    return f"['{escaped}']"


def _evaluate_body_json(
    web_context: WebContext, rules: int, body: Any, *, document_path: str
) -> list[input_tracing.InputAnalysisResult]:
    # Using recursion for now to get all the json values and keys and pass them
    # through agent_lib until agent_lib implements parsing of the body for python
    results: list[input_tracing.InputAnalysisResult] = []

    if isinstance(body, Mapping):
        for key, value in body.items():
            results.extend(
                _call_agent_lib_evaluate_input(
                    constants.InputType["JsonKey"],
                    key,
                    rules,
                    input_key=document_path,
                )
            )
            updated_document_path = (
                f"{document_path}{_to_jsonpath_normalized_segment(key)}"
            )
            results.extend(
                _evaluate_body_json(
                    web_context,
                    rules,
                    value,
                    document_path=updated_document_path,
                )
            )
    elif isinstance(body, list):
        for index, item in enumerate(body):
            updated_document_path = (
                f"{document_path}{_to_jsonpath_normalized_segment(index)}"
            )
            results.extend(
                _evaluate_body_json(
                    web_context,
                    rules,
                    item,
                    document_path=updated_document_path,
                )
            )
    elif isinstance(body, str):
        results.extend(
            _call_agent_lib_evaluate_input(
                constants.InputType["JsonValue"],
                body,
                rules,
                input_key=document_path,
            )
        )

    return results


def _evaluate_query_string_params(
    web_context: WebContext, rules: int
) -> list[input_tracing.InputAnalysisResult]:
    """
    Get agent-lib input analysis for all query parameters. This information is stored on
    the WebContext.
    """
    if check_url_input_exclusion(
        web_context.exclusions, "QUERYSTRING", web_context.request.url
    ):
        return []

    return _evaluate_key_value_parameters(
        web_context.request.GET,
        rules,
    )


def _evaluate_key_value_parameters(
    param_dict: MultiDict,
    rules: int,
) -> list[input_tracing.InputAnalysisResult]:
    """
    Used for both form parameters (from the request body) and query string parameters
    """
    results: list[input_tracing.InputAnalysisResult] = []

    for param_key, param_value in param_dict.items():
        if not isinstance(param_value, str):
            continue

        results.extend(
            _call_agent_lib_evaluate_input(
                constants.InputType["ParameterKey"],
                param_key,
                rules,
                input_key=param_key,
            )
        )
        results.extend(
            _call_agent_lib_evaluate_input(
                constants.InputType["ParameterValue"],
                param_value,
                rules,
                input_key=param_key,
            )
        )

    return results


def _evaluate_path_params(
    web_context: WebContext, rules: int
) -> list[input_tracing.InputAnalysisResult]:
    """
    Get agent-lib input analysis for all path parameters. This information is
    stored on the WebContext.
    """
    results: list[input_tracing.InputAnalysisResult] = []
    for param in web_context.request.get_url_parameters():
        if check_param_input_exclusions(web_context.exclusions, "PARAMETER", param):
            continue

        results.extend(
            _call_agent_lib_evaluate_input(
                constants.InputType["UrlParameter"],
                param,
                rules,
            )
        )

    return results


def _evaluate_multipart_request(
    web_context: WebContext, rules: int
) -> list[input_tracing.InputAnalysisResult]:
    """
    This is refering to Content-Type: multipart/form-data and checking the file_name for every
    multipart request if there is none it checks the name
    """
    results: list[input_tracing.InputAnalysisResult] = []
    for key, value in web_context.request.get_multipart_headers().items():
        if value is None and key is None:
            continue

        multipart_name = value if value is not None else key
        results.extend(
            _call_agent_lib_evaluate_input(
                constants.InputType["MultipartName"],
                multipart_name,
                rules,
            )
        )

    return results


def _call_check_method_tampering(
    web_context: WebContext,
) -> list[input_tracing.InputAnalysisResult]:
    input_analysis_value = input_tracing.check_method_tampering(
        web_context.request.method
    )

    if input_analysis_value:
        return list(input_analysis_value)
    return []


def _call_agent_lib_evaluate_input(
    input_type: int,
    input_value: str,
    rule_set: int,
    *,
    input_key="",
) -> list[input_tracing.InputAnalysisResult]:
    input_analysis_results = input_tracing.evaluate_input_by_type(
        input_type, input_value, input_key, rule_set, prefer_worth_watching=True
    )

    if input_analysis_results:
        return list(input_analysis_results)
    return []


def check_url_input_exclusion(
    exclusions: Exclusions | None, input_type: str, input_name: str
) -> bool:
    if not exclusions:
        return False

    return exclusions.evaluate_input_exclusions_url(
        exclusions, input_type, input_name, mode="protect"
    )


def check_param_input_exclusions(
    exclusions: Exclusions | None, input_type: str, input_name: str
) -> bool:
    if not exclusions:
        return False

    return exclusions.evaluate_input_exclusions(
        exclusions, input_type, input_name, mode="protect"
    )
