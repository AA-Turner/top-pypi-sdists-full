import re
from datetime import datetime, timezone
from markdown import Markdown
from io import StringIO
from logging import getLogger
from collections import defaultdict
from uuid import uuid4
from django.contrib.humanize.templatetags.humanize import naturaltime
from django.db import models
from django.contrib.auth.models import Group
from .manager import OpenfireManager

logger = getLogger(__name__)


class OpenfireUser(models.Model):
    user = models.OneToOneField("auth.User", primary_key=True, on_delete=models.CASCADE, related_name="openfire")
    username = models.CharField(max_length=254)

    class Meta:
        default_permissions = ()
        permissions = (
            ("access_openfire", "Can access the Openfire service"),
            # Intentionally Commented out
            # AAv0 has these in the Auth_ Content Type
            # ('jabber_broadcast', 'jabber_broadcast'),
            # ('jabber_broadcast_all', 'jabber_broadcast_all'),
        )

    def __str__(self) -> str:
        return self.username


def unmark_element(element, stream=None):  # https://stackoverflow.com/a/54923798
    if stream is None:
        stream = StringIO()
    if element.text:
        stream.write(element.text)
    for sub in element:
        unmark_element(sub, stream)
    if element.tail:
        stream.write(element.tail)
    return stream.getvalue()

Markdown.output_formats['plain'] = unmark_element

def strip_markdown_formatting(text: str) -> str:
    """Remove all markdown formatting from a given string."""
    md = Markdown(output_format='plain')
    md.stripTopLevelTags = False
    return md.convert(text)


def parse_discord_timestamp(timestamp: str) -> str:
    """Convert a Discord-format timestamp into human-readable text."""
    ts = re.match(r'\<t:(?P<timestamp>\d+):(?P<format>[tTfFdDR])\>', timestamp)
    if not ts:  # no match, don't understand format
        return timestamp
    ts = ts.groupdict()
    date = datetime.fromtimestamp(int(ts['timestamp']), tz=timezone.utc)
    if ts['format'] == 't':
        return date.strftime('%-I:%M %p')
    elif ts['format'] == 'T':
        return date.strftime('%-I:%M:%S %p')
    elif ts['format'] == 'd':
        return date.strftime('%x')
    elif ts['format'] == 'D':
        return date.strftime('%B %d, %Y')
    elif ts['format'] == 'f':
        return date.strftime('%B %d, %Y at %-I:%M %p')
    elif ts['format'] == 'F':
        return date.strftime('%A, %B %d, %Y at %-I:%M %p')
    elif ts['format'] == 'R':
        return naturaltime(date).replace('\\xa0', ' ')
    else:
        return date.isoformat()  # default, should never happen, but makes pycharm shut up

def parse_timestamps(text: str) -> str:
    """Replaces all recognized Discord-format timestamps with human-readable text."""
    timestamps = re.findall(r'\<t:\d+:[tTfFdDR]\>', text)
    for ts in timestamps:
        text = text.replace(ts, parse_discord_timestamp(ts))
    return text


class OpenfireWebhook(models.Model):
    class Meta:
        abstract = True

    uuid = models.UUIDField(primary_key=True, default=uuid4)
    description = models.CharField(max_length=100, help_text='Short description of this webhook.')
    discord_webhook = models.BooleanField(default=True, choices=((True, 'Discord'), (False, 'Other')), verbose_name='Payload format', help_text='Handle incoming webhook payloads as if formatted for Discord, or other format.')
    message_format = models.TextField(blank=True, help_text='Formatting of message based on webhook payload for non-Discord payload foramts. Enter an f-string template which is evaluated with the payload contents (e.g. "{title}\\n{message}"). Leave blank to return raw payload contents.')

    def _format_discord_payload(self, payload: dict) -> str:
        content = payload.get('content', '')
        embeds = []
        for embed in payload.get('embeds', []):
            dsc = embed.get('description', '')
            footer = embed.get('footer', {}).get('text', '')
            title = embed.get('title', '')
            url = embed.get('url', '')
            to_append = [x for x in [title, dsc, footer, url] if x]  # only append fields that have values
            if to_append:
                embeds.append('\r\n'.join(to_append))
        message = '\r\n'.join([content] + embeds)
        return strip_markdown_formatting(parse_timestamps(message))

    def _format_payload(self, payload: dict, **kwargs) -> str:
        """
        Takes a received json payload and formats it into the message_format string using f-strings.
        Extra kwargs are added to the payload before formatting.
        Missing keys are replaced with an empty string.
        The functions `strip_markdown` and `parse_timestamp` are provided.
        """
        args = defaultdict(str)
        args['strip_markdown'] = strip_markdown_formatting
        args['parse_timestamp'] = parse_timestamps
        args.update(payload)
        args.update(kwargs)
        return eval(f"f{self.message_format!r}", args)

    def process_payload(self, payload: dict|str, **kwargs) -> str:
        """
        Determine how to handle incoming payload based on model settings.
        Accepts additional kwargs available to ``eval`` if not a discord payload.
        """
        if self.discord_webhook:
            return self._format_discord_payload(payload)
        elif self.message_format:
            return self._format_payload(payload, **kwargs)
        return str(payload)

    def process_message(self, payload: dict|str):  # pragma: noqa
        """
        Process webhook payload into message, optionally passing additional parameters, and then send the message.
        """
        message = self.process_payload(payload)
        self.send_message(message)

    def send_message(self, message: str):
        """
        Example handling of a webhook message. Logs message at debug level.
        """
        logger.debug(message)

    def __str__(self):
        return self.description


class GroupMessageWebhook(OpenfireWebhook):
    group_name = models.CharField(max_length=255, help_text='Name of the group to which to send the message.')

    def process_message(self, payload: dict):
        message = self.process_payload(payload, group_name=self.group_name)  # insert group_name as an arg
        self.send_message(message)

    def send_message(self, message: str):
        OpenfireManager.send_group_message(self.group_name, message)


class RoomMessageWebhook(OpenfireWebhook):
    room_name = models.CharField(max_length=255, help_text='Name of the room in which to send the message.')
    room_password = models.CharField(
        max_length=255,
        blank=True,
        help_text='Password for access to the room (if needed).',
    )
    chat_service = models.CharField(
        max_length=255,
        default='conference',
        help_text='Name of the multi-user chat service in which this room is located.',
    )

    def process_message(self, payload: dict):
        message = self.process_payload(payload, room_name=self.room_name)  # insert room_name name as arg
        self.send_message(message)

    def send_message(self, message: str):
        OpenfireManager.send_room_message(self.room_name, message, room_password=self.room_password, chatservice=self.chat_service)


class UserMessageWebhook(OpenfireWebhook):
    username = models.CharField(
        max_length=255,
        help_text='Username of the Openfire user account to which to send the message.',
    )

    def process_message(self, payload: dict):
        message = self.process_payload(payload, username=self.username) # insert username as arg
        self.send_message(message)

    def send_message(self, message: str):
        OpenfireManager.send_user_message(self.username, message)


class SystemMessageWebhook(OpenfireWebhook):
    def send_message(self, message: str):
        OpenfireManager.send_system_message(message)
