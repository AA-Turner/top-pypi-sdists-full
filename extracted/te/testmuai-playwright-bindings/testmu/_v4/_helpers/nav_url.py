"""``https://`` on a navigation URL that has no scheme (TE-37052).

A generated ``page.goto(var("{{environment.APP_URL}}"))`` navigates to whatever
the variable holds. A value stored as "www.site.com" is not a URL to Playwright
("Cannot navigate to invalid URL"), where a browser address bar would have
opened it.
"""

import functools
import logging
import re

_log = logging.getLogger("testmu")

# "word:" opens a scheme (https://, http:host, about:blank, myapp:open) unless what
# follows is only a port, as in "www.site.com:8080".
_SCHEME = re.compile(r"^[a-z][a-z0-9+.\-]*:(?!\d+(?:[/?#]|$))", re.I)
# Playwright already opens these over http:// by itself; https would break them.
_PLAYWRIGHT_HTTP_HOSTS = ("localhost", "127.0.0.1")


def nav_url(url):
    """Return *url* with ``https://`` in front when it is a bare host.

    Left as given: a value that already names a scheme, ``localhost`` and
    ``127.0.0.1`` (Playwright opens those over http:// by itself), a template that
    did not resolve, a path / fragment / query, and anything that is not a non-empty string.
    """
    if not isinstance(url, str):
        return url
    stripped = url.strip()
    if not stripped or "{{" in stripped or "${" in stripped:
        return url
    if stripped.startswith("//"):
        return f"https:{stripped}"
    if (stripped[0] in "/#?." or _SCHEME.match(stripped)
            or stripped.lower().startswith(_PLAYWRIGHT_HTTP_HOSTS)):
        return url
    return f"https://{stripped}"


def install_on_goto() -> None:
    """Patch ``Page.goto`` to pass its URL through :func:`nav_url`.

    Patching the class covers every goto in a generated test, including the ones
    inside binding helpers such as ``new_tab``, in one place. Idempotent.
    """
    from playwright.async_api import Page

    original = Page.goto
    if getattr(original, "_testmu_nav_url", False):
        return

    @functools.wraps(original)
    async def goto(self, url, **kwargs):
        target = nav_url(url)
        if target != url:
            _log.info("    [navigate] %s has no scheme, opening %s", url, target)
        return await original(self, target, **kwargs)

    goto._testmu_nav_url = True
    Page.goto = goto
