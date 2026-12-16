from typing import Any, Dict, List, Type, TypeVar, Union

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="GetGithubAppTokenJsonBody")


@_attrs_define
class GetGithubAppTokenJsonBody:
    """
    Attributes:
        job_token (str):
        repo_url (Union[Unset, str]): the repository url the job holds; the credential is issued only when the
            repository resource names this same url
    """

    job_token: str
    repo_url: Union[Unset, str] = UNSET
    additional_properties: Dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        job_token = self.job_token
        repo_url = self.repo_url

        field_dict: Dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "job_token": job_token,
            }
        )
        if repo_url is not UNSET:
            field_dict["repo_url"] = repo_url

        return field_dict

    @classmethod
    def from_dict(cls: Type[T], src_dict: Dict[str, Any]) -> T:
        d = src_dict.copy()
        job_token = d.pop("job_token")

        repo_url = d.pop("repo_url", UNSET)

        get_github_app_token_json_body = cls(
            job_token=job_token,
            repo_url=repo_url,
        )

        get_github_app_token_json_body.additional_properties = d
        return get_github_app_token_json_body

    @property
    def additional_keys(self) -> List[str]:
        return list(self.additional_properties.keys())

    def __getitem__(self, key: str) -> Any:
        return self.additional_properties[key]

    def __setitem__(self, key: str, value: Any) -> None:
        self.additional_properties[key] = value

    def __delitem__(self, key: str) -> None:
        del self.additional_properties[key]

    def __contains__(self, key: str) -> bool:
        return key in self.additional_properties
