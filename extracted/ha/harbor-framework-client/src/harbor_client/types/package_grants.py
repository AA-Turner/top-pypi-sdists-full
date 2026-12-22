from __future__ import annotations
from typing import List
from pydantic import Field
from typing import Optional
from typing import Any
from typing import Union
from .utils.base_model import BaseModel
from .active_package_organization_grant import ActivePackageOrganizationGrant
from .package_public_grant import PackagePublicGrant


class PackageGrants(BaseModel):
    """PackageGrants

    :param organization_grants: organization_grants
    :type organization_grants: List[ActivePackageOrganizationGrant]
    :param direct_public: direct_public, defaults to None
    :type direct_public: bool, optional
    :param public_grants: public_grants, defaults to None
    :type public_grants: List[PackagePublicGrant], optional
    """

    organization_grants: List[ActivePackageOrganizationGrant]
    direct_public: Optional[bool] = Field(default=None)
    public_grants: Optional[List[PackagePublicGrant]] = Field(default=None)
