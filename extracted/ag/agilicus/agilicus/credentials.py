import hashlib
import os
import pathlib
import sys
from urllib.parse import urlparse

from xdg import XDG_CACHE_HOME

from . import context
from .keyring_storage import Storage
from .oauth_flow import LoginCancelled, LoginError, discover, sign_in

CREDS_FILENAME = "{}/access"
TOKENS_FILENAME = "{}/tokens"

DEFAULT_SCOPES = [
    "openid",
    "profile",
    "email",
    "federated:id",
    "offline_access",
]


def get_store_from_ctx(ctx, token=False):
    return get_store(
        issuer=context.get_issuer(ctx),
        client_id=context.get_client_id(ctx),
        scopes=context.get_scopes(ctx),
        token=token,
        admin=ctx.obj["ADMIN_MODE"],
    )


def get_store(issuer, client_id, scopes, token=False, admin=False):
    """Return the encrypted store for this issuer, client and scope set."""
    home_dir = os.path.join(XDG_CACHE_HOME, "agilicus-cli")
    sha256 = hashlib.new("sha256")
    issuer_dir = urlparse(issuer).netloc

    sha256.update(str(scopes).encode())

    if token:
        creds_file = TOKENS_FILENAME.format(client_id)
    else:
        creds_file = CREDS_FILENAME.format(client_id)
    astr = admin and "a-" or ""
    creds_file = f"{creds_file}-{astr}{sha256.hexdigest()[0:6]}"

    store_dir = os.path.join(home_dir, issuer_dir)
    store_file = os.path.join(store_dir, creds_file)
    pathlib.Path(os.path.dirname(store_file)).mkdir(
        mode=0o0700, parents=True, exist_ok=True
    )
    pathlib.Path(store_file).touch(mode=0o0600, exist_ok=True)
    return Storage(store_file)


def delete_credentials_with_ctx(ctx):
    store = get_store_from_ctx(ctx)
    store.delete()


def get_credentials_from_ctx(ctx, refresh=None):
    return get_credentials(
        context.get_issuer(ctx),
        context.get_client_id(ctx),
        context.get_cacert(ctx),
        context.get_scopes(ctx),
        context.get_auth_local_webserver(ctx),
        refresh=refresh,
        admin=ctx.obj["ADMIN_MODE"],
    )


def _ensure_endpoints(credential, issuer, cacert):
    """Fill in the endpoints an older, oauth2client-written session lacks."""
    if credential.auth_uri and credential.token_uri:
        return
    auth_uri, token_uri = discover(issuer, cacert=cacert)
    credential.auth_uri = credential.auth_uri or auth_uri
    credential.token_uri = credential.token_uri or token_uri


def scopes_for(agilicus_scopes):
    scopes = list(DEFAULT_SCOPES)
    if agilicus_scopes:
        scopes += list(agilicus_scopes)
    seen = set()
    unique = []
    for scope in scopes:
        if scope not in seen:
            seen.add(scope)
            unique.append(scope)
    return unique


def get_credentials(
    issuer,
    client_id,
    cacert,
    agilicus_scopes,
    auth_local_webserver,
    refresh=None,
    admin=False,
):
    """Returns valid user credentials, signing in interactively if needed."""
    store = get_store(issuer, client_id, agilicus_scopes, admin=admin)
    credential = store.get()

    if credential is not None:
        if credential.access_token_expired or refresh:
            try:
                _ensure_endpoints(credential, issuer, cacert)
                credential.refresh(cacert=cacert)
                store.put(credential)
                return credential
            except Exception as exc:
                print(
                    "Stored session is no longer usable ({}); signing in again.".format(
                        exc
                    ),
                    file=sys.stderr,
                )
                credential = None
        else:
            return credential

    try:
        credential = sign_in(
            issuer=issuer,
            client_id=client_id,
            scopes=scopes_for(agilicus_scopes),
            cacert=cacert,
            local_webserver=auth_local_webserver,
        )
    except LoginCancelled:
        raise SystemExit("Sign-in cancelled.")
    except LoginError as exc:
        raise SystemExit("Sign-in failed: {}".format(exc))

    credential.set_store(store)
    store.put(credential)
    return credential
