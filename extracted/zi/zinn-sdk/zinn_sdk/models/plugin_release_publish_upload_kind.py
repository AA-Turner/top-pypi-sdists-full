from enum import StrEnum


class PluginReleasePublishUploadKind(StrEnum):
    GENERIC_CLIENT = "generic_client"
    HOSTBILL_MODULE = "hostbill_module"
    WHMCS_MODULE = "whmcs_module"
    WORDPRESS_PLUGIN = "wordpress_plugin"

    def __str__(self) -> str:
        return str(self.value)
