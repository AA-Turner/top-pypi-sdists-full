from __future__ import annotations
import typing
from pydantic import Field
from typing import Optional
from typing import Any
from typing import Union
from .utils.base_model import BaseModel
from .package_access_grant_creator import PackageAccessGrantCreator
from .package_access_organization_summary import PackageAccessOrganizationSummary
from .package_grant_share_link import PackageGrantShareLink

ActivePackageOrganizationGrantSourcePackageType = typing.Union[
    typing.Literal["task", "dataset"], typing.Any
]


class ActivePackageOrganizationGrant(BaseModel):
    """ActivePackageOrganizationGrant

    :param source_package_id: source_package_id
    :type source_package_id: str
    :param source_package_name: source_package_name
    :type source_package_name: str
    :param source_package_type: source_package_type
    :type source_package_type: ActivePackageOrganizationGrantSourcePackageType
    :param is_direct: is_direct
    :type is_direct: bool
    :param created_by: created_by
    :type created_by: str
    :param created_by_user: created_by_user
    :type created_by_user: PackageAccessGrantCreator
    :param created_at: created_at
    :type created_at: str
    :param recipient_organization: recipient_organization
    :type recipient_organization: PackageAccessOrganizationSummary
    :param grant_id: grant_id
    :type grant_id: str
    :param expires_at: expires_at
    :type expires_at: str
    :param share_link: share_link
    :type share_link: PackageGrantShareLink
    """

    source_package_id: str
    source_package_name: str
    source_package_type: ActivePackageOrganizationGrantSourcePackageType
    is_direct: bool
    created_by: Optional[str]
    created_by_user: Optional[PackageAccessGrantCreator]
    created_at: str
    recipient_organization: PackageAccessOrganizationSummary
    grant_id: str
    expires_at: Optional[str]
    share_link: Optional[PackageGrantShareLink]
