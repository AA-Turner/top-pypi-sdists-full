from requests import get, put, post, delete
from .base import Base
from datetime import datetime


class Rooms(Base):
    """
    Handles API calls to the Chat Rooms endpoints.

    """

    endpoint = '/plugins/restapi/v1/chatrooms'

    def get_rooms(self, servicename: str = 'conference', typeof: str = 'public', query: str = None, expand_groups: bool=False) -> dict[str, dict]:
        """
        Retrieve all chat rooms or filter by chat room name.

        :param servicename: (optional) The name of the group chat service from which to retrieve rooms. Default: ``conference``.
        :param typeof: (optional) Search only specified type of rooms: ``public`` (``publicRoom=True``), or ``all``. Default: ``public``.
        :param query: (optional) Search/filter by room name. This acts like the wildcard search ``%String%``.
        :param expand_groups: (optional) For all groups defined in owners, admins, members and outcasts, list individual members.

        :return: A dictionary of room objects with room names as keys.

         Returned rooms have the form::

            {
            'example_roomname':
                {
                'roomName': 'example_roomname',
                'naturalName': '',
                'description': '',
                'creationDate': datetime.datetime(),
                'modificationDate': datetime.datetime(),
                'maxUsers': 0,
                'persistent': True,
                'publicRoom': True,
                'registrationEnabled': True,
                'canAnyoneDiscoverJID': True,
                'canOccupantsChangeSubject': False,
                'canOccupantsInvite': False,
                'canChangeNickname': True,
                'logEnabled': True,
                'loginRestrictedToNickname': False,
                'membersOnly': False,
                'moderated': False,
                'broadcastPresenceRoles': [],
                'owners': ['admin@example.com'],
                'admins': [],
                'members': [],
                'outcasts': [],
                'ownerGroups': [],
                'adminGroups': [],
                'memberGroups': [],
                'outcastGroups': [],
                'allowPM': 'anyone'
                }
            }
        """
        params = {
            'servicename': servicename,
            'type': typeof,
            'search': query,
            'expandGroups': expand_groups,
        }
        rooms = self._submit_request(get, self.endpoint, params=params)['chatRooms']
        out = {}
        for r in rooms:
            r['creationDate'] = self._parse_timestamp(r['creationDate'])
            r['modificationDate'] = self._parse_timestamp(r['modificationDate'])
            out[r['roomName']] = r
        return out


    def get_room(self, roomname: str, servicename: str = 'conference') -> dict[str, dict]:
        """
        Retrieve a specific chat room's info.

        :param roomname: The exact chat room to retrieve.
        :param servicename: (optional) The name of the group chat service from which to retrieve this room. Default: ``conference``.

        :return: A room object.

         Returned room objects are returned in the form::

            {
                'roomName': 'example_roomname',
                'naturalName': '',
                'description': '',
                'creationDate': datetime.datetime(),
                'modificationDate': datetime.datetime(),
                'maxUsers': 0,
                'persistent': True,
                'publicRoom': True,
                'registrationEnabled': True,
                'canAnyoneDiscoverJID': True,
                'canOccupantsChangeSubject': False,
                'canOccupantsInvite': False,
                'canChangeNickname': True,
                'logEnabled': True,
                'loginRestrictedToNickname': False,
                'membersOnly': False,
                'moderated': False,
                'broadcastPresenceRoles': [],
                'owners': ['admin@example.com'],
                'admins': [],
                'members': [],
                'outcasts': [],
                'ownerGroups': [],
                'adminGroups': [],
                'memberGroups': [],
                'outcastGroups': [],
                'allowPM': 'anyone'
            }
        """
        endpoint = '/'.join([self.endpoint, '{}'])
        params = {'servicename': servicename}
        r = self._submit_request(get, endpoint, params=params, args=[roomname])
        r['creationDate'] = self._parse_timestamp(r['creationDate'])
        r['modificationDate'] = self._parse_timestamp(r['modificationDate'])
        return r

    def get_room_participants(self, roomname: str, servicename: str = 'conference') -> list[dict]:
        """
        Retrieve participants of a chat room.

        :param roomname: The name of the chat room to retrieve participants for.
        :param servicename: (optional) The name of the group chat service from which to retrieve this chat room. Default: `conference`

        :return: List of participants.

         Participants are returned in the form::

            [
                {
                'jid': 'roomname@conference.example.com/username',
                'role': 'participant',
                'affiliation': 'none'
                }
            ]
        """
        endpoint = '/'.join([self.endpoint, '{}', 'participants'])
        params = {'servicename': servicename}
        return self._submit_request(get, endpoint, params=params, args=[roomname])['participants']

    def get_room_occupants(self, roomname: str, servicename: str = 'conference') -> list[dict]:
        """
        Retrieve chat room occupants (all roles / affiliations)

        :param roomname: The exact chat room name for request
        :param servicename: (optional) The name of the group chat service from which to retrieve this room. Default: ``conference``.

        :return: List of occupants.

         Occupants are returned in the form::

            [
                {
                'jid': 'roomname@example.com/username',
                'userAddress': 'username@example.com/2542d87c-285c-4619-a5f0-54e062ea2fa3',
                'role': 'participant',
                'affiliation': 'none'
                }
            ]
        """
        endpoint = '/'.join([self.endpoint, '{}', 'occupants'])
        params = {'servicename': servicename}
        return self._submit_request(get, endpoint, args=[roomname], params=params)['occupants']

    def get_room_message_history(self, roomname: str, servicename: str = 'conference') -> list[dict]:
        """
        Retrieve chat message history of a specified room

        :param roomname: The exact room name
        :param servicename: The name of the group chat service from which to retrieve this room. Default: `'conference``.

        :return: List of messages.

         Messages are returned in the form::

             [
                {
                'to': 'roomname@conference.example.com',
                'from': 'roomname@conference.example.com/username',
                'type': 'groupchat',
                'body': 'test message',
                'delay_stamp': datetime.datetime(),
                'delay_from': 'test@example.com/2542d87c-285c-4619-a5f0-54e062ea2fa3'
                }
            ]
        """
        endpoint = '/'.join([self.endpoint, '{}', 'chathistory'])
        params = {'servicename': servicename}
        messages = self._submit_request(get, endpoint, args=[roomname], params=params)['message']
        out = []
        for m in messages:
            m['delay_stamp'] = self._parse_timestamp(m['delay_stamp'])
            out.append(m)
        return out

    def add_room(self, roomname: str, naturalname: str, description: str, servicename: str = 'conference',
                 subject: str = None, password: str = None, maxusers: int = 0, persistent: bool = True,
                 public: bool = True, registration: bool = True, visiblejids: bool = True, changesubject: bool = False,
                 anycaninvite: bool = False, changenickname: bool = True, logenabled: bool = True,
                 registerednickname: bool = False, membersonly: bool = False, moderated: bool = False,
                 broadcastroles: list[str] = None, owners: list[str] = None, owner_groups: list[str] = None,
                 admins: list[str] = None, admin_groups: list[str] = None, members: list[str] = None,
                 member_groups: list[str] = None, outcasts: list[str] = None, outcast_groups: list[str] = None,
                 send_invitations:bool = False) -> bool:
        """
        Create a new chat room.

        :param roomname: The name/id of the room. Does not permit spaces or special characters. Case-insensitive.
        :param naturalname: Display name of the room. Permits special characters.
        :param description: Description text of the room. Permits special characters.
        :param servicename: (optional) The name of the group chat service on which this room is to be created. Default: ``conference``.
        :param subject: (optional) Subject of the room.
        :param password: (optional) The password that a user must provide to enter the room.
        :param maxusers: (optional) The maximum number of occupants that can be simultaneously in the room. Default: ``0`` (unlimited).
        :param persistent: (optional) Save this room to the database to make its configurations persistent together with the affiliation of the users. If ``False``, the room will be destroyed when the last occupant leave the room. Default: ``True``.
        :param public: (optional) Allow the room to be searchable and visible through service discovery. Default: ``True``.
        :param registration: (optional) Allow users to register with the room. Default: ``True``.
        :param visiblejids: (optional) Include JIDs of all occupants in presence packets. Default: ``True``.
        :param changesubject: (optional) Allow participants to change the room’s subject. Default: ``True``.
        :param anycaninvite: (optional) Allow occupants to invite other users to the room. Affects members-only rooms (``membersOnly=True``). Default: ``False``.
        :param changenickname: (optional) Allow occupants to change their nicknames. Default: ``True``.
        :param logenabled: (optional) Log the room’s conversation. Default: ``True``.
        :param registerednickname: (optional) Require users to join with their registered nickname. Default: ``False``.
        :param membersonly: (optional) Require an invitation to enter the room. Default: ``False``.
        :param moderated: (optional) Require “voice” to send messages to all occupants. Default: ``False``.
        :param broadcastroles: (optional) The list of roles of which presence will be broadcasted to the rest of the occupants e.g. any from ``['moderator', 'participant', 'visitor']``.
        :param owners: (optional) A list of room owner JIDs e.g. ``['owner@localhost',]``.
        :param owner_groups: (optional) A list of group names to be considered room owners.
        :param admins: (optional) A list of room admin JIDs e.g. ``['admin@localhost',]``.
        :param admin_groups: (optional) A list of group names to be considered room admins.
        :param members: (optional) A list of room member JIDs e.g. ``['member@localhost',]``. The collection contains the bare JIDs of the users with member affiliation. If the room is not members-only then the list will contain the users that registered with the room and therefore may have reserved a nickname.
        :param member_groups: (optional) A list of group names to be considered room members.
        :param outcasts: (optional) A list of room outcast user JIDs e.g. ``['outcast@localhost',]``. An outcast user is not allowed to join the room again (i.e. banned).
        :param outcast_groups: (optional) A list of group names to be considered room outcasts (i.e. banned).
        :param send_invitations: (optional) Send invitations to affiliated users. Default: ``False``.

        :return: True
        """
        payload = {
            'roomName': roomname,
            'naturalName': naturalname,
            'description': description,
            'subject': subject,
            'password': password,
            'maxUsers': maxusers,
            'persistent': persistent,
            'publicRoom': public,
            'registrationEnabled': registration,
            'canAnyoneDiscoverJID': visiblejids,
            'canOccupantsChangeSubject': changesubject,
            'canOccupantsInvite': anycaninvite,
            'canChangeNickname': changenickname,
            'logEnabled': logenabled,
            'loginRestrictedToNickname': registerednickname,
            'membersOnly': membersonly,
            'moderated': moderated,
            'broadcastPresenceRoles': broadcastroles,
            'owners': owners,
            'admins': admins,
            'adminGroups': admin_groups,
            'members': members,
            'memberGroups': member_groups,
            'outcasts': outcasts,
            'ownerGroups': owner_groups,
            'outcastGroups': outcast_groups,
        }
        params = {'servicename': servicename, 'sendInvitations': send_invitations}
        return self._submit_request(post, self.endpoint, json=payload, params=params)

    def bulk_add_rooms(self, rooms: list[dict], servicename='conference', send_invitations=False) -> dict:
        """
        Add multiple chat rooms at once.

        :param rooms: List containing room objects.

         Room objects must be in the form::

            [
                {
                'roomName': '',
                'naturalName': '',
                'description': '',
                'maxUsers': 0,
                'persistent': True,
                'publicRoom': True,
                'registrationEnabled': True,
                'canAnyoneDiscoverJID': True,
                'canOccupantsChangeSubject': False,
                'canOccupantsInvite': False,
                'canChangeNickname': True,
                'logEnabled': True,
                'loginRestrictedToNickname': False,
                'membersOnly': False,
                'moderated': False,
                'allowPM': 'anyone'
                'broadcastPresenceRoles': [],
                'owners': [],
                'ownerGroups': [],
                'admins': [],
                'adminGroups': [],
                'members': [],
                'memberGroups': [],
                'outcasts': [],
                'outcastGroups': [],
                }
            ]

        :param servicename: (optional) The name of the group chat service on which this room is to be created. Default: ``conference``.
        :param send_invitations: (optional) Send invitations to affiliated users. Default: ``False``.

        :return: Dictionary reporting successes and failures.

         Results are provided in the form::

            {
            "success": [
                {"roomName": "room1", "resultType": "Success", "message": "Room was successfully created"},
            ],
            "failure": [
                {"roomName": "room2", "resultType": "Failure", "message": "Room already existed and therefore not created again"},
            ],
            "other": []
            }
        """
        params = {'servicename': servicename, 'sendinvitations': send_invitations}
        payload = {'chatRooms': rooms}
        return self._submit_request(post, self.endpoint + '/bulk', json=payload, params=params)

    def delete_room(self, roomname: str, servicename: str = 'conference') -> bool:
        """
        Delete a chat room.

        :param roomname: Name of the room to be deleted.
        :param servicename: (optional) The name of the group chat service from which this room is to be deleted. Default: ``conference``.

        :return: True
        """
        endpoint = '/'.join([self.endpoint, '{}'])
        params = {'servicename': servicename}
        return self._submit_request(delete, endpoint,  args=[roomname], params=params)

    def update_room(self, roomname: str, naturalname: str, description: str, servicename: str = 'conference',
                 subject: str = None, password: str = None, maxusers: int = 0, persistent: bool = True,
                 public: bool = True, registration: bool = True, visiblejids: bool = True, changesubject: bool = False,
                 anycaninvite: bool = False, changenickname: bool = True, logenabled: bool = True,
                 registerednickname: bool = False, membersonly: bool = False, moderated: bool = False,
                 broadcastroles: list[str] = None, owners: list[str] = None, owner_groups: list[str] = None,
                 admins: list[str] = None, admin_groups: list[str] = None, members: list[str] = None,
                 member_groups: list[str] = None, outcasts: list[str] = None, outcast_groups: list[str] = None,
                 send_invitations:bool = False) -> bool:
        """
        Update a chat room.

        :param roomname: The name/id of the room. Does not permit spaces or special characters. Case-insensitive. Room names cannot be changed.
        :param naturalname: Display name of the room. Permits special characters.
        :param description: Description text of the room. Permits special characters.
        :param servicename: (optional) The name of the group chat service on which this room is to be created. Default: ``conference``.
        :param subject: (optional) Subject of the room.
        :param password: (optional) The password that a user must provide to enter the room.
        :param maxusers: (optional) The maximum number of occupants that can be simultaneously in the room. Default: ``0`` (unlimited).
        :param persistent: (optional) Save this room to the database to make its configurations persistent together with the affiliation of the users. If ``False``, the room will be destroyed when the last occupant leave the room. Default: ``True``.
        :param public: (optional) Allow the room to be searchable and visible through service discovery. Default: ``True``.
        :param registration: (optional) Allow users to register with the room. Default: ``True``.
        :param visiblejids: (optional) Include JIDs of all occupants in presence packets. Default: ``True``.
        :param changesubject: (optional) Allow participants to change the room’s subject. Default: ``True``.
        :param anycaninvite: (optional) Allow occupants to invite other users to the room. Affects members-only rooms (``membersOnly=True``). Default: ``False``.
        :param changenickname: (optional) Allow occupants to change their nicknames. Default: ``True``.
        :param logenabled: (optional) Log the room’s conversation. Default: ``True``.
        :param registerednickname: (optional) Require users to join with their registered nickname. Default: ``False``.
        :param membersonly: (optional) Require an invitation to enter the room. Default: ``False``.
        :param moderated: (optional) Require “voice” to send messages to all occupants. Default: ``False``.
        :param broadcastroles: (optional) The list of roles of which presence will be broadcasted to the rest of the occupants e.g. any from ``['moderator', 'participant', 'visitor']``.
        :param owners: (optional) A list of room owner JIDs e.g. ``['owner@localhost',]``.
        :param owner_groups: (optional) A list of group names to be considered room owners.
        :param admins: (optional) A list of room admin JIDs e.g. ``['admin@localhost',]``.
        :param admin_groups: (optional) A list of group names to be considered room admins.
        :param members: (optional) A list of room member JIDs e.g. ``['member@localhost',]``. The collection contains the bare JIDs of the users with member affiliation.
        :param member_groups: (optional) A list of group names to be considered room members.
        :param outcasts: (optional) A list of room outcast user JIDs e.g. ``['outcast@localhost',]``. An outcast user is not allowed to join the room again (i.e. banned).
        :param outcast_groups: (optional) A list of group names to be considered room outcasts (i.e. banned).
        :param send_invitations: (optional) Send invitations to affiliated users. Default: ``False``.

        :return: True
        """
        payload = {
            'roomName': roomname,
            'naturalName': naturalname,
            'description': description,
            'subject': subject,
            'password': password,
            'maxUsers': maxusers,
            'persistent': persistent,
            'publicRoom': public,
            'registrationEnabled': registration,
            'canAnyoneDiscoverJID': visiblejids,
            'canOccupantsChangeSubject': changesubject,
            'canOccupantsInvite': anycaninvite,
            'canChangeNickname': changenickname,
            'logEnabled': logenabled,
            'loginRestrictedToNickname': registerednickname,
            'membersOnly': membersonly,
            'moderated': moderated,
            'broadcastPresenceRoles': broadcastroles,
            'owners': owners,
            'ownerGroups': owner_groups,
            'admins': admins,
            'adminGroups': admin_groups,
            'members': members,
            'memberGroups': member_groups,
            'outcasts': outcasts,
            'outcastGroups': outcast_groups,
        }
        endpoint = '/'.join([self.endpoint, '{}'])
        params = {'servicename': servicename, 'sendinvitations': send_invitations}
        return self._submit_request(put, endpoint, args=[roomname], json=payload, params=params)

    def grant_user_role(self, roomname: str, username: str, role: str, servicename: str = 'conference') -> bool:
        """
        Grant role to chat room user.

        :param roomname: The name of the room in which to grant the user the role.
        :param username: The local username or the user JID. Note that name collisions with groups results in that group being granted the role instead, so full JIDs are preferred.
        :param role: Any from ``owners``, ``admins``, ``members``, ``outcasts`` (banned).
        :param servicename: (optional) The name of the group chat service on which to grant the room role. Default: ``conference``.

        :return: True
        """
        endpoint = '/'.join([self.endpoint, '{}', role, '{}'])
        params = {'servicename': servicename}
        return self._submit_request(post, endpoint, args=[roomname, username], params=params)

    def bulk_grant_users_role(self, roomname: str, role: str, users: list[str], servicename: str = 'conference', send_invitations:bool = False) -> bool:
        """
        Grant role to multiple chat room users. This will replace any existing role these users may have in this room.

        This endpoint is currently broken (REST API plugin v1.12.0): https://github.com/igniterealtime/openfire-restAPI-plugin/issues/163

        :param roomname: Name of the room.
        :param role: The affiliation of the users to the room. One of ``owners``, ``admins``, ``members``, or ``outcasts``.
        :param users: List of usernames or JIDs to grant the role.
        :param servicename: (optional) The name of the group chat service. Default: ``conference``.
        :param send_invitations: (optional) Send invitations to newly affiliated users. Default: ``False``.

        :return: True
        """
        endpoint = '/'.join([self.endpoint, '{}', role])
        params = {'servicename': servicename, 'sendinvitations':send_invitations}
        payload = {role: users}
        return self._submit_request(post, endpoint, args=[roomname], params=params, json=payload)

    def grant_group_role(self, roomname: str, groupname: str, role: str, servicename: str = 'conference') -> bool:
        """
        Grant role to chat room group.

        :param roomname: The name of the room in which to grant the group the role.
        :param groupname: The name of the group to which to add the role.
        :param role: Any from ``owners``, ``admins``, ``members``, ``outcasts`` (banned).
        :param servicename: (optional) The name of the group chat service on which to grant the room role. Default: ``conference``.

        :return: True
        """
        endpoint = '/'.join([self.endpoint, '{}', role, 'group', '{}'])
        params = {'servicename': servicename}
        return self._submit_request(post, endpoint, args=[roomname, groupname], params=params)

    def revoke_user_role(self, roomname: str, username: str, role: str, servicename: str = 'conference') -> bool:
        """
        Revoke role from chat room user.

        :param roomname: The name of the room in which to revoke the user role.
        :param username: The local username or the user JID. Note that name collisions with groups results in that group being granted the role instead, so JIDs are preferred here (as of REST API plugin v1.11.0).
        :param role: Any from ``owners``, ``admins``, ``members``, ``outcasts`` (banned).
        :param servicename: (optional) The name of the group chat service on which to revoke the room role. Default: ``conference``.

        :return: True
        """
        endpoint = '/'.join([self.endpoint, '{}', role, '{}'])
        params = {'servicename': servicename}
        return self._submit_request(delete, endpoint, args=[roomname, username], params=params)

    def revoke_group_role(self, roomname: str, groupname: str, role: str, servicename: str = 'conference') -> bool:
        """
        Revoke role from chat room group.

        :param roomname: The name of the room in which to revoke the group role.
        :param groupname: The name of the group from which to revoke the role.
        :param role: Any from ``owners``, ``admins``, ``members``, ``outcasts`` (banned).
        :param servicename: (optional) The name of the group chat service on which to revoke the room role. Default: ``conference``.

        :return: True
        """
        endpoint = '/'.join([self.endpoint, '{}', role, 'group', '{}'])
        params = {'servicename': servicename}
        return self._submit_request(delete, endpoint, args=[roomname, groupname], params=params)

    def get_users_with_role(self, roomname: str, role: str, servicename: str='conference') -> list[str]:
        """
        Get a list of all users with a given role in a room.

        :param roomname: The name of the room.
        :param role: The affiliation of the users to the room. One of ``owners``, ``admins``, ``members``, or ``outcasts``.
        :param servicename: (optional) The name of the group chat service. Default: ``conference``.

        :return: List of JIDs with the given role e.g. ```['username@example.com']```.
        """
        endpoint = '/'.join([self.endpoint, '{}', role])
        params = {'servicename': servicename}
        return self._submit_request(get, endpoint, args=[roomname], params=params)[role]

    def replace_users_with_role(self, roomname: str, role: str, users: list[str], servicename: str='conference', send_invitations: bool=False) -> bool:
        """
        Replaces all users in a given role with a new list of users. This will replace any existing role these users may have in this room.

        This endpoint is currently broken (REST API plugin v1.12.0): https://github.com/igniterealtime/openfire-restAPI-plugin/issues/163

        :param roomname: Name of the room.
        :param role: The affiliation of the users to the room. One of ``owners``, ``admins``, ``members``, or ``outcasts``.
        :param users: List of usernames or JIDs to grant the role.
        :param servicename: (optional) The name of the group chat service. Default: ``conference``.
        :param send_invitations: (optional) Send invitations to newly affiliated users. Default: ``False``.

        :return: True
        """
        endpoint = '/'.join([self.endpoint, '{}', role])
        params = {'servicename': servicename, 'sendinvitations': send_invitations}
        payload = {role: users}
        return self._submit_request(put, endpoint, args=[roomname], params=params, json=payload)

    def invite(self, roomname:str, name:str, reason:str=None) -> bool:
        """
        Invite a user or group to a chat room.

        :param roomname: Name of the room to invite to.
        :param name: Username or JID, or group name, to invite.
        :param reason: (optional) Message to include in the invite.

        :return: True
        """
        payload = {'reason': reason}
        endpoint = '/'.join([self.endpoint, '{}', 'invite', name])
        return self._submit_request(post, endpoint, args=[roomname], json=payload)

    def bulk_invite(self, roomname: str, names:list[str], reason:str=None) -> bool:
        """
        Invite multiple users or groups to a chat room.

        :param roomname: Name of the room to invite to.
        :param names: List of usernames or JIDs, or group names, to invite.
        :param reason: (optional) Message to include in the invite.

        :return: True
        """
        payload = {'reason': reason, 'jidsToInvite': names}
        endpoint = '/'.join([self.endpoint, '{}', 'invite'])
        return self._submit_request(post, endpoint, args=[roomname], json=payload)

    def get_chat_services(self) -> list[dict[str, str|bool]]:
        """
        Retrieve all chat services.

        :return: List of all chat services.

         Chat services are returned in the form::

            [
                {
                'serviceName': 'conference',
                'description': 'Public Chatrooms',
                'hidden': False
                }
            ]
        """
        return self._submit_request(get, self.endpoint.rpartition('/')[0] + '/chatservices')['chatService']

    def add_chat_service(self, servicename: str, description: str, hidden:bool=False) -> bool:
        """
        Create a new chat service.

        :param servicename: Name of the chat service to create. Does not permit special characters. Case-sensitive.
        :param description: Description of the chat service. Permits special characters.
        :param hidden: (optional) Whether the chat service is hidden. Default ``False``.

        :return: True
        """
        payload = {
            'serviceName': servicename,
            'description': description,
            'hidden': hidden,
        }
        return self._submit_request(post, self.endpoint.rpartition('/')[0] + '/chatservices', json=payload)