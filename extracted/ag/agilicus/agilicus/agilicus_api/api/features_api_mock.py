from unittest.mock import MagicMock

class FeaturesApiMock:

    def __init__(self):
        self.mock_add_feature_tag = MagicMock()
        self.mock_delete_feature_tag = MagicMock()
        self.mock_get_feature_tag = MagicMock()
        self.mock_list_feature_tags = MagicMock()
        self.mock_patch_feature_tag = MagicMock()
        self.mock_patch_feature_tag_merge = MagicMock()
        self.mock_patch_feature_tag_json = MagicMock()
        self.mock_replace_feature_tag = MagicMock()

    def add_feature_tag(self, *args, **kwargs):
        """
        This method mocks the original api FeaturesApi.add_feature_tag with MagicMock.
        """
        return self.mock_add_feature_tag(self, *args, **kwargs)

    def delete_feature_tag(self, *args, **kwargs):
        """
        This method mocks the original api FeaturesApi.delete_feature_tag with MagicMock.
        """
        return self.mock_delete_feature_tag(self, *args, **kwargs)

    def get_feature_tag(self, *args, **kwargs):
        """
        This method mocks the original api FeaturesApi.get_feature_tag with MagicMock.
        """
        return self.mock_get_feature_tag(self, *args, **kwargs)

    def list_feature_tags(self, *args, **kwargs):
        """
        This method mocks the original api FeaturesApi.list_feature_tags with MagicMock.
        """
        return self.mock_list_feature_tags(self, *args, **kwargs)

    def patch_feature_tag(self, *args, **kwargs):
        """
        This method mocks the original api FeaturesApi.patch_feature_tag with MagicMock.
        """
        return self.mock_patch_feature_tag(self, *args, **kwargs)

    def patch_feature_tag_merge(self, *args, **kwargs):
        """
        This method mocks the original api FeaturesApi.patch_feature_tag_merge with MagicMock.
        """
        return self.mock_patch_feature_tag_merge(self, *args, **kwargs)

    def patch_feature_tag_json(self, *args, **kwargs):
        """
        This method mocks the original api FeaturesApi.patch_feature_tag_json with MagicMock.
        """
        return self.mock_patch_feature_tag_json(self, *args, **kwargs)

    def replace_feature_tag(self, *args, **kwargs):
        """
        This method mocks the original api FeaturesApi.replace_feature_tag with MagicMock.
        """
        return self.mock_replace_feature_tag(self, *args, **kwargs)

