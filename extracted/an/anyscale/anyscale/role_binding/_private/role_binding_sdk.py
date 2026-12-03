import re
from typing import Dict, Iterable, List, Optional

from anyscale._private.sdk.base_sdk import BaseSDK
from anyscale.client.openapi_client.models import (
    PolicyPrincipal as ApiPolicyPrincipal,
    PolicyRole as ApiPolicyRole,
    RoleBindingPolicy as ApiRoleBindingPolicy,
)
from anyscale.role_binding.models import (
    AppliedResultUnreadable,
    PolicyApplyResult,
    PolicyChange,
    PolicyPrincipals,
    PolicyRole,
    RoleBindingPolicy,
)
from anyscale.shared_anyscale_utils.utils.id_gen import IDTypes


_USER = "user"
_USER_GROUP = "user_group"
_MOST_IDS_PER_ROLE_READ = 50
_MOST_PRINCIPALS_LOOKED_UP = 50


def _shown(principal) -> str:
    """
    A person by email, which is unique where a full name may not be. A service
    account or a group by name.
    """
    if principal.principal_sub_type == _USER and principal.email:
        return principal.email
    return principal.name or ""


_RESOURCE_ID_PREFIX = {
    "organization": IDTypes.organizations.value,
    "cloud": IDTypes.clouds.value,
    "project": IDTypes.projects.value,
}
_RESOURCE_ID_SUFFIX = re.compile(r"[A-Za-z0-9_-]{1,64}")


class PrivateRoleBindingSDK(BaseSDK):
    """A resource's access list, read and written as one document.

    Roles and principals are identified by id, in and out. Names are only ever
    looked up to show beside the ids, and only through the resource's own
    routes, so nothing here reads an organization wide listing: a caller whose
    authority reaches one resource needs no more than that. `anyscale role
    list` and `anyscale user-group list` are how a name becomes an id.
    """

    def generate_policy(
        self,
        resource_type: str,
        resource_id: Optional[str] = None,
    ) -> RoleBindingPolicy:
        """The resource's permission state, in the shape an apply accepts."""
        resource_id = self._resource_id(resource_type, resource_id)
        api_policy = self.client.generate_role_binding_policy(
            resource_type=resource_type,
            resource_id=resource_id,
        )
        return RoleBindingPolicy(
            roles=[
                PolicyRole(
                    role_id=api_role.role_id,
                    principals=PolicyPrincipals(
                        user_id=[
                            p.principal_id
                            for p in api_role.principals
                            if p.principal_type == _USER
                        ]
                        or None,
                        group_id=[
                            p.principal_id
                            for p in api_role.principals
                            if p.principal_type == _USER_GROUP
                        ]
                        or None,
                    ),
                )
                for api_role in api_policy.roles
            ]
        )

    def apply_policy(
        self,
        resource_type: str,
        policy: RoleBindingPolicy,
        resource_id: Optional[str] = None,
        dry_run: bool = False,
    ) -> PolicyApplyResult:
        """
        Make the resource hold the role bindings the policy states, and only those.

        A revoked binding comes back with what it granted and to whom, so the
        result names every change the apply made without a second read.
        """
        resource_id = self._resource_id(resource_type, resource_id)
        api_policy = ApiRoleBindingPolicy(
            roles=[
                ApiPolicyRole(
                    role_id=role.role_id,
                    principals=[
                        ApiPolicyPrincipal(
                            principal_type=principal_type,
                            principal_id=principal_id,
                        )
                        for principal_type, principal_id in role.principals.flattened()
                    ],
                )
                for role in policy.roles
            ]
        )

        result = self.client.apply_role_binding_policy(
            resource_type=resource_type,
            resource_id=resource_id,
            policy=api_policy,
            dry_run=dry_run,
        )

        try:
            return self._result(result, dry_run)
        except (TypeError, ValueError) as e:
            if dry_run:
                raise
            raise AppliedResultUnreadable(str(e)) from None

    def names(
        self,
        resource_type: str,
        resource_id: Optional[str],
        role_ids: Iterable[str],
        principal_ids: Iterable[str],
    ) -> Dict[str, str]:
        """
        What each of these roles and principals is called, keyed by id.

        Principals are named from the resource's own listing. One the listing
        does not hold, such as one a dry run would grant or an apply revoked
        entirely, is looked up by id, for the first fifty such. An id with no
        name found is left out.
        """
        resource_id = self._resource_id(resource_type, resource_id)
        names: Dict[str, str] = {}

        wanted_roles = sorted(set(role_ids))
        for start in range(0, len(wanted_roles), _MOST_IDS_PER_ROLE_READ):
            for role in self.client.list_assignable_roles(
                resource_type,
                resource_id,
                ids=wanted_roles[start : start + _MOST_IDS_PER_ROLE_READ],
                include_archived=True,
            ):
                names[role.id] = role.name

        wanted = set(principal_ids)
        if wanted:
            for principal in self.client.list_resource_principals(resource_type, resource_id):
                if principal.principal_id in wanted:
                    names[principal.principal_id] = _shown(principal)
        for principal_id in sorted(wanted - names.keys())[:_MOST_PRINCIPALS_LOOKED_UP]:
            found = self.client.lookup_resource_principal(resource_type, resource_id, principal_id)
            if found is not None:
                names[principal_id] = _shown(found)

        return names

    @staticmethod
    def _result(result, dry_run: bool) -> PolicyApplyResult:
        """
        What the apply changed.

        Read after the write has landed, so a failure here is reported as a
        result that could not be read rather than as an apply that did not
        happen.
        """
        granted = [
            PolicyChange(
                role_id=added.role_id,
                principal_id=added.principal_id,
                principal_type=added.principal_type,
            )
            for added in result.added
        ]
        revoked = [
            PolicyChange(
                role_id=removed.role_id,
                principal_id=removed.principal_id,
                principal_type=removed.principal_type,
            )
            for removed in result.removed
        ]
        return PolicyApplyResult(granted=granted, revoked=revoked, dry_run=dry_run)

    def _resource_id(self, resource_type: str, resource_id: Optional[str]) -> str:
        """
        The resource to act on. The API requires an organization to be named
        explicitly and refuses another organization's rather than answering for
        a different one, so filling the caller's own in belongs here, where the
        caller's identity is already known. Only an absent id is filled in: a
        blank one is a value that was meant to say something and did not.

        An id that cannot name a resource of the type is refused here, with the
        rule the API applies: the type's prefix, an underscore, then letters,
        digits, underscores or dashes. One with a slash or a dot segment would
        never reach the API's route and come back as a bare 404.
        """
        if resource_id is not None:
            if not resource_id.strip():
                raise ValueError(
                    f"A resource id is required for resource type '{resource_type}', "
                    "and the one given is blank."
                )
            prefix = _RESOURCE_ID_PREFIX.get(resource_type)
            head, _, suffix = resource_id.partition("_")
            if prefix is not None and (
                head != prefix or not _RESOURCE_ID_SUFFIX.fullmatch(suffix)
            ):
                article = "an" if resource_type[0] in "aeiou" else "a"
                raise ValueError(
                    f"'{resource_id}' is not {article} {resource_type} id. "
                    f"{article.capitalize()} {resource_type} id is '{prefix}_' followed by "
                    "letters and digits."
                )
            return resource_id
        if resource_type != "organization":
            raise ValueError(f"A resource id is required for resource type '{resource_type}'.")
        organizations: List = self.client.get_user_info().organizations or []
        if not organizations:
            raise ValueError("Could not resolve your organization. Name it explicitly instead.")
        return organizations[0].id
