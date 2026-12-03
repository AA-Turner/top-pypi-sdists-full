import logging
import re
import ssl

import slixmpp
from django.utils.crypto import get_random_string

from openfire_restapi import OpenfireRestApiClient
from openfire_restapi import exceptions
from django.conf import settings

from allianceauth.groupmanagement.models import ReservedGroupName

api = OpenfireRestApiClient(settings.OPENFIRE_ADDRESS, settings.OPENFIRE_SECRET_KEY)

logger = logging.getLogger(__name__)


class OpenfireManager:
    def __init__(self) -> None:
        pass

    @staticmethod
    def add_address_to_username(username: str, prefix: str = None) -> str:
        if prefix:
            return username + '@' + prefix + '.' + settings.JABBER_SERVER
        return username + "@" + settings.JABBER_SERVER

    @staticmethod
    def __sanitize_username(username: str) -> str:
        # https://xmpp.org/extensions/xep-0106.html#escaping
        replace = [
            ("\\", "\\5c"),  # Escape backslashes first to double escape existing escape sequences
            ("\"", "\\22"),
            ("&", "\\26"),
            ("'", "\\27"),
            ("/", "\\2f"),
            (":", "\\3a"),
            ("<", "\\3c"),
            (">", "\\3e"),
            ("@", "\\40"),
            ("\u007F", ""),
            ("\uFFFE", ""),
            ("\uFFFF", ""),
            (" ", "\\20"),
        ]

        sanitized = username.strip(' ')

        for find, rep in replace:
            sanitized = sanitized.replace(find, rep)

        return sanitized

    @staticmethod
    def _sanitize_groupname(name: str) -> str:
        # while openfire supports special characters in groupnames, the broadcast plugin doesn't
        name = name.strip(' _').lower()
        return re.sub(r'[^\w.-]', '', name)

    @staticmethod
    def add_user(username: str) -> tuple[str, str]:
        logger.debug(f"Adding username {username} to openfire.")
        try:
            sanitized_username = OpenfireManager.__sanitize_username(username)
            password = get_random_string(length=20)
            api.users.add_user(sanitized_username, password, name=username)
            logger.info(f"Added openfire user {username}")
        except exceptions.UserAlreadyExistsException:
            # User exist
            logger.error(f"Attempting to add a user {username} to openfire which already exists on server.")
            return "", ""

        return sanitized_username, password

    @staticmethod
    def delete_user(username: str) -> bool:
        logger.debug(f"Deleting user {username} from openfire.")
        try:
            api.users.delete_user(username)
            logger.info(f"Deleted user {username} from openfire.")
            return True
        except exceptions.UserNotFoundException:
            logger.error(f"Attempting to delete a user {username} from openfire which was not found on server.")
            return False

    @staticmethod
    def lock_user(username: str) -> None:
        logger.debug(f"Locking openfire user {username}")
        api.users.lock_user(username)
        logger.info(f"Locked openfire user {username}")

    @staticmethod
    def unlock_user(username: str) -> None:
        logger.debug(f"Unlocking openfire user {username}")
        api.users.unlock_user(username)
        logger.info(f"Unlocked openfire user {username}")

    @staticmethod
    def update_user_pass(username: str, password: str | None = None) -> str:
        logger.debug(f"Updating openfire user {username} password.")
        try:
            if not password:
                password = get_random_string(length=20)
            api.users.update_user(username, password=password)
            logger.info(f"Updated openfire user {username} password.")
            return password
        except exceptions.UserNotFoundException:
            logger.error(f"Unable to update openfire user {username} password - user not found on server.")
            return ""

    @classmethod
    def _ensure_server_groups_exist(cls, groups: list[str]) -> None:
        """Create groups with the sanitized name as the groupname and original name as the description"""
        names = {cls._sanitize_groupname(g):g for g in groups}
        server_groups = api.groups.get_groups()
        for n in names:
            if n not in server_groups:
                api.groups.add_group(n, names[n])

    @classmethod
    def update_user_groups(cls, username: str, groups: list[str]) -> None:
        logger.debug(f"Updating openfire user {username} groups {groups}")
        s_groups = list(map(cls._sanitize_groupname, groups))  # Sanitized group names
        remote_groups = api.users.get_user_groups(username)
        remote_groups = list(map(cls._sanitize_groupname, remote_groups))
        reserved_groups = list(map(cls._sanitize_groupname, ReservedGroupName.objects.values_list('name', flat=True)))
        logger.debug(f"Openfire user {username} has groups {remote_groups}")
        add_groups = []
        del_groups = []
        for g in s_groups:
            if g not in remote_groups and g not in reserved_groups:
                add_groups.append(g)
        for g in remote_groups:
            if g not in s_groups and g not in reserved_groups:
                del_groups.append(g)
        logger.info(
            f"Updating openfire groups for user {username} - adding {add_groups}, removing {del_groups}")
        if add_groups:
            cls._ensure_server_groups_exist(add_groups)
            api.users.add_user_groups(username, add_groups)
        if del_groups:
            api.users.remove_user_groups(username, del_groups)

    @staticmethod
    def delete_user_groups(username: str, groups: list[str]) -> None:
        logger.debug(f"Deleting openfire groups {groups} from user {username}")
        api.users.remove_user_groups(username, groups)
        logger.info(f"Deleted groups {groups} from openfire user {username}")

    @classmethod
    def send_group_message(cls, group_name: str, message: str) -> None:
        if group_name != 'all':
            cls._ensure_server_groups_exist([group_name])  # get HTTP500 if group doesn't exist yet

        s_group_name = cls._sanitize_groupname(group_name)
        to_address = cls.add_address_to_username(s_group_name, prefix=settings.BROADCAST_SERVICE_NAME)
        xmpp = PingBot(cls.add_address_to_username(settings.BROADCAST_USER), settings.BROADCAST_USER_PASSWORD, to_address, message)
        xmpp.register_plugin('xep_0030')  # Service Discovery
        xmpp.register_plugin('xep_0199')  # XMPP Ping
        if xmpp.connect():
            xmpp.process()
            if xmpp.message_sent:
                logger.debug(f"Sent jabber ping to group {group_name}")
                return
            else:
                err = "Failed to send Openfire broadcast message."
                logger.error(err)
                raise PingBotException(err)
        else:
            logger.error("Unable to connect to jabber server")
            raise PingBotException("Unable to connect to jabber server.")

    @classmethod
    def send_user_message(cls, username: str, message: str) -> None:
        logger.debug(f"Sending jabber ping to user {username} with message {message}")
        to_address = cls.add_address_to_username(username)
        xmpp = PingBot(cls.add_address_to_username(settings.BROADCAST_USER), settings.BROADCAST_USER_PASSWORD, to_address, message)
        xmpp.register_plugin('xep_0030')  # Service Discovery
        xmpp.register_plugin('xep_0199')  # XMPP Ping
        if xmpp.connect():
            xmpp.process()
            if xmpp.message_sent:
                logger.debug(f"Sent jabber ping to user {username}")
                return
            else:
                err = "Failed to send Openfire user message."
                logger.error(err)
                raise PingBotException(err)
        else:
            logger.error("Unable to connect to jabber server")
            raise PingBotException("Unable to connect to jabber server.")

    @classmethod
    def send_room_message(cls, roomname: str, message: str, room_password: str = '', chatservice: str = 'conference') -> None:
        # ensure broadcast user can message room_name
        api.rooms.grant_user_role(roomname, settings.BROADCAST_USER, 'members', servicename=chatservice)

        room_address = cls.add_address_to_username(roomname, prefix=chatservice)
        xmpp = RoomBot(
            cls.add_address_to_username(settings.BROADCAST_USER),
            settings.BROADCAST_USER_PASSWORD,
            room_address,
            settings.BROADCAST_USER,
            message,
            room_password=room_password
        )
        xmpp.register_plugin('xep_0030')  # Service Discovery
        xmpp.register_plugin('xep_0045')  # Multi-User Chat
        xmpp.register_plugin('xep_0199')  # XMPP Ping
        if xmpp.connect():
            xmpp.process()
            if xmpp.message_sent:
                logger.debug(f"Sent jabber message to room_name {roomname}")
                return
            else:
                message = "Failed to send Openfire room_name message."
                logger.error(message)
                raise PingBotException(message)
        else:
            logger.error("Unable to connect to jabber server")
            raise PingBotException("Unable to connect to jabber server.")

    @staticmethod  # sends to all online users
    def send_system_message(message: str) -> None:
        api.messages.send_broadcast(message)


class OneshotBot(slixmpp.ClientXMPP):
    def __init__(self, *args, **kwargs) -> None:
        super().__init__(*args, **kwargs)

        self.reconnect_max_attempts = 5
        self.auto_reconnect = False

        if getattr(settings, 'BROADCAST_IGNORE_INVALID_CERT', False):
            # https://codeberg.org/poezio/slixmpp/issues/3751
            self.ssl_context.check_hostname = False
            self.ssl_context.verify_mode = ssl.CERT_NONE

            self.add_event_handler("ssl_invalid_chain", self.discard)

    def discard(self, *args, **kwargs) -> None:  # do nothing with the event
        return

    def process(self) -> None:
        # removed in slixmpp v1.9.0, but it essentially just did this
        # https://slixmpp.readthedocs.io/en/slix-1.17.0/howto/remove_process.html
        self.loop.run_until_complete(self.disconnected)


class PingBot(OneshotBot):
    """
    A copy-paste of the example client bot from
    https://slixmpp.readthedocs.io/en/slix-1.17.0/getting_started/sendlogout.html
    """
    def __init__(self, jid: str, password: str, recipient: str, message: str) -> None:
        super().__init__(jid, password)
        # The message we wish to send, and the JID that
        # will receive it.
        self.recipient = recipient
        self.msg = message

        # Success checking
        self.message_sent = False

        # The session_start event will be triggered when
        # the bot establishes its connection with the server
        # and the XML streams are ready for use. We want to
        # listen for this event so that we can initialize
        # our roster.
        self.add_event_handler("session_start", self.start)

    def start(self, event) -> None:
        self.send_presence()
        self.get_roster()

        self.send_message(
            mto=self.recipient,
            mbody=self.msg,
            mtype='chat'
        )

        self.message_sent = True
        # Using wait=True ensures that the send queue will be
        # emptied before ending the session.
        self.disconnect(wait=True)


class PingBotException(Exception):
    pass


class RoomBot(OneshotBot):
    """
    Copied from https://slixmpp.readthedocs.io/en/slix-1.17.0/getting_started/muc.html
    """

    def __init__(self, jid: str, password: str, room: str, nick: str, message: str, room_password: str = '') -> None:
        super().__init__(jid, password)

        self.room = room
        self.nick = nick

        self.room_password = room_password
        self.message = message

        self.message_sent = False

        self.add_event_handler("session_start", self.start)

    async def start(self, event) -> None:
        await self.plugin['xep_0045'].join_muc_wait(
            self.room,
            self.nick,
            password=self.room_password,
            timeout=5
            )

        self.send_message(
            mto=self.room,
            mbody=self.message,
            mtype='groupchat'
        )
        self.message_sent = True

        self.disconnect(wait=True)
