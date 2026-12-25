"""execute_js helper — runs JavaScript in the browser via page.evaluate().

Variable injection: reads from testmu._vars._variable_store and injects
valid JS identifiers as const declarations before the user's code runs.
Names that are JavaScript reserved words are skipped -- declaring one would
make the whole program fail to parse.

Raises RuntimeError on JS error or evaluation failure.
Returns the value directly (no wrapper dict).
"""
import asyncio
import json
import logging
import re

_log = logging.getLogger("testmu")

# Playwright's text (every browser) when a navigation destroyed the page the
# script was running in.
_NAVIGATED = "Execution context was destroyed"


class _Navigated(Exception):
    """The script's own run ended in a navigation (raised only around the run, so a
    page that navigated before the script started still fails the call)."""


async def _run_script(awaitable, page, timeout_s: float, frame=None):
    try:
        return await _run_with_timeout(awaitable, page, timeout_s, frame)
    except RuntimeError:
        raise
    except Exception as e:
        if _NAVIGATED in str(e):
            raise _Navigated() from e
        raise


_JS_IDENT = re.compile(r'^[a-zA-Z_$][a-zA-Z0-9_$]*$')

# Reserved words and literals: valid identifiers by SHAPE, illegal in declaration
# position. A variable named e.g. `try` renders as `const try = "1";`, which is a
# parse error -- and a parse error anywhere makes the WHOLE program fail to parse,
# so the user's snippet never runs and the try/catch below (runtime-only) never
# fires. Includes strict-mode / module-only reservations so the set stays correct
# if the wrapper ever becomes strict or a module.
_JS_RESERVED = frozenset({
    "arguments", "await", "break", "case", "catch", "class", "const", "continue",
    "debugger", "default", "delete", "do", "else", "enum", "eval", "export",
    "extends", "false", "finally", "for", "function", "if", "implements",
    "import", "in", "instanceof", "interface", "let", "new", "null", "package",
    "private", "protected", "public", "return", "static", "super", "switch",
    "this", "throw", "true", "try", "typeof", "var", "void", "while", "with",
    "yield",
})


# A script gets this long to run (D11). In element mode the clock starts once the
# element is found: finding it waits the page's own timeout and may heal, and
# neither counts against the script.
_DEFAULT_TIMEOUT_S = 30.0
# Longest releasing the element may take. A renderer still busy with a timed-out
# script (Firefox and WebKit have no way to stop it) may never answer.
_STOP_WAIT_S = 2.0


def _declarations(skip=()) -> str:
    """const declarations for every injectable run variable (names in skip left out)."""
    from testmu._v4._vars import _variable_store

    preamble = ""
    for name, value in _variable_store.items():
        if not _JS_IDENT.match(name) or name in skip:
            continue
        if name in _JS_RESERVED:
            _log.warning(
                "    [execute_js] skipping variable %r: JavaScript reserved word; "
                "rename it to use it in a JS snippet", name)
            continue
        preamble += f"const {name} = {json.dumps(value, default=str)};\n"
    return preamble


async def _run_with_timeout(awaitable, page, timeout_s: float, frame=None):
    """Await ``awaitable`` for at most ``timeout_s``; on timeout stop the script.

    A sync loop blocks the page, and a CDP session opened after it started
    cannot reach it. So the session is opened first (Chromium; elsewhere there
    is none and the page stays busy until the script ends), and
    ``Runtime.terminateExecution`` is sent on it when the time runs out.

    ``frame`` is the frame the script runs in. A frame in another process (a
    cross-site iframe) has its own CDP target, and a session on the page cannot
    stop a script there; so a session on the frame is used when it has one. A
    frame in the page's own process has none, and the page's session reaches it.
    """
    cdp = None
    try:
        if frame is not None and frame != page.main_frame:
            try:
                cdp = await page.context.new_cdp_session(frame)
            except Exception:  # noqa: BLE001 - same-process frame: the page's session reaches it
                cdp = None
        if cdp is None:
            cdp = await page.context.new_cdp_session(page)
    except Exception as e:  # noqa: BLE001 - not Chromium, or no CDP: run without a stopper
        _log.debug("    [execute_js] no CDP session to stop an overrunning script: %s", e)
    try:
        return await asyncio.wait_for(awaitable, timeout_s)
    except asyncio.TimeoutError:
        if cdp is not None:
            try:
                await cdp.send("Runtime.terminateExecution")
            except Exception as e:  # noqa: BLE001 - the timeout error is what matters
                _log.warning("    [execute_js] could not stop the timed-out script: %s", e)
        raise RuntimeError(f"execute_js timed out after {timeout_s:g}s") from None
    finally:
        if cdp is not None:
            try:
                await cdp.detach()
            except Exception:  # noqa: BLE001
                pass


# A script written as a function: ``function …``, ``async function …`` or an arrow
# (``el => …``, ``(a, b) => …``, ``async () => …``), optionally in parentheses.
# Only such a script is called. A script whose value merely is a function
# (``window.open = function (url) { … }``) installs it and is never called.
_FUNCTION_SCRIPT = re.compile(
    r"^\(*\s*(?:async\s+)?(?:function\b|(?:\((?:[^()]|\([^()]*\))*\)|[A-Za-z_$][\w$]*)\s*=>)"
)
# Comments and blank space ahead of the code: ``// click it\nel => el.click()``
# is still a script written as a function.
_LEADING_COMMENTS = re.compile(r"^(?:\s+|//[^\n]*(?:\n|$)|/\*.*?\*/)*", re.S)


def _is_function_script(code: str) -> bool:
    return bool(_FUNCTION_SCRIPT.match(_LEADING_COMMENTS.sub("", code, count=1)))


def _source(params: str, args: str, preamble: str, script: str, as_expression: bool) -> str:
    """Function source that runs ``script`` and returns its value or ``{error}``.

    Two forms. Expression: the script is a single JavaScript expression; its
    value is returned (a promise is awaited), and a script written as a
    function (``_FUNCTION_SCRIPT``) is called with ``args``.
    Body: the script is statements (``return`` gives the value).
    Error lines are mapped back to the user's own lines, counted from the
    wrapper text itself.
    """
    if as_expression:
        before = "const __testmu_v = (\n"
        code = script.rstrip().rstrip(";").rstrip()
        if _is_function_script(code):
            after = f"\n);\nreturn (typeof __testmu_v === 'function') ? __testmu_v({args}) : __testmu_v;"
        else:
            after = "\n);\nreturn __testmu_v;"
    else:
        before = "return (function() {\n"
        code = script
        after = "\n})();"
    prefix = f"({params}) => {{\ntry {{\n" + preamble + before
    offset = prefix.count("\n")
    return (
        prefix + code + after + "\n"
        "} catch(e) {\n"
        "const __testmu_text = String((e && e.stack) || e).replace(/<anonymous>:(\\d+):/g, function(m, n) {\n"
        f"return '<anonymous>:' + (parseInt(n) - {offset}) + ':';\n"
        "});\n"
        "return {error: __testmu_text};\n"
        "}\n"
        "}"
    )


async def _compiles_as_expression(evaluate, params: str, args: str, preamble: str, script: str) -> bool:
    """Whether ``script`` compiles as an expression, found without running it.

    The exact function that would run is placed in dead code (``if (false)``)
    and evaluated through Playwright like the real run, so the browser parses it
    and nothing executes. No ``eval`` or ``new Function`` in the page, so a page
    whose CSP blocks them is fine. Only a compile error means "not an
    expression"; any other failure is raised.
    """
    probe = "() => { if (false) { " + _source(params, args, preamble, script, True) + " } }"
    try:
        await evaluate(probe)
    except Exception as e:  # noqa: BLE001
        if "SyntaxError" in str(e):
            return False
        raise
    return True


async def _evaluate_on_element(element, script: str, timeout_s: float):
    """Run ``script`` on ``element`` (bound as ``el``).

    The element is found first: ``evaluate_handle`` waits the page's own
    timeout for it and, inside a ``testmu.step()``, is healed like a click when
    it has moved. Only then does the script's clock start, so a slow find or a
    heal's model call is never cut short by ``timeout_s``. A failure to find it
    is raised as "execute_js could not find the element", since no script ran.

    The form is chosen by a compile-only probe (``_compiles_as_expression``),
    never by running the script and looking at its error: an expression's value
    is returned (and a script written as a function is called with ``el``: ``el.click()``,
    ``el.id`` and ``el => el.click()`` all work); anything else runs once as a
    function body.
    """
    preamble = _declarations(skip=("el",))
    try:
        handle = await element.evaluate_handle("el => el")
    except Exception as e:
        raise RuntimeError(f"execute_js could not find the element: {e}") from e
    try:
        as_expression = await _compiles_as_expression(handle.evaluate, "el", "el", preamble, script)
        source = _source("el", "el", preamble, script, as_expression)
        try:
            frame = await handle.owner_frame()
        except Exception:  # noqa: BLE001 - fall back to the page's session
            frame = None
        return await _run_script(handle.evaluate(source), element.page, timeout_s, frame)
    finally:
        try:
            await asyncio.wait_for(handle.dispose(), _STOP_WAIT_S)
        except Exception:  # noqa: BLE001 - navigated away, or still busy with a timed-out script
            pass


async def _evaluate_on_page(page, script: str, timeout_s: float):
    """Run ``script`` in the page: an expression (a script written as a function is
    called with no arguments) or a function body, chosen like ``_evaluate_on_element``."""
    preamble = _declarations()
    as_expression = await _compiles_as_expression(page.evaluate, "", "", preamble, script)
    source = _source("", "", preamble, script, as_expression)
    return await _run_script(page.evaluate(source), page, timeout_s)


async def execute_js(page, script: str, element=None, timeout_s: float = _DEFAULT_TIMEOUT_S):
    """Execute JavaScript in browser context with IIFE error wrapping.

    Injects variables from testmu._vars._variable_store as JS const
    declarations (valid identifiers only). Wraps user code in a try/catch
    that captures errors with line numbers mapped to the script's own lines.

    Args:
        page: Playwright page instance.
        script: Raw JavaScript code to execute: a function body (``return``
            gives the value) or a single expression (its value is returned;
            a script written as a function is called, with ``el`` when
            ``element`` is given; ``x.onload = function () {...}`` only installs it).
            With ``element``: the element is bound as ``el``
            (``el.click()``, ``el.id``, ``el => el.click()``). ``await`` is not
            supported.
        element: Optional Playwright Locator the script runs on. Finding it
            is healed like a click's when the element has moved, and does not
            count against ``timeout_s``.
        timeout_s: Longest the script may run; it is then stopped and a
            RuntimeError raised.

    Returns:
        The JS return value directly (JSON-serializable or str-coerced). A
        script that navigates the page (``location.href = ...``, a submit
        click) has no value: it returns "null", and the call passes.

    Raises:
        RuntimeError: On JS error, timeout or evaluate() failure. A failure to
            find the element (no script ran) says "execute_js could not find
            the element: ...".
    """
    preview = script[:100] + ("..." if len(script) > 100 else "")
    _log.info("    [execute_js] %s", preview)

    try:
        if element is not None:
            result = await _evaluate_on_element(element, script, timeout_s)
        else:
            result = await _evaluate_on_page(page, script, timeout_s)
        return _finish(result)
    except _Navigated:
        # The script navigated (location.href = ..., a submit click): the page it
        # ran in is gone, so it has no value, but it did what it was for.
        _log.info("    [execute_js] the script navigated the page; it returns no value")
        return _finish(None)
    except RuntimeError:
        raise
    except Exception as e:
        raise RuntimeError(f"execute_js failed: {e}") from e


def _finish(result):
    """Raise a JS error the wrapper caught; otherwise normalise the value."""
    if isinstance(result, dict) and "error" in result:
        error_stack = result["error"]
        lines = error_stack.split("\n")
        error_message = lines[0].strip()
        error_line = None

        if len(lines) > 1:
            match = re.search(r"<anonymous>:(\d+):", lines[1])
            if match:
                error_line = int(match.group(1))

        _log.debug(f"execute_js error at line {error_line}: {error_message}")
        if error_line is None:
            # A thrown value with no stack (`throw "msg"`) names no line.
            raise RuntimeError(f"JavaScript error: {error_message}")
        raise RuntimeError(f"JavaScript error at line {error_line}: {error_message}")

    # Normalize values JSON cannot carry to text: objects it cannot encode and
    # NaN / Infinity, which Python's json writes as bare NaN and every strict
    # reader (the saved test, Go services) refuses.
    try:
        json.dumps(result, allow_nan=False)
    except (TypeError, OverflowError, ValueError):
        result = str(result)

    if result is None or result == "":
        result = "null"

    _log.info("    [execute_js] result=%s", str(result)[:100])
    return result
