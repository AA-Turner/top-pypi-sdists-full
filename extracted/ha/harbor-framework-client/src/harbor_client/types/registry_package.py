from __future__ import annotations
import typing
from pydantic import Field
from typing import Optional
from typing import Any
from typing import Union
from .utils.base_model import BaseModel
from .package_access_organization_summary import PackageAccessOrganizationSummary

RegistryPackageType = typing.Union[typing.Literal["task", "dataset"], typing.Any]

RegistryPackageVisibility = typing.Union[
    typing.Literal["public", "private"], typing.Any
]


class RegistryPackage(BaseModel):
    """RegistryPackage

    :param id: id
    :type id: str
    :param organization_id: organization_id
    :type organization_id: str
    :param organization_name: organization_name
    :type organization_name: str
    :param name: name
    :type name: str
    :param type: type
    :type type: RegistryPackageType
    :param visibility: visibility
    :type visibility: RegistryPackageVisibility
    :param owner_organization: owner_organization
    :type owner_organization: PackageAccessOrganizationSummary
    """

    id: str
    organization_id: str
    organization_name: str
    name: str
    type: RegistryPackageType
    visibility: RegistryPackageVisibility
    owner_organization: PackageAccessOrganizationSummary
