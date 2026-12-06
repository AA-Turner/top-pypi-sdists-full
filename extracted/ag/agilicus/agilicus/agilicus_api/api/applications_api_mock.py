from unittest.mock import MagicMock

class ApplicationsApiMock:

    def __init__(self):
        self.mock_add_config = MagicMock()
        self.mock_add_role = MagicMock()
        self.mock_add_role_to_rule_entry = MagicMock()
        self.mock_add_rule = MagicMock()
        self.mock_create_application = MagicMock()
        self.mock_delete_application = MagicMock()
        self.mock_delete_config = MagicMock()
        self.mock_delete_role = MagicMock()
        self.mock_delete_role_to_rule_entry = MagicMock()
        self.mock_delete_rule = MagicMock()
        self.mock_domain_change = MagicMock()
        self.mock_get_all_usage_metrics = MagicMock()
        self.mock_get_application = MagicMock()
        self.mock_get_application_usage_metrics = MagicMock()
        self.mock_get_config = MagicMock()
        self.mock_get_environment = MagicMock()
        self.mock_get_role = MagicMock()
        self.mock_get_role_to_rule_entry = MagicMock()
        self.mock_get_rule = MagicMock()
        self.mock_list_application_summaries = MagicMock()
        self.mock_list_applications = MagicMock()
        self.mock_list_combined_rules = MagicMock()
        self.mock_list_configs = MagicMock()
        self.mock_list_environment_configs_all_apps = MagicMock()
        self.mock_list_role_to_rule_entries = MagicMock()
        self.mock_list_roles = MagicMock()
        self.mock_list_rules = MagicMock()
        self.mock_list_runtime_status = MagicMock()
        self.mock_patch_config = MagicMock()
        self.mock_patch_config_merge = MagicMock()
        self.mock_patch_config_json = MagicMock()
        self.mock_patch_environment = MagicMock()
        self.mock_patch_environment_merge = MagicMock()
        self.mock_patch_environment_json = MagicMock()
        self.mock_patch_role = MagicMock()
        self.mock_patch_role_merge = MagicMock()
        self.mock_patch_role_json = MagicMock()
        self.mock_patch_role_to_rule_entry = MagicMock()
        self.mock_patch_role_to_rule_entry_merge = MagicMock()
        self.mock_patch_role_to_rule_entry_json = MagicMock()
        self.mock_patch_rule = MagicMock()
        self.mock_patch_rule_merge = MagicMock()
        self.mock_patch_rule_json = MagicMock()
        self.mock_replace_application = MagicMock()
        self.mock_replace_config = MagicMock()
        self.mock_replace_environment = MagicMock()
        self.mock_replace_role = MagicMock()
        self.mock_replace_role_to_rule_entry = MagicMock()
        self.mock_replace_rule = MagicMock()
        self.mock_replace_runtime_status = MagicMock()
        self.mock_update_patch_application = MagicMock()
        self.mock_update_patch_application_merge = MagicMock()
        self.mock_update_patch_application_json = MagicMock()

    def add_config(self, *args, **kwargs):
        """
        This method mocks the original api ApplicationsApi.add_config with MagicMock.
        """
        return self.mock_add_config(self, *args, **kwargs)

    def add_role(self, *args, **kwargs):
        """
        This method mocks the original api ApplicationsApi.add_role with MagicMock.
        """
        return self.mock_add_role(self, *args, **kwargs)

    def add_role_to_rule_entry(self, *args, **kwargs):
        """
        This method mocks the original api ApplicationsApi.add_role_to_rule_entry with MagicMock.
        """
        return self.mock_add_role_to_rule_entry(self, *args, **kwargs)

    def add_rule(self, *args, **kwargs):
        """
        This method mocks the original api ApplicationsApi.add_rule with MagicMock.
        """
        return self.mock_add_rule(self, *args, **kwargs)

    def create_application(self, *args, **kwargs):
        """
        This method mocks the original api ApplicationsApi.create_application with MagicMock.
        """
        return self.mock_create_application(self, *args, **kwargs)

    def delete_application(self, *args, **kwargs):
        """
        This method mocks the original api ApplicationsApi.delete_application with MagicMock.
        """
        return self.mock_delete_application(self, *args, **kwargs)

    def delete_config(self, *args, **kwargs):
        """
        This method mocks the original api ApplicationsApi.delete_config with MagicMock.
        """
        return self.mock_delete_config(self, *args, **kwargs)

    def delete_role(self, *args, **kwargs):
        """
        This method mocks the original api ApplicationsApi.delete_role with MagicMock.
        """
        return self.mock_delete_role(self, *args, **kwargs)

    def delete_role_to_rule_entry(self, *args, **kwargs):
        """
        This method mocks the original api ApplicationsApi.delete_role_to_rule_entry with MagicMock.
        """
        return self.mock_delete_role_to_rule_entry(self, *args, **kwargs)

    def delete_rule(self, *args, **kwargs):
        """
        This method mocks the original api ApplicationsApi.delete_rule with MagicMock.
        """
        return self.mock_delete_rule(self, *args, **kwargs)

    def domain_change(self, *args, **kwargs):
        """
        This method mocks the original api ApplicationsApi.domain_change with MagicMock.
        """
        return self.mock_domain_change(self, *args, **kwargs)

    def get_all_usage_metrics(self, *args, **kwargs):
        """
        This method mocks the original api ApplicationsApi.get_all_usage_metrics with MagicMock.
        """
        return self.mock_get_all_usage_metrics(self, *args, **kwargs)

    def get_application(self, *args, **kwargs):
        """
        This method mocks the original api ApplicationsApi.get_application with MagicMock.
        """
        return self.mock_get_application(self, *args, **kwargs)

    def get_application_usage_metrics(self, *args, **kwargs):
        """
        This method mocks the original api ApplicationsApi.get_application_usage_metrics with MagicMock.
        """
        return self.mock_get_application_usage_metrics(self, *args, **kwargs)

    def get_config(self, *args, **kwargs):
        """
        This method mocks the original api ApplicationsApi.get_config with MagicMock.
        """
        return self.mock_get_config(self, *args, **kwargs)

    def get_environment(self, *args, **kwargs):
        """
        This method mocks the original api ApplicationsApi.get_environment with MagicMock.
        """
        return self.mock_get_environment(self, *args, **kwargs)

    def get_role(self, *args, **kwargs):
        """
        This method mocks the original api ApplicationsApi.get_role with MagicMock.
        """
        return self.mock_get_role(self, *args, **kwargs)

    def get_role_to_rule_entry(self, *args, **kwargs):
        """
        This method mocks the original api ApplicationsApi.get_role_to_rule_entry with MagicMock.
        """
        return self.mock_get_role_to_rule_entry(self, *args, **kwargs)

    def get_rule(self, *args, **kwargs):
        """
        This method mocks the original api ApplicationsApi.get_rule with MagicMock.
        """
        return self.mock_get_rule(self, *args, **kwargs)

    def list_application_summaries(self, *args, **kwargs):
        """
        This method mocks the original api ApplicationsApi.list_application_summaries with MagicMock.
        """
        return self.mock_list_application_summaries(self, *args, **kwargs)

    def list_applications(self, *args, **kwargs):
        """
        This method mocks the original api ApplicationsApi.list_applications with MagicMock.
        """
        return self.mock_list_applications(self, *args, **kwargs)

    def list_combined_rules(self, *args, **kwargs):
        """
        This method mocks the original api ApplicationsApi.list_combined_rules with MagicMock.
        """
        return self.mock_list_combined_rules(self, *args, **kwargs)

    def list_configs(self, *args, **kwargs):
        """
        This method mocks the original api ApplicationsApi.list_configs with MagicMock.
        """
        return self.mock_list_configs(self, *args, **kwargs)

    def list_environment_configs_all_apps(self, *args, **kwargs):
        """
        This method mocks the original api ApplicationsApi.list_environment_configs_all_apps with MagicMock.
        """
        return self.mock_list_environment_configs_all_apps(self, *args, **kwargs)

    def list_role_to_rule_entries(self, *args, **kwargs):
        """
        This method mocks the original api ApplicationsApi.list_role_to_rule_entries with MagicMock.
        """
        return self.mock_list_role_to_rule_entries(self, *args, **kwargs)

    def list_roles(self, *args, **kwargs):
        """
        This method mocks the original api ApplicationsApi.list_roles with MagicMock.
        """
        return self.mock_list_roles(self, *args, **kwargs)

    def list_rules(self, *args, **kwargs):
        """
        This method mocks the original api ApplicationsApi.list_rules with MagicMock.
        """
        return self.mock_list_rules(self, *args, **kwargs)

    def list_runtime_status(self, *args, **kwargs):
        """
        This method mocks the original api ApplicationsApi.list_runtime_status with MagicMock.
        """
        return self.mock_list_runtime_status(self, *args, **kwargs)

    def patch_config(self, *args, **kwargs):
        """
        This method mocks the original api ApplicationsApi.patch_config with MagicMock.
        """
        return self.mock_patch_config(self, *args, **kwargs)

    def patch_config_merge(self, *args, **kwargs):
        """
        This method mocks the original api ApplicationsApi.patch_config_merge with MagicMock.
        """
        return self.mock_patch_config_merge(self, *args, **kwargs)

    def patch_config_json(self, *args, **kwargs):
        """
        This method mocks the original api ApplicationsApi.patch_config_json with MagicMock.
        """
        return self.mock_patch_config_json(self, *args, **kwargs)

    def patch_environment(self, *args, **kwargs):
        """
        This method mocks the original api ApplicationsApi.patch_environment with MagicMock.
        """
        return self.mock_patch_environment(self, *args, **kwargs)

    def patch_environment_merge(self, *args, **kwargs):
        """
        This method mocks the original api ApplicationsApi.patch_environment_merge with MagicMock.
        """
        return self.mock_patch_environment_merge(self, *args, **kwargs)

    def patch_environment_json(self, *args, **kwargs):
        """
        This method mocks the original api ApplicationsApi.patch_environment_json with MagicMock.
        """
        return self.mock_patch_environment_json(self, *args, **kwargs)

    def patch_role(self, *args, **kwargs):
        """
        This method mocks the original api ApplicationsApi.patch_role with MagicMock.
        """
        return self.mock_patch_role(self, *args, **kwargs)

    def patch_role_merge(self, *args, **kwargs):
        """
        This method mocks the original api ApplicationsApi.patch_role_merge with MagicMock.
        """
        return self.mock_patch_role_merge(self, *args, **kwargs)

    def patch_role_json(self, *args, **kwargs):
        """
        This method mocks the original api ApplicationsApi.patch_role_json with MagicMock.
        """
        return self.mock_patch_role_json(self, *args, **kwargs)

    def patch_role_to_rule_entry(self, *args, **kwargs):
        """
        This method mocks the original api ApplicationsApi.patch_role_to_rule_entry with MagicMock.
        """
        return self.mock_patch_role_to_rule_entry(self, *args, **kwargs)

    def patch_role_to_rule_entry_merge(self, *args, **kwargs):
        """
        This method mocks the original api ApplicationsApi.patch_role_to_rule_entry_merge with MagicMock.
        """
        return self.mock_patch_role_to_rule_entry_merge(self, *args, **kwargs)

    def patch_role_to_rule_entry_json(self, *args, **kwargs):
        """
        This method mocks the original api ApplicationsApi.patch_role_to_rule_entry_json with MagicMock.
        """
        return self.mock_patch_role_to_rule_entry_json(self, *args, **kwargs)

    def patch_rule(self, *args, **kwargs):
        """
        This method mocks the original api ApplicationsApi.patch_rule with MagicMock.
        """
        return self.mock_patch_rule(self, *args, **kwargs)

    def patch_rule_merge(self, *args, **kwargs):
        """
        This method mocks the original api ApplicationsApi.patch_rule_merge with MagicMock.
        """
        return self.mock_patch_rule_merge(self, *args, **kwargs)

    def patch_rule_json(self, *args, **kwargs):
        """
        This method mocks the original api ApplicationsApi.patch_rule_json with MagicMock.
        """
        return self.mock_patch_rule_json(self, *args, **kwargs)

    def replace_application(self, *args, **kwargs):
        """
        This method mocks the original api ApplicationsApi.replace_application with MagicMock.
        """
        return self.mock_replace_application(self, *args, **kwargs)

    def replace_config(self, *args, **kwargs):
        """
        This method mocks the original api ApplicationsApi.replace_config with MagicMock.
        """
        return self.mock_replace_config(self, *args, **kwargs)

    def replace_environment(self, *args, **kwargs):
        """
        This method mocks the original api ApplicationsApi.replace_environment with MagicMock.
        """
        return self.mock_replace_environment(self, *args, **kwargs)

    def replace_role(self, *args, **kwargs):
        """
        This method mocks the original api ApplicationsApi.replace_role with MagicMock.
        """
        return self.mock_replace_role(self, *args, **kwargs)

    def replace_role_to_rule_entry(self, *args, **kwargs):
        """
        This method mocks the original api ApplicationsApi.replace_role_to_rule_entry with MagicMock.
        """
        return self.mock_replace_role_to_rule_entry(self, *args, **kwargs)

    def replace_rule(self, *args, **kwargs):
        """
        This method mocks the original api ApplicationsApi.replace_rule with MagicMock.
        """
        return self.mock_replace_rule(self, *args, **kwargs)

    def replace_runtime_status(self, *args, **kwargs):
        """
        This method mocks the original api ApplicationsApi.replace_runtime_status with MagicMock.
        """
        return self.mock_replace_runtime_status(self, *args, **kwargs)

    def update_patch_application(self, *args, **kwargs):
        """
        This method mocks the original api ApplicationsApi.update_patch_application with MagicMock.
        """
        return self.mock_update_patch_application(self, *args, **kwargs)

    def update_patch_application_merge(self, *args, **kwargs):
        """
        This method mocks the original api ApplicationsApi.update_patch_application_merge with MagicMock.
        """
        return self.mock_update_patch_application_merge(self, *args, **kwargs)

    def update_patch_application_json(self, *args, **kwargs):
        """
        This method mocks the original api ApplicationsApi.update_patch_application_json with MagicMock.
        """
        return self.mock_update_patch_application_json(self, *args, **kwargs)

