from dataclasses import dataclass, field


@dataclass(kw_only=True)
class AuthDetailsApiKey:
    api_id: str
    api_secret_key: str = field(repr=False)


@dataclass(kw_only=True)
class AuthDetailsOAuth:
    refresh_token: str = field(repr=False)
    scope: str = "unc.rnd"


@dataclass(kw_only=True)
class AuthDetailsBearerToken:
    token: str = field(repr=False)


AuthDetails = AuthDetailsApiKey  # Legacy Mapping
AuthDetailsAll = AuthDetailsApiKey | AuthDetailsOAuth | AuthDetailsBearerToken
