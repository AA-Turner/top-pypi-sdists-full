"""The `ovok.auth` namespace: sign-in, registration and account management."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Any, Literal

from ovok_sdk.auth.pkce import generate_pkce_pair
from ovok_sdk.auth.session import Session
from ovok_sdk.auth.user_session import UserSession
from ovok_sdk.errors import OvokConfigError, OvokErrorDetails
from ovok_sdk.http.client import HttpClient
from ovok_sdk.http.request import HttpRequest, RequestOptions
from ovok_sdk.http.url import path_segment, to_query_string
from ovok_sdk.resources.adopted_session import login_tokens_from_adopted
from ovok_sdk.resources.auth_sessions import AuthSessionsResource
from ovok_sdk.resources.registration import (
    REGISTER_PATIENT_PATH,
    REGISTER_PRACTITIONER_PATH,
    VERIFY_PRACTITIONER_PATH,
    ClinicianInvite,
    PatientRegistration,
    PractitionerRegistration,
    confirmed_password,
    is_clinician_invite,
)

ProfileType = Literal["Patient", "Practitioner", "RelatedPerson"]
SocialProvider = Literal["apple", "google", "huawei"]

LOGIN_START_PATH = "auth/tenant/{profile_type}/login/start"
LOGIN_MFA_PATH = "auth/tenant/{profile_type}/login/mfa"
LOGIN_TOKEN_PATH = "auth/tenant/{profile_type}/login/token"
SOCIAL_LOGIN_PATH = "v1/auth/external/{provider}"
SOCIAL_LOGIN_START_PATH = "v1/auth/external/{provider}/authorize"
SOCIAL_LOGIN_SESSION_PATH = "v1/auth/external/{provider}/session"
CLIENT_APPLICATION = "ClientApplication/{client_id}"
ME_PATH = "auth/me"
LOGOUT_PATH = "auth/session/current"
CHANGE_PASSWORD_PATH = "v2/auth/change-password"
RESET_PASSWORD_PATH = "v2/auth/reset-password"
COMPLETE_PASSWORD_RESET_PATH = "v2/auth/reset-password/process"
DELETE_ACCOUNT_PATH = "auth/delete"
MFA_STEP = "mfa"


@dataclass(frozen=True)
class MfaChallenge:
    """Hand it back to `verify_mfa`: it carries the PKCE verifier the token exchange needs.

    Args:
        profile_type: The profile type the login started with.
        login_id: The login the MFA code completes.
        code_verifier: The PKCE verifier for the token exchange.
    """

    profile_type: str
    login_id: str
    code_verifier: str = field(repr=False)


@dataclass(frozen=True)
class SignedIn:
    """The user is signed in.

    Args:
        session: The new session.
        status: Always "signed-in".
    """

    session: Session
    status: Literal["signed-in"] = "signed-in"


@dataclass(frozen=True)
class MfaRequired:
    """The login needs a one-time code; pass `challenge` and the code to `verify_mfa`.

    Args:
        challenge: The pending MFA challenge.
        status: Always "mfa-required".
    """

    challenge: MfaChallenge
    status: Literal["mfa-required"] = "mfa-required"


LoginResult = SignedIn | MfaRequired


@dataclass(frozen=True)
class StartedSocialLogin:
    """A started redirect sign-in: open `authorization_url`, and keep `code_verifier` for `finish_social_login`.

    Args:
        authorization_url: The provider's consent page, valid for 10 minutes and one use.
        code_verifier: Proves this app started the sign-in; keep it out of URLs.
    """

    authorization_url: str
    code_verifier: str = field(repr=False)
RegisterResult = SignedIn | ClinicianInvite


@dataclass(frozen=True)
class _CodeExchange:
    profile_type: str
    session_code: str
    code_verifier: str = field(repr=False)


class AuthResource:
    """User sign-in, registration and account management.

    Created by `Ovok`; access it as `ovok.auth`. User sign-in needs a client built without
    `client_secret`; `client_id` names the app for social sign-in and password resets.

    Examples:
        >>> result = ovok.auth.login(profile_type="Patient", email=email, password=password)
        >>> if result.status == "mfa-required":
        ...     result = ovok.auth.verify_mfa(result.challenge, code)
    """

    def __init__(
        self,
        http: HttpClient,
        tenant_code: str,
        session: UserSession | None,
        client_id: str | None = None,
    ) -> None:
        self._http = http
        self._anonymous = http.anonymous()
        self._tenant_code = tenant_code
        self._session = session
        self._client_id = client_id
        self.sessions = AuthSessionsResource(http, session)

    def login(
        self,
        *,
        profile_type: ProfileType,
        email: str,
        password: str,
        options: RequestOptions | None = None,
    ) -> LoginResult:
        """Sign a user in with email and password.

        Args:
            profile_type: The profile to sign in as: "Patient", "Practitioner" or "RelatedPerson".
            email: The account's email address.
            password: The account's password.
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            `SignedIn` with the stored session, or `MfaRequired` when a one-time code is needed.

        Raises:
            OvokConfigError: The client signs in with `client_secret`.
            OvokError: The API rejects the login, such as for wrong credentials.
        """
        session = self._user_session()
        pkce = generate_pkce_pair()
        body = {
            "email": email,
            "password": password,
            "codeChallenge": pkce.code_challenge,
            "tenantCode": self._tenant_code,
        }
        step = self._anonymous.post(LOGIN_START_PATH.format(profile_type=profile_type), body, options=options)
        if step.get("nextStep") == MFA_STEP:
            return MfaRequired(MfaChallenge(profile_type, step["loginId"], pkce.code_verifier))
        exchange = _CodeExchange(profile_type, step["sessionCode"], pkce.code_verifier)
        return self._exchange(session, exchange, options=options)

    def verify_mfa(self, challenge: MfaChallenge, code: str, *, options: RequestOptions | None = None) -> SignedIn:
        """Finish a login with the one-time code.

        Args:
            challenge: The challenge from `MfaRequired`.
            code: The one-time code the user entered.
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            `SignedIn` with the stored session.

        Raises:
            OvokConfigError: The client signs in with `client_secret`.
        """
        session = self._user_session()
        path = LOGIN_MFA_PATH.format(profile_type=challenge.profile_type)
        body = {"loginId": challenge.login_id, "mfaToken": code, "tenantCode": self._tenant_code}
        step = self._anonymous.post(path, body, options=options)
        exchange = _CodeExchange(challenge.profile_type, step["sessionCode"], challenge.code_verifier)
        return self._exchange(session, exchange, options=options)

    def register(self, registration: PatientRegistration, *, options: RequestOptions | None = None) -> RegisterResult:
        """Register a patient and sign them in.

        Args:
            registration: The patient's sign-up details.
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            `SignedIn` with the stored session, or `ClinicianInvite` when the project routes the
            email to a clinician invitation and no one is signed in.

        Raises:
            OvokConfigError: The client signs in with `client_secret`.
            OvokValidationError: The password and its confirmation differ.
        """
        session = self._user_session()
        body = registration.body_for(self._tenant_code)
        response = self._anonymous.post(REGISTER_PATIENT_PATH, body, options=options)
        if is_clinician_invite(response):
            return ClinicianInvite()
        return SignedIn(session.begin(response))

    def register_practitioner(
        self, registration: PractitionerRegistration, *, options: RequestOptions | None = None
    ) -> None:
        """Start a practitioner's registration: Ovok mails a verification link and creates nothing yet.

        Finish it with `verify_practitioner_registration`. Calls `POST auth/tenant/Practitioner/register`.

        Args:
            registration: The practitioner's sign-up details; there is no password yet.
            options: Per-request options; `timeout` overrides the client's.

        Raises:
            OvokPermissionError: Registration is off for the tenant (403).
            OvokConflictError: The project cannot mail the link (409).
        """
        body = registration.body_for(self._tenant_code)
        self._anonymous.post(REGISTER_PRACTITIONER_PATH, body, options=options)

    def verify_practitioner_registration(
        self,
        token: str,
        password: str,
        password_confirm: str,
        *,
        options: RequestOptions | None = None,
    ) -> Session:
        """Finish a practitioner's registration with the mailed link's token: create the account and sign it in.

        Calls `POST auth/tenant/Practitioner/register/verify`.

        Args:
            token: The `token` in the fragment (`#token=...`) of the mailed link.
            password: The password chosen.
            password_confirm: The password again; checked locally and never sent.
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            The stored session.

        Raises:
            OvokConfigError: The client signs in with `client_secret`.
            OvokValidationError: The passwords differ, or the link is invalid or used (400 `invalid_link`).
        """
        session = self._user_session()
        body = {"token": token, "password": confirmed_password(password, password_confirm)}
        return session.begin(self._anonymous.post(VERIFY_PRACTITIONER_PATH, body, options=options))

    def social_login(
        self,
        provider: SocialProvider,
        *,
        internal_id: str,
        credential: Mapping[str, Any],
        options: RequestOptions | None = None,
    ) -> Session:
        """Sign in with an Apple, Google or HUAWEI ID credential.

        Args:
            provider: "apple", "google" or "huawei".
            internal_id: The app's internal ID for the user.
            credential: The provider's sign-in result as the API takes it, such as `{"idToken": ...}`.
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            The stored session.

        Raises:
            OvokConfigError: The client has no `client_id`, or signs in with `client_secret`.
        """
        session = self._user_session()
        path = f"{SOCIAL_LOGIN_PATH.format(provider=path_segment(provider))}{self._sign_in_query(internal_id)}"
        return session.begin(self._anonymous.post(path, dict(credential), options=options))

    def start_social_login(
        self,
        provider: SocialProvider,
        *,
        internal_id: str,
        return_url: str,
        options: RequestOptions | None = None,
    ) -> StartedSocialLogin:
        """Start a sign-in through Ovok's own redirect, where the app never holds the provider's tokens.

        Open `authorization_url`, then pass the `code` Ovok adds to `return_url` to `finish_social_login`.

        Args:
            provider: "apple", "google" or "huawei".
            internal_id: Names the sign-in on the client application, as for `social_login`.
            return_url: Where Ovok sends the browser back with `code` or `error`: on the project's patient
                app URL, exactly a redirect URI the client application registers (a native app's own
                scheme), or http on localhost.
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            The consent page to open and the PKCE verifier to finish with.

        Raises:
            OvokConfigError: The client has no `client_id`.
        """
        pkce = generate_pkce_pair()
        path = f"{SOCIAL_LOGIN_START_PATH.format(provider=path_segment(provider))}{self._sign_in_query(internal_id)}"
        body = {"returnUrl": return_url, "codeChallenge": pkce.code_challenge}
        started = self._anonymous.post(path, body, options=options)
        return StartedSocialLogin(started["authorizationUrl"], pkce.code_verifier)

    def finish_social_login(
        self,
        provider: SocialProvider,
        *,
        code: str,
        code_verifier: str,
        options: RequestOptions | None = None,
    ) -> Session:
        """Finish a sign-in begun with `start_social_login`.

        Args:
            provider: The provider the sign-in started with.
            code: The one-time code Ovok added to `return_url`, valid for 2 minutes.
            code_verifier: The `code_verifier` from `start_social_login`.
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            The stored session.

        Raises:
            OvokConfigError: The client signs in with `client_secret`.
        """
        session = self._user_session()
        path = SOCIAL_LOGIN_SESSION_PATH.format(provider=path_segment(provider))
        body = {"code": code, "codeVerifier": code_verifier}
        return session.begin(self._anonymous.post(path, body, options=options))

    def adopt_session(self, adopted: Mapping[str, Any]) -> Session:
        """Start a session from tokens another client signed in with, such as a native app's.

        Args:
            adopted: `accessToken`, `profile` (`{reference, display}`) and optional `refreshToken`,
                `expiresIn` (seconds; 0 refreshes before the first call) and `project`.

        Returns:
            The new session.

        Raises:
            OvokValidationError: A field is missing or malformed.
            OvokConfigError: The client signs in with `client_secret`.
        """
        return self._user_session().begin(login_tokens_from_adopted(adopted))

    def current(self) -> Session | None:
        """Return the stored session.

        Returns:
            The session, or None when no user is signed in or the client is a machine client.
        """
        return None if self._session is None else self._session.current()

    def me(self, *, options: RequestOptions | None = None) -> dict[str, Any]:
        """Read the signed-in user's profile and project.

        Args:
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            The `auth/me` response.
        """
        return self._http.get(ME_PATH, options=options)

    def change_password(
        self,
        *,
        old_password: str,
        new_password: str,
        options: RequestOptions | None = None,
    ) -> dict[str, Any]:
        """Change the signed-in user's password.

        The confirmation is the app's to check; Ovok Core never receives it.

        Args:
            old_password: The current password.
            new_password: The new password.
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            The API's response.
        """
        body = {"oldPassword": old_password, "newPassword": new_password}
        return self._http.patch(CHANGE_PASSWORD_PATH, body, options=options)

    def reset_password(
        self,
        *,
        email: str,
        profile_type: ProfileType,
        client_id: str | None = None,
        tenant_code: str | None = None,
        options: RequestOptions | None = None,
    ) -> dict[str, Any]:
        """Send a password reset email.

        Args:
            email: The account's email address.
            profile_type: The account's profile type.
            client_id: The app the email links to; defaults to the configured `client_id`
                unless `tenant_code` is given.
            tenant_code: The tenant to reset in when no client ID is sent; defaults to the configured one.
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            The API's response.
        """
        reset_client = client_id or (None if tenant_code else self._client_id)
        project = {"clientId": reset_client} if reset_client else {"tenantCode": tenant_code or self._tenant_code}
        body = {"email": email, "type": profile_type, **project}
        return self._anonymous.post(RESET_PASSWORD_PATH, body, options=options)

    def complete_password_reset(
        self,
        *,
        reset_id: str,
        secret: str,
        password: str,
        options: RequestOptions | None = None,
    ) -> dict[str, Any]:
        """Set a new password from a reset link.

        Args:
            reset_id: The reset ID from the link.
            secret: The reset secret from the link.
            password: The new password.
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            The API's response.
        """
        body = {"id": reset_id, "secret": secret, "password": password}
        return self._anonymous.post(COMPLETE_PASSWORD_RESET_PATH, body, options=options)

    def delete_account(self, *, days: int, wipe: bool, options: RequestOptions | None = None) -> dict[str, Any]:
        """Schedule the signed-in account for deletion.

        The account stays signed in.

        Args:
            days: Days until the deletion.
            wipe: True to also delete the medical data.
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            The API's response.
        """
        request = HttpRequest("DELETE", DELETE_ACCOUNT_PATH, {"days": days, "wipe": wipe})
        return self._http.send(request, options=options)

    def logout(self, *, options: RequestOptions | None = None) -> None:
        """Sign out.

        Ends the session on the server, and always locally, even when the server cannot be reached.

        Args:
            options: Per-request options; `timeout` overrides the client's.

        Raises:
            OvokConfigError: The client signs in with `client_secret`.
        """
        session = self._user_session()
        try:
            self._http.delete(LOGOUT_PATH, options=options)
        finally:
            session.end()

    def _exchange(
        self,
        session: UserSession,
        exchange: _CodeExchange,
        *,
        options: RequestOptions | None = None,
    ) -> SignedIn:
        body = {
            "sessionCode": exchange.session_code,
            "codeVerifier": exchange.code_verifier,
            "tenantCode": self._tenant_code,
        }
        path = LOGIN_TOKEN_PATH.format(profile_type=exchange.profile_type)
        tokens = self._anonymous.post(path, body, options=options)
        return SignedIn(session.begin(tokens))

    def _user_session(self) -> UserSession:
        if self._session is None:
            raise OvokConfigError(
                OvokErrorDetails("This client signs in with client_secret; user sign-in needs a client without one.")
            )
        return self._session

    def _sign_in_query(self, internal_id: str) -> str:
        if self._client_id is None:
            raise OvokConfigError(OvokErrorDetails("Social sign-in needs client_id in the Ovok config."))
        client = CLIENT_APPLICATION.format(client_id=self._client_id)
        return to_query_string({"client": client, "internalId": internal_id})
