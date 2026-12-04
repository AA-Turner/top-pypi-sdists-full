from unittest.mock import MagicMock

class ApplicationServicesApiMock:

    def __init__(self):
        self.mock_create_application_service = MagicMock()
        self.mock_create_application_service_token = MagicMock()
        self.mock_create_client_configuration = MagicMock()
        self.mock_create_database_resource = MagicMock()
        self.mock_create_desktop_resource = MagicMock()
        self.mock_create_file_share_service = MagicMock()
        self.mock_create_printer = MagicMock()
        self.mock_create_server_configuration = MagicMock()
        self.mock_create_service_forwarder = MagicMock()
        self.mock_create_ssh_resource = MagicMock()
        self.mock_delete_application_service = MagicMock()
        self.mock_delete_database_resource = MagicMock()
        self.mock_delete_desktop_resource = MagicMock()
        self.mock_delete_file_share_service = MagicMock()
        self.mock_delete_printer = MagicMock()
        self.mock_delete_service_forwarder = MagicMock()
        self.mock_delete_ssh_resource = MagicMock()
        self.mock_get_application_service = MagicMock()
        self.mock_get_application_service_stats = MagicMock()
        self.mock_get_application_service_usage_metrics = MagicMock()
        self.mock_get_database_resource = MagicMock()
        self.mock_get_desktop_resource = MagicMock()
        self.mock_get_file_share_service = MagicMock()
        self.mock_get_file_share_usage_metrics = MagicMock()
        self.mock_get_printer = MagicMock()
        self.mock_get_service_forwarder = MagicMock()
        self.mock_get_ssh_resource = MagicMock()
        self.mock_list_application_services = MagicMock()
        self.mock_list_database_resources = MagicMock()
        self.mock_list_desktop_resources = MagicMock()
        self.mock_list_external_networks = MagicMock()
        self.mock_list_file_share_services = MagicMock()
        self.mock_list_printers = MagicMock()
        self.mock_list_service_forwarders = MagicMock()
        self.mock_list_ssh_resources = MagicMock()
        self.mock_patch_application_service = MagicMock()
        self.mock_patch_application_service_merge = MagicMock()
        self.mock_patch_application_service_json = MagicMock()
        self.mock_patch_database_resource = MagicMock()
        self.mock_patch_database_resource_merge = MagicMock()
        self.mock_patch_database_resource_json = MagicMock()
        self.mock_patch_desktop_resource = MagicMock()
        self.mock_patch_desktop_resource_merge = MagicMock()
        self.mock_patch_desktop_resource_json = MagicMock()
        self.mock_patch_file_share_service = MagicMock()
        self.mock_patch_file_share_service_merge = MagicMock()
        self.mock_patch_file_share_service_json = MagicMock()
        self.mock_patch_printer = MagicMock()
        self.mock_patch_printer_merge = MagicMock()
        self.mock_patch_printer_json = MagicMock()
        self.mock_patch_service_forwarder = MagicMock()
        self.mock_patch_service_forwarder_merge = MagicMock()
        self.mock_patch_service_forwarder_json = MagicMock()
        self.mock_patch_ssh_resource = MagicMock()
        self.mock_patch_ssh_resource_merge = MagicMock()
        self.mock_patch_ssh_resource_json = MagicMock()
        self.mock_replace_application_service = MagicMock()
        self.mock_replace_database_resource = MagicMock()
        self.mock_replace_desktop_resource = MagicMock()
        self.mock_replace_file_share_service = MagicMock()
        self.mock_replace_printer = MagicMock()
        self.mock_replace_service_forwarder = MagicMock()
        self.mock_replace_ssh_resource = MagicMock()

    def create_application_service(self, *args, **kwargs):
        """
        This method mocks the original api ApplicationServicesApi.create_application_service with MagicMock.
        """
        return self.mock_create_application_service(self, *args, **kwargs)

    def create_application_service_token(self, *args, **kwargs):
        """
        This method mocks the original api ApplicationServicesApi.create_application_service_token with MagicMock.
        """
        return self.mock_create_application_service_token(self, *args, **kwargs)

    def create_client_configuration(self, *args, **kwargs):
        """
        This method mocks the original api ApplicationServicesApi.create_client_configuration with MagicMock.
        """
        return self.mock_create_client_configuration(self, *args, **kwargs)

    def create_database_resource(self, *args, **kwargs):
        """
        This method mocks the original api ApplicationServicesApi.create_database_resource with MagicMock.
        """
        return self.mock_create_database_resource(self, *args, **kwargs)

    def create_desktop_resource(self, *args, **kwargs):
        """
        This method mocks the original api ApplicationServicesApi.create_desktop_resource with MagicMock.
        """
        return self.mock_create_desktop_resource(self, *args, **kwargs)

    def create_file_share_service(self, *args, **kwargs):
        """
        This method mocks the original api ApplicationServicesApi.create_file_share_service with MagicMock.
        """
        return self.mock_create_file_share_service(self, *args, **kwargs)

    def create_printer(self, *args, **kwargs):
        """
        This method mocks the original api ApplicationServicesApi.create_printer with MagicMock.
        """
        return self.mock_create_printer(self, *args, **kwargs)

    def create_server_configuration(self, *args, **kwargs):
        """
        This method mocks the original api ApplicationServicesApi.create_server_configuration with MagicMock.
        """
        return self.mock_create_server_configuration(self, *args, **kwargs)

    def create_service_forwarder(self, *args, **kwargs):
        """
        This method mocks the original api ApplicationServicesApi.create_service_forwarder with MagicMock.
        """
        return self.mock_create_service_forwarder(self, *args, **kwargs)

    def create_ssh_resource(self, *args, **kwargs):
        """
        This method mocks the original api ApplicationServicesApi.create_ssh_resource with MagicMock.
        """
        return self.mock_create_ssh_resource(self, *args, **kwargs)

    def delete_application_service(self, *args, **kwargs):
        """
        This method mocks the original api ApplicationServicesApi.delete_application_service with MagicMock.
        """
        return self.mock_delete_application_service(self, *args, **kwargs)

    def delete_database_resource(self, *args, **kwargs):
        """
        This method mocks the original api ApplicationServicesApi.delete_database_resource with MagicMock.
        """
        return self.mock_delete_database_resource(self, *args, **kwargs)

    def delete_desktop_resource(self, *args, **kwargs):
        """
        This method mocks the original api ApplicationServicesApi.delete_desktop_resource with MagicMock.
        """
        return self.mock_delete_desktop_resource(self, *args, **kwargs)

    def delete_file_share_service(self, *args, **kwargs):
        """
        This method mocks the original api ApplicationServicesApi.delete_file_share_service with MagicMock.
        """
        return self.mock_delete_file_share_service(self, *args, **kwargs)

    def delete_printer(self, *args, **kwargs):
        """
        This method mocks the original api ApplicationServicesApi.delete_printer with MagicMock.
        """
        return self.mock_delete_printer(self, *args, **kwargs)

    def delete_service_forwarder(self, *args, **kwargs):
        """
        This method mocks the original api ApplicationServicesApi.delete_service_forwarder with MagicMock.
        """
        return self.mock_delete_service_forwarder(self, *args, **kwargs)

    def delete_ssh_resource(self, *args, **kwargs):
        """
        This method mocks the original api ApplicationServicesApi.delete_ssh_resource with MagicMock.
        """
        return self.mock_delete_ssh_resource(self, *args, **kwargs)

    def get_application_service(self, *args, **kwargs):
        """
        This method mocks the original api ApplicationServicesApi.get_application_service with MagicMock.
        """
        return self.mock_get_application_service(self, *args, **kwargs)

    def get_application_service_stats(self, *args, **kwargs):
        """
        This method mocks the original api ApplicationServicesApi.get_application_service_stats with MagicMock.
        """
        return self.mock_get_application_service_stats(self, *args, **kwargs)

    def get_application_service_usage_metrics(self, *args, **kwargs):
        """
        This method mocks the original api ApplicationServicesApi.get_application_service_usage_metrics with MagicMock.
        """
        return self.mock_get_application_service_usage_metrics(self, *args, **kwargs)

    def get_database_resource(self, *args, **kwargs):
        """
        This method mocks the original api ApplicationServicesApi.get_database_resource with MagicMock.
        """
        return self.mock_get_database_resource(self, *args, **kwargs)

    def get_desktop_resource(self, *args, **kwargs):
        """
        This method mocks the original api ApplicationServicesApi.get_desktop_resource with MagicMock.
        """
        return self.mock_get_desktop_resource(self, *args, **kwargs)

    def get_file_share_service(self, *args, **kwargs):
        """
        This method mocks the original api ApplicationServicesApi.get_file_share_service with MagicMock.
        """
        return self.mock_get_file_share_service(self, *args, **kwargs)

    def get_file_share_usage_metrics(self, *args, **kwargs):
        """
        This method mocks the original api ApplicationServicesApi.get_file_share_usage_metrics with MagicMock.
        """
        return self.mock_get_file_share_usage_metrics(self, *args, **kwargs)

    def get_printer(self, *args, **kwargs):
        """
        This method mocks the original api ApplicationServicesApi.get_printer with MagicMock.
        """
        return self.mock_get_printer(self, *args, **kwargs)

    def get_service_forwarder(self, *args, **kwargs):
        """
        This method mocks the original api ApplicationServicesApi.get_service_forwarder with MagicMock.
        """
        return self.mock_get_service_forwarder(self, *args, **kwargs)

    def get_ssh_resource(self, *args, **kwargs):
        """
        This method mocks the original api ApplicationServicesApi.get_ssh_resource with MagicMock.
        """
        return self.mock_get_ssh_resource(self, *args, **kwargs)

    def list_application_services(self, *args, **kwargs):
        """
        This method mocks the original api ApplicationServicesApi.list_application_services with MagicMock.
        """
        return self.mock_list_application_services(self, *args, **kwargs)

    def list_database_resources(self, *args, **kwargs):
        """
        This method mocks the original api ApplicationServicesApi.list_database_resources with MagicMock.
        """
        return self.mock_list_database_resources(self, *args, **kwargs)

    def list_desktop_resources(self, *args, **kwargs):
        """
        This method mocks the original api ApplicationServicesApi.list_desktop_resources with MagicMock.
        """
        return self.mock_list_desktop_resources(self, *args, **kwargs)

    def list_external_networks(self, *args, **kwargs):
        """
        This method mocks the original api ApplicationServicesApi.list_external_networks with MagicMock.
        """
        return self.mock_list_external_networks(self, *args, **kwargs)

    def list_file_share_services(self, *args, **kwargs):
        """
        This method mocks the original api ApplicationServicesApi.list_file_share_services with MagicMock.
        """
        return self.mock_list_file_share_services(self, *args, **kwargs)

    def list_printers(self, *args, **kwargs):
        """
        This method mocks the original api ApplicationServicesApi.list_printers with MagicMock.
        """
        return self.mock_list_printers(self, *args, **kwargs)

    def list_service_forwarders(self, *args, **kwargs):
        """
        This method mocks the original api ApplicationServicesApi.list_service_forwarders with MagicMock.
        """
        return self.mock_list_service_forwarders(self, *args, **kwargs)

    def list_ssh_resources(self, *args, **kwargs):
        """
        This method mocks the original api ApplicationServicesApi.list_ssh_resources with MagicMock.
        """
        return self.mock_list_ssh_resources(self, *args, **kwargs)

    def patch_application_service(self, *args, **kwargs):
        """
        This method mocks the original api ApplicationServicesApi.patch_application_service with MagicMock.
        """
        return self.mock_patch_application_service(self, *args, **kwargs)

    def patch_application_service_merge(self, *args, **kwargs):
        """
        This method mocks the original api ApplicationServicesApi.patch_application_service_merge with MagicMock.
        """
        return self.mock_patch_application_service_merge(self, *args, **kwargs)

    def patch_application_service_json(self, *args, **kwargs):
        """
        This method mocks the original api ApplicationServicesApi.patch_application_service_json with MagicMock.
        """
        return self.mock_patch_application_service_json(self, *args, **kwargs)

    def patch_database_resource(self, *args, **kwargs):
        """
        This method mocks the original api ApplicationServicesApi.patch_database_resource with MagicMock.
        """
        return self.mock_patch_database_resource(self, *args, **kwargs)

    def patch_database_resource_merge(self, *args, **kwargs):
        """
        This method mocks the original api ApplicationServicesApi.patch_database_resource_merge with MagicMock.
        """
        return self.mock_patch_database_resource_merge(self, *args, **kwargs)

    def patch_database_resource_json(self, *args, **kwargs):
        """
        This method mocks the original api ApplicationServicesApi.patch_database_resource_json with MagicMock.
        """
        return self.mock_patch_database_resource_json(self, *args, **kwargs)

    def patch_desktop_resource(self, *args, **kwargs):
        """
        This method mocks the original api ApplicationServicesApi.patch_desktop_resource with MagicMock.
        """
        return self.mock_patch_desktop_resource(self, *args, **kwargs)

    def patch_desktop_resource_merge(self, *args, **kwargs):
        """
        This method mocks the original api ApplicationServicesApi.patch_desktop_resource_merge with MagicMock.
        """
        return self.mock_patch_desktop_resource_merge(self, *args, **kwargs)

    def patch_desktop_resource_json(self, *args, **kwargs):
        """
        This method mocks the original api ApplicationServicesApi.patch_desktop_resource_json with MagicMock.
        """
        return self.mock_patch_desktop_resource_json(self, *args, **kwargs)

    def patch_file_share_service(self, *args, **kwargs):
        """
        This method mocks the original api ApplicationServicesApi.patch_file_share_service with MagicMock.
        """
        return self.mock_patch_file_share_service(self, *args, **kwargs)

    def patch_file_share_service_merge(self, *args, **kwargs):
        """
        This method mocks the original api ApplicationServicesApi.patch_file_share_service_merge with MagicMock.
        """
        return self.mock_patch_file_share_service_merge(self, *args, **kwargs)

    def patch_file_share_service_json(self, *args, **kwargs):
        """
        This method mocks the original api ApplicationServicesApi.patch_file_share_service_json with MagicMock.
        """
        return self.mock_patch_file_share_service_json(self, *args, **kwargs)

    def patch_printer(self, *args, **kwargs):
        """
        This method mocks the original api ApplicationServicesApi.patch_printer with MagicMock.
        """
        return self.mock_patch_printer(self, *args, **kwargs)

    def patch_printer_merge(self, *args, **kwargs):
        """
        This method mocks the original api ApplicationServicesApi.patch_printer_merge with MagicMock.
        """
        return self.mock_patch_printer_merge(self, *args, **kwargs)

    def patch_printer_json(self, *args, **kwargs):
        """
        This method mocks the original api ApplicationServicesApi.patch_printer_json with MagicMock.
        """
        return self.mock_patch_printer_json(self, *args, **kwargs)

    def patch_service_forwarder(self, *args, **kwargs):
        """
        This method mocks the original api ApplicationServicesApi.patch_service_forwarder with MagicMock.
        """
        return self.mock_patch_service_forwarder(self, *args, **kwargs)

    def patch_service_forwarder_merge(self, *args, **kwargs):
        """
        This method mocks the original api ApplicationServicesApi.patch_service_forwarder_merge with MagicMock.
        """
        return self.mock_patch_service_forwarder_merge(self, *args, **kwargs)

    def patch_service_forwarder_json(self, *args, **kwargs):
        """
        This method mocks the original api ApplicationServicesApi.patch_service_forwarder_json with MagicMock.
        """
        return self.mock_patch_service_forwarder_json(self, *args, **kwargs)

    def patch_ssh_resource(self, *args, **kwargs):
        """
        This method mocks the original api ApplicationServicesApi.patch_ssh_resource with MagicMock.
        """
        return self.mock_patch_ssh_resource(self, *args, **kwargs)

    def patch_ssh_resource_merge(self, *args, **kwargs):
        """
        This method mocks the original api ApplicationServicesApi.patch_ssh_resource_merge with MagicMock.
        """
        return self.mock_patch_ssh_resource_merge(self, *args, **kwargs)

    def patch_ssh_resource_json(self, *args, **kwargs):
        """
        This method mocks the original api ApplicationServicesApi.patch_ssh_resource_json with MagicMock.
        """
        return self.mock_patch_ssh_resource_json(self, *args, **kwargs)

    def replace_application_service(self, *args, **kwargs):
        """
        This method mocks the original api ApplicationServicesApi.replace_application_service with MagicMock.
        """
        return self.mock_replace_application_service(self, *args, **kwargs)

    def replace_database_resource(self, *args, **kwargs):
        """
        This method mocks the original api ApplicationServicesApi.replace_database_resource with MagicMock.
        """
        return self.mock_replace_database_resource(self, *args, **kwargs)

    def replace_desktop_resource(self, *args, **kwargs):
        """
        This method mocks the original api ApplicationServicesApi.replace_desktop_resource with MagicMock.
        """
        return self.mock_replace_desktop_resource(self, *args, **kwargs)

    def replace_file_share_service(self, *args, **kwargs):
        """
        This method mocks the original api ApplicationServicesApi.replace_file_share_service with MagicMock.
        """
        return self.mock_replace_file_share_service(self, *args, **kwargs)

    def replace_printer(self, *args, **kwargs):
        """
        This method mocks the original api ApplicationServicesApi.replace_printer with MagicMock.
        """
        return self.mock_replace_printer(self, *args, **kwargs)

    def replace_service_forwarder(self, *args, **kwargs):
        """
        This method mocks the original api ApplicationServicesApi.replace_service_forwarder with MagicMock.
        """
        return self.mock_replace_service_forwarder(self, *args, **kwargs)

    def replace_ssh_resource(self, *args, **kwargs):
        """
        This method mocks the original api ApplicationServicesApi.replace_ssh_resource with MagicMock.
        """
        return self.mock_replace_ssh_resource(self, *args, **kwargs)

