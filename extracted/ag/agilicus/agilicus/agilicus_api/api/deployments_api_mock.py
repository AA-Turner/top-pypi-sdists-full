from unittest.mock import MagicMock

class DeploymentsApiMock:

    def __init__(self):
        self.mock_create_deployment = MagicMock()
        self.mock_create_deployment_instance = MagicMock()
        self.mock_create_deployment_template = MagicMock()
        self.mock_delete_deployment = MagicMock()
        self.mock_delete_deployment_instance = MagicMock()
        self.mock_delete_deployment_template = MagicMock()
        self.mock_get_deployment = MagicMock()
        self.mock_get_deployment_instance = MagicMock()
        self.mock_get_deployment_template = MagicMock()
        self.mock_list_deployment_instances = MagicMock()
        self.mock_list_deployment_templates = MagicMock()
        self.mock_list_deployments = MagicMock()
        self.mock_patch_deployment = MagicMock()
        self.mock_patch_deployment_merge = MagicMock()
        self.mock_patch_deployment_json = MagicMock()
        self.mock_patch_deployment_instance = MagicMock()
        self.mock_patch_deployment_instance_merge = MagicMock()
        self.mock_patch_deployment_instance_json = MagicMock()
        self.mock_patch_deployment_template = MagicMock()
        self.mock_patch_deployment_template_merge = MagicMock()
        self.mock_patch_deployment_template_json = MagicMock()
        self.mock_update_deployment = MagicMock()
        self.mock_update_deployment_instance = MagicMock()
        self.mock_update_deployment_template = MagicMock()

    def create_deployment(self, *args, **kwargs):
        """
        This method mocks the original api DeploymentsApi.create_deployment with MagicMock.
        """
        return self.mock_create_deployment(self, *args, **kwargs)

    def create_deployment_instance(self, *args, **kwargs):
        """
        This method mocks the original api DeploymentsApi.create_deployment_instance with MagicMock.
        """
        return self.mock_create_deployment_instance(self, *args, **kwargs)

    def create_deployment_template(self, *args, **kwargs):
        """
        This method mocks the original api DeploymentsApi.create_deployment_template with MagicMock.
        """
        return self.mock_create_deployment_template(self, *args, **kwargs)

    def delete_deployment(self, *args, **kwargs):
        """
        This method mocks the original api DeploymentsApi.delete_deployment with MagicMock.
        """
        return self.mock_delete_deployment(self, *args, **kwargs)

    def delete_deployment_instance(self, *args, **kwargs):
        """
        This method mocks the original api DeploymentsApi.delete_deployment_instance with MagicMock.
        """
        return self.mock_delete_deployment_instance(self, *args, **kwargs)

    def delete_deployment_template(self, *args, **kwargs):
        """
        This method mocks the original api DeploymentsApi.delete_deployment_template with MagicMock.
        """
        return self.mock_delete_deployment_template(self, *args, **kwargs)

    def get_deployment(self, *args, **kwargs):
        """
        This method mocks the original api DeploymentsApi.get_deployment with MagicMock.
        """
        return self.mock_get_deployment(self, *args, **kwargs)

    def get_deployment_instance(self, *args, **kwargs):
        """
        This method mocks the original api DeploymentsApi.get_deployment_instance with MagicMock.
        """
        return self.mock_get_deployment_instance(self, *args, **kwargs)

    def get_deployment_template(self, *args, **kwargs):
        """
        This method mocks the original api DeploymentsApi.get_deployment_template with MagicMock.
        """
        return self.mock_get_deployment_template(self, *args, **kwargs)

    def list_deployment_instances(self, *args, **kwargs):
        """
        This method mocks the original api DeploymentsApi.list_deployment_instances with MagicMock.
        """
        return self.mock_list_deployment_instances(self, *args, **kwargs)

    def list_deployment_templates(self, *args, **kwargs):
        """
        This method mocks the original api DeploymentsApi.list_deployment_templates with MagicMock.
        """
        return self.mock_list_deployment_templates(self, *args, **kwargs)

    def list_deployments(self, *args, **kwargs):
        """
        This method mocks the original api DeploymentsApi.list_deployments with MagicMock.
        """
        return self.mock_list_deployments(self, *args, **kwargs)

    def patch_deployment(self, *args, **kwargs):
        """
        This method mocks the original api DeploymentsApi.patch_deployment with MagicMock.
        """
        return self.mock_patch_deployment(self, *args, **kwargs)

    def patch_deployment_merge(self, *args, **kwargs):
        """
        This method mocks the original api DeploymentsApi.patch_deployment_merge with MagicMock.
        """
        return self.mock_patch_deployment_merge(self, *args, **kwargs)

    def patch_deployment_json(self, *args, **kwargs):
        """
        This method mocks the original api DeploymentsApi.patch_deployment_json with MagicMock.
        """
        return self.mock_patch_deployment_json(self, *args, **kwargs)

    def patch_deployment_instance(self, *args, **kwargs):
        """
        This method mocks the original api DeploymentsApi.patch_deployment_instance with MagicMock.
        """
        return self.mock_patch_deployment_instance(self, *args, **kwargs)

    def patch_deployment_instance_merge(self, *args, **kwargs):
        """
        This method mocks the original api DeploymentsApi.patch_deployment_instance_merge with MagicMock.
        """
        return self.mock_patch_deployment_instance_merge(self, *args, **kwargs)

    def patch_deployment_instance_json(self, *args, **kwargs):
        """
        This method mocks the original api DeploymentsApi.patch_deployment_instance_json with MagicMock.
        """
        return self.mock_patch_deployment_instance_json(self, *args, **kwargs)

    def patch_deployment_template(self, *args, **kwargs):
        """
        This method mocks the original api DeploymentsApi.patch_deployment_template with MagicMock.
        """
        return self.mock_patch_deployment_template(self, *args, **kwargs)

    def patch_deployment_template_merge(self, *args, **kwargs):
        """
        This method mocks the original api DeploymentsApi.patch_deployment_template_merge with MagicMock.
        """
        return self.mock_patch_deployment_template_merge(self, *args, **kwargs)

    def patch_deployment_template_json(self, *args, **kwargs):
        """
        This method mocks the original api DeploymentsApi.patch_deployment_template_json with MagicMock.
        """
        return self.mock_patch_deployment_template_json(self, *args, **kwargs)

    def update_deployment(self, *args, **kwargs):
        """
        This method mocks the original api DeploymentsApi.update_deployment with MagicMock.
        """
        return self.mock_update_deployment(self, *args, **kwargs)

    def update_deployment_instance(self, *args, **kwargs):
        """
        This method mocks the original api DeploymentsApi.update_deployment_instance with MagicMock.
        """
        return self.mock_update_deployment_instance(self, *args, **kwargs)

    def update_deployment_template(self, *args, **kwargs):
        """
        This method mocks the original api DeploymentsApi.update_deployment_template with MagicMock.
        """
        return self.mock_update_deployment_template(self, *args, **kwargs)

