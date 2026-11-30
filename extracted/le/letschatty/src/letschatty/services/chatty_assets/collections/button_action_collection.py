"""ButtonAction Collection - Pre-configured AssetCollection for button actions (`button_actions`)"""

from ....models.data_base.asset_collection import AssetCollection
from ....models.company.assets.button_action import ButtonAction, ButtonActionPreview
from ....models.data_base.mongo_connection import MongoConnection


class ButtonActionCollection(AssetCollection[ButtonAction, ButtonActionPreview]):
    """Pre-configured collection for ButtonAction assets"""

    def __init__(self, connection: MongoConnection):
        super().__init__(
            collection="button_actions",
            asset_type=ButtonAction,
            connection=connection,
            create_instance_method=ButtonAction.default_create_instance_method,
            preview_type=ButtonActionPreview,
        )
