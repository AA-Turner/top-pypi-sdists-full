import contextlib
import time
import webbrowser

import click

from anyscale.api import ApiClientWrapperInternal
from anyscale.cli_logger import BlockLogger
from anyscale.client import openapi_client
from anyscale.commands.doc_metadata import (
    command_metadata,
    CommandExample,
    ReleaseStatus,
)
from anyscale.commands.output_format import OutputFormat
from anyscale.commands.util import AnyscaleCommand
from anyscale.controllers.auth_controller import AuthController
import anyscale.shared_anyscale_utils.conf as shared_anyscale_conf
from anyscale.utils.extra_headers_util import apply_extra_headers, get_extra_headers
from anyscale.utils.proxy_util import get_proxy_config
from anyscale.utils.rate_limit_retry_util import build_rate_limit_retry
from anyscale.utils.ssl_ca_cert_util import get_ssl_ca_cert_from_env


log = BlockLogger()


def get_unauthenticated_openapi_client():
    conf = openapi_client.Configuration(host=shared_anyscale_conf.get_host())
    conf.proxy, conf.proxy_headers = get_proxy_config(conf.host)
    conf.ssl_ca_cert = get_ssl_ca_cert_from_env()
    conf.connection_pool_maxsize = 100
    conf.retries = build_rate_limit_retry()
    api_client = ApiClientWrapperInternal(conf)
    apply_extra_headers(api_client, get_extra_headers())
    return openapi_client.DefaultApi(api_client)


@command_metadata(
    status=ReleaseStatus.GA,
    since="0.0.0",
    output_formats=[OutputFormat.TEXT],
    examples=[
        CommandExample(
            description="Log in to Anyscale.",
            command="anyscale login",
        ),
    ],
)
@click.command(
    name="login",
    short_help="Log in to Anyscale using a URL.",
    help="Log in to Anyscale using a URL.",
    cls=AnyscaleCommand,
)
@click.option(
    "--no-expire",
    is_flag=True,
    default=False,
    help="Request a key that doesn't expire. Your organization's maximum API key expiration still applies.",
)
@click.option(
    "--expire-in-days",
    type=int,
    default=7,
    help="Number of days until the key expires. Your organization's maximum API key expiration can shorten it.",
)
@click.option(
    "--no-browser",
    is_flag=True,
    default=False,
    help="Do not open the browser.",
)
def anyscale_login(no_expire: bool, expire_in_days: int, no_browser: bool) -> None:
    """Log in to Anyscale using a URL
    This is the only unauthenticated API usage in the CLI."""
    if (  # noqa: SIM108 - inline comments explain magic values
        expire_in_days < 0 or no_expire
    ):
        duration_seconds = 0  # no expiration
    else:
        duration_seconds = expire_in_days * 24 * 60 * 60  # seconds

    api_client = get_unauthenticated_openapi_client()

    r = api_client.create_one_time_password_api_v2_users_create_otp_token_get(
        duration_seconds=duration_seconds
    ).result
    token = r.otp

    log.info("Please log in to Anyscale using the following URL:")
    log.info(r.url)

    # Open the URL in the browser. This will work on most platforms.
    # OK to suppress any uncaught exceptions, because the URL will be printed out anyway.
    if not no_browser:
        with contextlib.suppress(Exception):
            try:
                # Only attempt to open browser if it's not a CLI browser (which doesn't support JavaScript)
                if webbrowser.get().basename not in [
                    "www-browser",
                    "elinks",
                    "links",
                    "lynx",
                    "w3m",
                ]:
                    webbrowser.open_new_tab(r.url)
                else:
                    log.info(
                        "Could not open a JavaScript-capable web browser. Open the above URL in your browser manually."
                    )
            except webbrowser.Error:
                log.info(
                    "Could not open a web browser. Open the above URL in your browser manually."
                )

    # give user 3 minutes to log in (3 seconds per attempt)
    for _i in range(60):
        check_result = api_client.check_one_time_password_api_v2_users_request_otp_token_otp_get(
            token
        ).result
        if check_result.valid:
            AuthController().set(check_result.server_session_id)
            log.info(
                "The authentication will expire based on your organization's API key settings. "
                "See https://docs.anyscale.com/auth/api-keys#max-expiration"
            )
            log.info("Successfully logged in to Anyscale.")
            return
        time.sleep(3)

    log.info("Failed to log in to Anyscale. Please try again.")


@command_metadata(
    status=ReleaseStatus.GA,
    since="0.0.0",
    output_formats=[OutputFormat.TEXT],
    examples=[
        CommandExample(
            description="Log out from Anyscale.",
            command="anyscale logout",
        ),
    ],
)
@click.command(
    name="logout",
    short_help="Log out from Anyscale. Your CLI token will be revoked.",
    help="Log out from Anyscale. Your CLI token will be revoked.",
    cls=AnyscaleCommand,
)
def anyscale_logout() -> None:
    AuthController().remove(ask=False)
    log.info("Successfully logged out from Anyscale.")
