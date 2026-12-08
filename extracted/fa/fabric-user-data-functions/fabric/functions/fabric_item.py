import typing
from fabric.internal.custom_token_credential import CustomTokenCredential 
from azure.core.credentials import TokenCredential  # noqa: I900

# flake8: noqa: I900
class FabricItem:
    def __init__(self, alias_name: str, endpoints: typing.Dict[str, typing.Dict[str, str]]):
        """Don't worry about using the constructor to create an instance of this class. Fabric will automatically create it for you (as long as you follow the steps within `Remarks`).

        :param alias_name: The alias for the data source being connected to, configured in the portal.
        :type alias_name: str
        :param endpoints: The different endpoints for the data source.
        :type endpoints: typing.Dict[str, typing.Dict[str, str]]
        """
        self.__alias_name = alias_name
        self.__endpoints = endpoints

    @property
    def alias_name(self) -> typing.Optional[str]:
        return self.__alias_name

    @property
    def endpoints(self) -> typing.Optional[typing.Dict[str, typing.Dict[str, str]]]: # noqa TAE002
        return self.__endpoints
    
    def get_access_token(self, audience: typing.Optional[str] = None) -> TokenCredential:
        """Get the access token for the Fabric item.

        :param audience: The audienceType or custom audience whose token to return. If omitted, the connection's
            own token is returned.
        :type audience: str
        :return: The access token.
        :rtype: TokenCredential
        """
        if audience is None:
            key = next(iter(self.__endpoints))
        else:
            key = next((k for k in self.__endpoints if k.lower() == audience.lower()), None)
            if key is None:
                raise KeyError(f"No access token for audience '{audience}' on connection '{self.__alias_name}'.")

        token = self.__endpoints[key]["AccessToken"]

        return CustomTokenCredential(token)
