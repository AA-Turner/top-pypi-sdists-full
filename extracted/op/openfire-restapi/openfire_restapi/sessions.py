from requests import get, delete
from .base import Base
from datetime import datetime


class Sessions(Base):
    """
    Handles API calls for the Sessions endpoints.
    """

    endpoint = '/plugins/restapi/v1/sessions'

    def get_sessions(self) -> list[dict]:
        """
        Retrieve sessions of all users.

        :return: List of sessions.

         Sessions are returned in the form::

            [
                {
                'sessionId': 'admin@example.com/bb9d099f-4b50-478e-a08f-6363b7926f8e',
                'username': 'admin',
                'resource': 'bb9d099f-4b50-478e-a08f-6363b7926f8e',
                'node': 'Local',
                'sessionStatus': 'Authenticated',
                'presenceStatus': 'Online',
                'priority': 1,
                'hostAddress': '127.0.0.1',
                'hostName': '127.0.0.1',
                'creationDate': datetime.datetime(),
                'lastActionDate': datetime.datetime(),
                'secure': True
                }
            ]

        """
        ss = self._submit_request(get, self.endpoint)['sessions']
        out = []
        for s in ss:
            s['creationDate'] = self._parse_timestamp(s['creationDate'])
            s['lastActionDate'] = self._parse_timestamp(s['lastActionDate'])
            out.append(s)
        return out

    def get_user_sessions(self, username: str) -> list[dict]:
        """
        Retrieve sessions of a given user.

        :param username: The username of the user to get sessions for.

        :return: List of the user's sessions.

         Sessions are returned in the form::

            [
                {
                'sessionId': 'admin@example.com/bb9d099f-4b50-478e-a08f-6363b7926f8e',
                'username': 'admin',
                'resource': 'bb9d099f-4b50-478e-a08f-6363b7926f8e',
                'node': 'Local',
                'sessionStatus': 'Authenticated',
                'presenceStatus': 'Online',
                'priority': 1,
                'hostAddress': '127.0.0.1',
                'hostName': '127.0.0.1',
                'creationDate': datetime.datetime(),
                'lastActionDate': datetime.datetime(),
                'secure': True
                }
            ]

        """
        endpoint = '/'.join([self.endpoint, '{}'])
        ss = self._submit_request(get, endpoint, args=[username])['sessions']
        out = []
        for s in ss:
            s['creationDate'] = self._parse_timestamp(s['creationDate'])
            s['lastActionDate'] = self._parse_timestamp(s['lastActionDate'])
            out.append(s)
        return out

    def close_user_sessions(self, username: str) -> bool:
        """
        Close sessions of a given user.

        :param username: The username of the user to close sessions for.

        :return: True
        """
        endpoint = '/'.join([self.endpoint, '{}'])
        return self._submit_request(delete, endpoint, args=[username])
