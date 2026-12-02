from requests import get, put, post, delete
from .base import Base


class Groups(Base):
    """
    Handles API calls for the Groups endpoints.
    """

    endpoint = '/plugins/restapi/v1/groups'

    def get_groups(self) -> dict[str, str|bool]:
        """
        Retrieve all groups.

        :return: A dictionary of all groups.

         Returned dictionaries have the form::

            {
            'example_groupname': {
                'name': 'example_groupname',
                'description': '',
                'shared': False
                }
            }
        """
        groups = self._submit_request(get, self.endpoint)['groups']
        out = {}
        for g in groups:
            out[g['name']] = g
        return out

    def get_group(self, groupname: str) -> dict[str, str|list[str]|bool]:
        """
        Retrieve a specific group's info.

        :param groupname: The exact group name of the group to retrieve.

        :return: A group object.

         Returned group objects have the form::

            {
            'name': '',
            'description': '',
            'admins': [],
            'members': [],
            'shared': False
            }
        """
        endpoint = '/'.join([self.endpoint, '{}'])
        return self._submit_request(get, endpoint, args=[groupname])

    def add_group(self, groupname: str, description: str, admins:list[str]=None, members:list[str]=None) -> bool:
        """
        Create a group.

        Needs undocumented admins and members parameters, see https://github.com/igniterealtime/openfire-restAPI-plugin/issues/176

        :param groupname: Name of the group to create. Permits special characters. Case-sensitive. Special characters may interfere with other endpoints.
        :param description: Description of the group. Permits special characters.
        :param admins: List of group admin user usernames or JIDs e.g. ``['username', 'otheruser@example.com']``.
        :param members: List of group member usernames or JIDs e.g. ``['username', 'otheruser@example.com']``.

        :return: True
        """
        payload = {
            'name': groupname,
            'description': description,
            'admins': admins or [],
            'members': members or [],
        }
        return self._submit_request(post, self.endpoint, json=payload)

    def delete_group(self, groupname: str) -> bool:
        """
        Delete a group.

        :param groupname: The exact group name of the group to delete.

        :return: True
        """
        endpoint = '/'.join([self.endpoint, '{}'])
        return self._submit_request(delete, endpoint, args=[groupname])

    def update_group(self, groupname: str, description: str, admins:list[str]=None, members:list[str]=None) -> bool:
        """
        Update a group.

        Needs undocumented admins and members parameters, see https://github.com/igniterealtime/openfire-restAPI-plugin/issues/176

        Note that providing blank admins or members will remove all existing admins or members.

        :param groupname: Name of the group to update. Group names cannot be changed.
        :param description: New description of the group.
        :param admins: New list of group admin usernames or JIDs e.g. ``['username', 'otheruser@example.com']``.
        :param members: New list of group member usernames or JIDs e.g. ``['username', 'otheruser@example.com']``.

        :return: True
        """
        endpoint = '/'.join([self.endpoint, '{}'])
        payload = {
            'name': groupname,
            'description': description,
            'admins': admins or [],
            'members': members or [],
        }
        return self._submit_request(put, endpoint, json=payload, args=[groupname])
