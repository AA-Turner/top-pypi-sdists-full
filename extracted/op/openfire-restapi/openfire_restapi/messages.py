from requests import get, post
from .base import Base


class Messages(Base):
    """
    Handles API calls for the Messages endpoints.
    """

    endpoint = '/plugins/restapi/v1/messages/users'

    def send_broadcast(self, message) -> bool:
        """
        Send a broadcast/server message to all online users.

        :param message: Message to be sent

        :return: True
        """
        payload = {
            'body': message,
        }
        return self._submit_request(post, self.endpoint, json=payload)

    def get_unread_messages(self, jid) -> int:
        """
        Retrieve unread messages count for a given user.

        :param jid: The JID of the user to get unread messages count for.

        :return: Unread message count.
        """
        endpoint = '/plugins/restapi/v1/archive/messages/unread/' + jid
        return self._submit_request(get, endpoint)['count']
