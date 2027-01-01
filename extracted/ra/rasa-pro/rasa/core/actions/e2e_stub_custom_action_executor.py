import copy
import typing
from typing import (
    Any,
    Dict,
    Text,
)

import structlog

from rasa.core.actions.custom_action_executor import (
    CustomActionExecutor,
)
from rasa.shared.core.domain import Domain
from rasa.shared.core.trackers import DialogueStateTracker
from rasa.utils.endpoints import EndpointConfig

if typing.TYPE_CHECKING:
    from rasa.e2e_test.stub_custom_action import StubCustomAction

structlogger = structlog.get_logger(__name__)


class E2EStubCustomActionExecutor(CustomActionExecutor):
    def __init__(
        self,
        action_name: str,
        action_endpoint: EndpointConfig,
        stub_custom_action: "StubCustomAction",
    ):
        """Initializes the e2e stub custom action executor.

        Args:
            action_name: Name of the custom action.
            action_endpoint: The endpoint to execute custom actions.
            stub_custom_action: The stub already resolved for this action.
        """
        self.action_name = action_name
        self.action_endpoint = action_endpoint
        self.stub_custom_action = stub_custom_action

    async def run(
        self,
        tracker: "DialogueStateTracker",
        domain: "Domain",
        include_domain: bool = False,
    ) -> Dict[Text, Any]:
        from rasa.core.actions.action import RemoteActionJSONValidator

        structlogger.debug(
            "action.e2e_stub_custom_action_executor.run",
            action_name=self.action_name,
        )
        # as_dict returns the stored lists. _utter_responses pops response
        # and buttons, so a later call would utter an empty message.
        response = copy.deepcopy(self.stub_custom_action.as_dict())
        RemoteActionJSONValidator.validate(response)
        return response
