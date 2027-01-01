"""Sign-up requests for `ovok.auth.register` and `ovok.auth.register_practitioner`."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Any, Literal

from ovok_sdk.errors import OvokErrorDetails, OvokValidationError

REGISTER_PATIENT_PATH = "auth/tenant/Patient/register"
REGISTER_PRACTITIONER_PATH = "auth/tenant/Practitioner/register"
VERIFY_PRACTITIONER_PATH = "auth/tenant/Practitioner/register/verify"
CLINICIAN_INVITE_STEP = "clinician-invite"


@dataclass(frozen=True)
class PractitionerRegistration:
    """A practitioner sign-up; the tenant comes from the client's config, as it does for login.

    The password is chosen when the mailed link is used.

    Args:
        email: The address Ovok mails the verification link to.
        name: The given name.
        surname: The family name.
    """

    email: str
    name: str
    surname: str

    def body_for(self, tenant_code: str) -> dict[str, Any]:
        """Build the request body for a tenant.

        Args:
            tenant_code: The tenant the account is registered in.

        Returns:
            The JSON body the register route takes.
        """
        return {"email": self.email, "name": self.name, "surname": self.surname, "tenantCode": tenant_code}


def confirmed_password(password: str, password_confirm: str) -> str:
    """Return the password when its confirmation matches; the confirmation is never sent.

    Args:
        password: The chosen password.
        password_confirm: The password again.

    Returns:
        The password.

    Raises:
        OvokValidationError: The password and its confirmation differ.
    """
    if password == password_confirm:
        return password
    raise OvokValidationError(OvokErrorDetails("Password and password confirm do not match."))


@dataclass(frozen=True)
class PatientRegistration:
    """A patient sign-up; the tenant comes from the client's config, as it does for login.

    Args:
        email: The account's email address.
        password: The account's password.
        password_confirm: The password again; checked locally and never sent.
        name: The given name.
        surname: The family name.
        continue_as_patient_token: Optional token that turns an existing account into a patient.
    """

    email: str
    password: str = field(repr=False)
    password_confirm: str = field(repr=False)
    name: str
    surname: str
    continue_as_patient_token: str | None = field(default=None, repr=False)

    def body_for(self, tenant_code: str) -> dict[str, Any]:
        """Build the request body for a tenant, with the continuation token when set.

        Args:
            tenant_code: The tenant the account is registered in.

        Returns:
            The JSON body the register route takes.

        Raises:
            OvokValidationError: The password and its confirmation differ.
        """
        token = self.continue_as_patient_token
        continuation = {} if token is None else {"continueAsPatientToken": token}
        return {
            "email": self.email,
            "password": confirmed_password(self.password, self.password_confirm),
            "name": self.name,
            "surname": self.surname,
            "tenantCode": tenant_code,
            **continuation,
        }


@dataclass(frozen=True)
class ClinicianInvite:
    """The project routed the email to a clinician invitation, so no one is signed in."""

    status: Literal["clinician-invite"] = "clinician-invite"


def is_clinician_invite(response: Mapping[str, Any]) -> bool:
    """Tell whether a register response routed the email to a clinician invitation.

    Args:
        response: The register route's JSON response.

    Returns:
        True when the next step is a clinician invitation.
    """
    return response.get("nextStep") == CLINICIAN_INVITE_STEP
