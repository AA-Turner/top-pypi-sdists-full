from requests import get, put, post, delete
from .base import Base


class Users(Base):
    SUBSCRIPTION_REMOVE = -1
    SUBSCRIPTION_NONE = 0
    SUBSCRIPTION_TO = 1
    SUBSCRIPTION_FROM = 2
    SUBSCRIPTION_BOTH = 3

    endpoint = '/plugins/restapi/v1/users'

    def get_user(self, username: str) -> dict[str, str|dict[str, str|None]]:
        """
        Retrieve a specific user's info.

        :param username: The exact username of the user to retrieve.

        :return: A user object.

         Returned user objects have the form::

            {
            'username': '',
            'name': '',
            'email': '',
            'properties': {'key': 'value'}
            }

         The email field may be omitted if blank.
        """
        endpoint = '/'.join([self.endpoint, '{}'])
        u = self._submit_request(get, endpoint, args=[username])
        props = {}
        if u.get('properties', None):
            for prop in u['properties']:
                props[prop['key']] = prop.get('value', None)
        u['properties'] = props
        return u

    def get_users(self, query: str = None, property_key: str = None, property_value: str = None) -> dict[str, dict[str, str|dict[str, str|None]]]:
        """
        Retrieve all users, or filter by username/property.

        :param query: (optional) Search/filter by username. This acts like the wildcard search ``%String%``.
        :param property_key: (optional) Filter by user ``propertyKey``.
        :param property_value: (optional) Filter by user ``propertyKey`` and ``propertyValue``. Can only be used wih a ``propertyKey``.

        :return: Dictionary of all users.

         Returned dictionaries have the form::

            {
            'example_username': {
                'username': 'example_username',
                'name': '',
                'email': '',
                'properties': {'key':'value'}
                }
            }

         The email field may be omitted if blank.
        """
        params = {}
        if query:
            params['search'] = query
        if property_key:
            params['propertyKey'] = property_key
            if property_value:
                params['propertyValue'] = property_value
        elif property_value:
            raise ValueError('Must specify property_key with property_value')
        users = self._submit_request(get, self.endpoint, params=params)['users']
        out = {}
        for u in users:
            props = {}
            if u.get('properties', None):
                for prop in u['properties']:
                    props[prop['key']] = prop.get('value', None)
            u['properties'] = props
            out[u['username']] = u
        return out

    def add_user(self, username: str, password: str, name: str = None, email: str = None, props: dict = None) -> bool:
        """
        Add a new user.

        :param username: The new user's username. Does not permit spaces or special characters. Case-insensitive.
        :param password: The password for the new user.
        :param name: (optional) The display name of the new user. Permits spaces and special characters.
        :param email: (optional) The email address of the new user.
        :param props: (optional) Dictionary with additional user properties.

        :return: True
        """
        payload = {
            'username': username,
            'password': password,
            'name': name,
            'email': email,
        }
        if props:
            payload['properties'] = []
            for key, value in props.items():
                payload['properties'].append({'key': key, 'value': value})
        return self._submit_request(post, self.endpoint, json=payload)

    def delete_user(self, username: str) -> bool:
        """
        Delete a user.

        :param username: The username of the user to delete.

        :return: True
        """
        endpoint = '/'.join([self.endpoint, '{}'])
        return self._submit_request(delete, endpoint, args=[username])

    def update_user(self, username: str, newusername: str = None, password: str = None, name: str = None,
                    email: str = None, props: dict = None) -> bool:
        """
        Update a user.

        :param username: The current username of the user to be updated.
        :param newusername: (optional) The new username of the user. Does not permit spaces or special characters. Case-insensitive.
        :param password: (optional) The new password of the user.
        :param name: (optional) The new display name of the user.  Permits spaces and special characters.
        :param email: (optional) The new email address of the user.
        :param props: (optional) Dictionary with additional user properties.

        :return: True
        """
        endpoint = '/'.join([self.endpoint, '{}'])
        payload = {
            'username': newusername if newusername else username,
            'password': password,
            'name': name,
            'email': email,
        }
        if props:
            payload['properties'] = []
            for key, value in props.items():
                payload['properties'].append({'key': key, 'value': value})
        return self._submit_request(put, endpoint, args=[username], json=payload)

    def get_user_groups(self, username: str) -> list[str]:
        """
        Retrieve all groups of a given user.

        :param username: The username of the user.

        :return: List of group names.
        """
        endpoint = '/'.join([self.endpoint, '{}', 'groups'])
        return self._submit_request(get, endpoint, args=[username])['groupnames']

    def add_user_groups(self, username: str, groups: list[str]) -> bool:
        """
        Add a user to one or more groups.

        :param username: The username of the user.
        :param groups: One or more groups to be added e.g. ``['Admins','Friends']``.

        :return: True
        """
        endpoint = '/'.join([self.endpoint, '{}', 'groups'])
        payload = {'groupnames': groups}
        return self._submit_request(post, endpoint, args=[username], json=payload)

    def add_user_group(self, username: str, group: str) -> bool:
        """
        Add a user to a group.

        :param username: The username of the user.
        :param group: The name of the group to be added to.

        :return: True
        """
        endpoint = '/'.join([self.endpoint, '{}', 'groups', '{}'])
        return self._submit_request(post, endpoint, args=[username, group])

    def remove_user_groups(self, username: str, groups: list[str]) -> bool:
        """
        Remove a user from one or more groups.

        :param username: The username of the user.
        :param groups: One or more groups to be removed from e.g. ``['Admins','Friends']``.

        :return: True
        """
        endpoint = '/'.join([self.endpoint, '{}', 'groups'])
        payload = {
            'groupnames': groups,
        }
        return self._submit_request(delete, endpoint, args=[username], json=payload)

    def remove_user_group(self, username: str, group: str) -> bool:
        """
        Remove a user from a group.

        :param username: The username of the user.
        :param group: The name of the group to be removed from.

        :return: True
        """
        endpoint = '/'.join([self.endpoint, '{}', 'groups', '{}'])
        return self._submit_request(delete, endpoint, args=[username, group])

    def lock_user(self, username: str) -> bool:
        """
        Lockout/ban a user. User will be kicked if online.

        :param username: The username of the user to lockout/ban.

        :return: True
        """
        endpoint = '/'.join([self.endpoint.rpartition('/')[0], 'lockouts', '{}'])
        return self._submit_request(post, endpoint, args=[username])

    def unlock_user(self, username: str) -> bool:
        """
        Unlock/unban a user.

        :param username: The username of the user to unlock/unban.

        :return: True
        """
        endpoint = '/'.join([self.endpoint.rpartition('/')[0], 'lockouts', '{}'])
        return self._submit_request(delete, endpoint, args=[username])

    def get_user_roster(self, username: str) -> list[dict]:
        """
        Retrieve a user roster (buddy list).

        :param username: The username of the user.

        :return: List of user roster items.

         Returned roster items have the form::

            [
                {
                'jid': '',
                'nickname': '',
                'subscriptionType': 0,
                'groups': ['']
                }
            ]
        """
        endpoint = '/'.join([self.endpoint, '{}', 'roster'])
        return self._submit_request(get, endpoint, args=[username])['rosterItem']

    def add_user_roster_item(self, username: str, jid: str, nickname: str = None, subscription: int = None,
                             groups: list[str] = None) -> bool:
        """
        Add a user roster entry (buddy).

        :param username: The username of the user to which a roster item is to be added.
        :param jid: The JID of the roster item (buddy) to be added. e.g. ``foo@example.org``.
        :param nickname: (optional) The nickname for the user when used in this roster.
        :param subscription: (optional) The subscription type. One of ``SUBSCRIPTION_REMOVE``, ``SUBSCRIPTION_NONE``, ``SUBSCRIPTION_TO``, ``SUBSCRIPTION_FROM``, ``SUBSCRIPTION_BOTH``.
        :param groups: (optional) A list of roster groups to organize the roster item under e.g. ``['Admins','Friends']``. These are distinct from user groups and are only used to organize this user's roster items.

        :return: True
        """
        endpoint = '/'.join([self.endpoint, '{}', 'roster'])
        payload = {
            'jid': jid,
            'nickname': nickname,
            'subscriptionType': subscription,
            'groups': groups,
        }
        return self._submit_request(post, endpoint, args=[username], json=payload)

    def delete_user_roster_item(self, username: str, jid: str) -> bool:
        """
        Delete a user roster entry.

        :param username: The username of the user the roster item is to be deleted from.
        :param jid: The JID of the roster item to be deleted e.g. ``foo@example.org``.

        :return: True
        """
        endpoint = '/'.join([self.endpoint, '{}', 'roster', '{}'])
        return self._submit_request(delete, endpoint, args=[username, jid])

    def update_user_roster_item(self, username: str, jid: str, nickname: str = None, subscription: int = None,
                                groups: list = None) -> bool:
        """
        Update a user roster entry.

        :param username: The username of the user.
        :param jid: The JID of the roster item to be updated e.g. ``foo@example.org``.
        :param nickname: (optional) The nickname for the user when used in this roster.
        :param subscription: (optional) The subscription type. One of ``SUBSCRIPTION_REMOVE``, ``SUBSCRIPTION_NONE``, ``SUBSCRIPTION_TO``, ``SUBSCRIPTION_FROM``, ``SUBSCRIPTION_BOTH``.
        :param groups: (optional) A list of roster groups to organize the roster item under e.g. ``['Admins','Friends']``. These are distinct from user groups and are only used to organize this user's roster items.

        :return: True
        """
        endpoint = '/'.join([self.endpoint, '{}', 'roster', '{}'])
        payload = {
            'jid': jid,
            'nickname': nickname,
            'subscriptionType': subscription,
            'groups': groups,
        }
        return self._submit_request(put, endpoint, args=[username, jid], json=payload)

    def get_user_vcard(self, username: str) -> str:
        """
        Get a user's vCard.

        :param username: Username of the user to retrieve the vCard for.

        :return: The user's vCard as a string of XML, or an empty string if no vCard.
        """
        endpoint = '/'.join([self.endpoint, '{}', 'vcard'])
        headers = {'accept': 'application/xml'}  # will raise HTTP406 if attempt to get JSON
        return self._submit_request(get, endpoint, args=[username], headers=headers)

    def update_user_vcard(self, username: str, vcard: str) -> bool:
        """
        Create or update a user's vCard.

        :param username: Username of the user to set the vCard for.
        :param vcard: String of the XML vCard.

        :return: True
        """
        endpoint = '/'.join([self.endpoint, '{}', 'vcard'])
        headers = {'Content-Type': 'application/xml'}
        return self._submit_request(put, endpoint, args=[username], headers=headers, data=vcard)

    def delete_user_vcard(self, username: str) -> bool:
        """
        Removes a user's vCard.

        :param username: Username of the user to remove the vCard for.

        :return: True
        """
        endpoint = '/'.join([self.endpoint, '{}', 'vcard'])
        return self._submit_request(delete, endpoint, args=[username])
