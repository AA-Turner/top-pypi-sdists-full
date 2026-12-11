import os
import unittest
from unittest.mock import patch

import boto3
from botocore.config import Config

from sagemaker_studio._user_agent import USER_AGENT, tag_client


def _client(**kwargs):
    return boto3.client(
        "athena",
        region_name="us-east-1",
        aws_access_key_id="key",
        aws_secret_access_key="secret",
        **kwargs,
    )


class TestUserAgent(unittest.TestCase):
    def test_token_is_pinned(self):
        # CloudTrail queries filter on this exact string.
        self.assertEqual("sagemaker_unified_studio_python_sdk", USER_AGENT)

    def test_header_carries_token(self):
        client = tag_client(_client())
        self.assertIn(USER_AGENT, sent_user_agent(client, "list_work_groups").split())

    def test_keeps_existing_extra(self):
        client = tag_client(_client(config=Config(user_agent_extra="caller/1.0")))
        self.assertEqual("caller/1.0 " + USER_AGENT, client.meta.config.user_agent_extra)

    def test_tags_only_the_given_client(self):
        tagged = tag_client(_client())
        other = _client()
        self.assertIn(USER_AGENT, sent_user_agent(tagged, "list_work_groups"))
        self.assertNotIn(USER_AGENT, sent_user_agent(other, "list_work_groups"))

    def test_keeps_defaults_mode_connect_timeout(self):
        # A creation-time Config would pin connect_timeout to 60s; tagging afterwards must not.
        with patch.dict(os.environ, {"AWS_DEFAULTS_MODE": "in-region"}):
            client = tag_client(_client())
        self.assertEqual(1.1, client.meta.config.connect_timeout)

    def test_client_without_config_is_returned_untouched(self):
        client = object()
        self.assertIs(client, tag_client(client))


class _Captured(Exception):
    pass


def sent_user_agent(client, operation, **params):
    """The User-Agent header ``client`` sends for ``operation``, captured before it leaves."""
    seen = {}

    def capture(request, **_):
        seen["ua"] = request.headers["User-Agent"]
        raise _Captured()

    client.meta.events.register("before-send.*", capture)
    try:
        getattr(client, operation)(**params)
    except _Captured:
        pass
    ua = seen["ua"]
    return ua.decode() if isinstance(ua, bytes) else ua
