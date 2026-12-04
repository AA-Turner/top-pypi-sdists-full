from enum import StrEnum


class PluginVersionGroupKind(StrEnum):
    GENERIC_CLIENT = "generic_client"
    HOSTBILL_MODULE = "hostbill_module"
    JOOMLA_EXTENSION = "joomla_extension"
    MOODLE_PLUGIN = "moodle_plugin"
    WHMCS_MODULE = "whmcs_module"
    WORDPRESS_PLUGIN = "wordpress_plugin"

    def __str__(self) -> str:
        return str(self.value)
