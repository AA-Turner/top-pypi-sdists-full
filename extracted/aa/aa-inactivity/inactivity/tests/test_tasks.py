import datetime as dt
from http import HTTPStatus
from unittest.mock import patch

import discord
import requests
from celery.exceptions import Retry as CeleryRetry

from django.utils.timezone import localdate, now

from app_utils.testdata_factories import GroupFactory
from app_utils.testing import NoSocketsTestCase
from memberaudit.models import Character
from memberaudit.tests.testdata.factories_2 import (
    CharacterFactory,
    CharacterOnlineStatusFactory,
    CharacterUpdateStatusFactory,
)

from inactivity import tasks
from inactivity.models import InactivityPing, Webhook
from inactivity.tests.factories import (
    InactivityPingConfigFactory,
    InactivityPingFactory,
    LeaveOfAbsenceFactory,
    UserMainRequestorFactory,
    WebhookFactory,
)

MODELS_PATH = "inactivity.models"
TASKS_PATH = "inactivity.tasks"


@patch(TASKS_PATH + ".send_message_to_webhook.apply_async", spec=True)
@patch(TASKS_PATH + ".notify.danger", spec=True)
class TestSendInactivityPing(NoSocketsTestCase):
    def test_should_ping_user_and_webhook_when_configured_for_inactivity(
        self, mock_notify_user, mock_send_message_to_webhook
    ):
        # given
        config = InactivityPingConfigFactory()
        user = UserMainRequestorFactory()
        WebhookFactory(
            ping_configs=[config],
            notification_types=[Webhook.NotificationType.INACTIVE_USER],
        )

        # when
        tasks.send_inactivity_ping(user_pk=user.pk, config_pk=config.pk)

        # then
        args, _ = mock_notify_user.call_args
        self.assertEqual(args[0], user)
        self.assertTrue(mock_send_message_to_webhook.called)
        self.assertTrue(
            InactivityPing.objects.filter(
                user=user,
                config=config,
                timestamp__gte=now() - dt.timedelta(seconds=10),
            ).exists()
        )

    def test_should_not_ping_webhooks_with_correct_configuration(
        self, _, mock_send_message_to_webhook
    ):
        # given
        config = InactivityPingConfigFactory()
        user = UserMainRequestorFactory()
        # Webhooks to ping
        hook_1 = WebhookFactory(
            is_active=True,
            ping_configs=[config],
            notification_types=[Webhook.NotificationType.INACTIVE_USER],
        )
        hook_2 = WebhookFactory(
            is_active=True,
            notification_types=[Webhook.NotificationType.INACTIVE_USER],
        )
        hook_3 = WebhookFactory(
            is_active=True,
            notification_types=[
                Webhook.NotificationType.INACTIVE_USER,
                Webhook.NotificationType.LOA_APPROVED,
                Webhook.NotificationType.LOA_NEW,
            ],
        )
        # Webhooks not to ping
        WebhookFactory(
            is_active=True,
            ping_configs=[config],
            notification_types=[Webhook.NotificationType.LOA_APPROVED],
        )
        WebhookFactory(
            is_active=False,
            notification_types=[Webhook.NotificationType.INACTIVE_USER],
        )

        # when
        tasks.send_inactivity_ping(user_pk=user.pk, config_pk=config.pk)

        # then
        called_webhook_pks = {
            x[1]["kwargs"]["webhook_pk"]
            for x in mock_send_message_to_webhook.call_args_list
        }
        self.assertEqual(called_webhook_pks, {hook_1.pk, hook_2.pk, hook_3.pk})

    def test_should_use_username_when_user_has_no_main(
        self, mock_notify_user, mock_send_message_to_webhook
    ):
        # given
        user = UserMainRequestorFactory()
        CharacterFactory(user=user)
        user.profile.main_character = None
        user.profile.save()
        config = InactivityPingConfigFactory()
        WebhookFactory()

        # when
        tasks.send_inactivity_ping(user_pk=user.pk, config_pk=config.pk)

        # then
        self.assertTrue(mock_send_message_to_webhook.called)
        content = mock_send_message_to_webhook.call_args.kwargs["kwargs"]["content"]
        self.assertIn(user.username, content)

    def test_should_ping_user_only(
        self, mock_notify_user, mock_send_message_to_webhook
    ):
        # given
        config = InactivityPingConfigFactory()
        user = UserMainRequestorFactory()

        # when
        tasks.send_inactivity_ping(user_pk=user.pk, config_pk=config.pk)

        # then
        args, _ = mock_notify_user.call_args
        self.assertEqual(args[0], user)
        self.assertFalse(mock_send_message_to_webhook.called)

    @patch(TASKS_PATH + ".INACTIVITY_NOTIFY_USER", False)
    def test_should_not_notify_user_when_disabled_by_settings(
        self, mock_notify_user, mock_send_message_to_webhook
    ):
        # given
        config = InactivityPingConfigFactory()
        user = UserMainRequestorFactory()
        WebhookFactory(
            ping_configs=[config],
            notification_types=[Webhook.NotificationType.INACTIVE_USER],
        )

        # when
        tasks.send_inactivity_ping(user_pk=user.pk, config_pk=config.pk)

        # then
        self.assertFalse(mock_notify_user.called)
        self.assertTrue(mock_send_message_to_webhook.called)
        self.assertTrue(
            InactivityPing.objects.filter(user=user, config=config).exists()
        )

    def test_should_not_ping_again_when_already_pinged(
        self, mock_notify_user, mock_send_message_to_webhook
    ):
        # given
        config = InactivityPingConfigFactory()
        user = UserMainRequestorFactory()
        WebhookFactory(
            ping_configs=[config],
            notification_types=[Webhook.NotificationType.INACTIVE_USER],
        )
        InactivityPingFactory(user=user, config=config)

        # when
        tasks.send_inactivity_ping(user_pk=user.pk, config_pk=config.pk)

        # then
        self.assertFalse(mock_notify_user.called)
        self.assertFalse(mock_send_message_to_webhook.called)
        self.assertEqual(
            InactivityPing.objects.filter(user=user, config=config).count(), 1
        )


@patch(TASKS_PATH + ".send_inactivity_ping", spec=True)
class TestCheckInactivityForUser(NoSocketsTestCase):
    def test_should_ping_for_inactive_user(self, mock_send_inactivity_ping):
        # given
        user = UserMainRequestorFactory()
        character = CharacterFactory(user=user)
        last_login = (now() - dt.timedelta(days=5)).replace(
            hour=12, minute=0, second=0, microsecond=0
        )
        CharacterOnlineStatusFactory(
            character=character,
            last_login=last_login,
            last_logout=last_login + dt.timedelta(hours=4),
        )
        InactivityPingConfigFactory(days=3)

        # when
        tasks.check_inactivity_for_user(user_pk=user.pk)

        # then
        self.assertTrue(mock_send_inactivity_ping.apply_async.called)

    def test_should_not_ping_for_active_user(self, mock_send_inactivity_ping):
        # given
        user = UserMainRequestorFactory()
        character = CharacterFactory(user=user)
        last_login = (now() - dt.timedelta(days=1)).replace(
            hour=12, minute=0, second=0, microsecond=0
        )
        CharacterOnlineStatusFactory(
            character=character,
            last_login=last_login,
            last_logout=last_login + dt.timedelta(hours=4),
        )
        InactivityPingConfigFactory(days=3)

        # when
        tasks.check_inactivity_for_user(user_pk=user.pk)

        # then
        self.assertFalse(mock_send_inactivity_ping.apply_async.called)

    def test_should_not_ping_for_user_without_character(
        self, mock_send_inactivity_ping
    ):
        # given
        user = UserMainRequestorFactory()
        InactivityPingConfigFactory(days=3)

        # when
        tasks.check_inactivity_for_user(user_pk=user.pk)

        # then
        self.assertFalse(mock_send_inactivity_ping.apply_async.called)

    def test_should_not_ping_when_online_status_is_missing(
        self, mock_send_inactivity_ping
    ):
        # given
        InactivityPingConfigFactory(days=3)
        last_login = now() - dt.timedelta(days=5)
        cases = [
            # name, main has online status, alt has online status, ping expected
            ("all missing", False, False, False),
            ("alt missing", True, False, False),
            ("main missing", False, True, False),
            ("none missing", True, True, True),
        ]
        for name, main_has_status, alt_has_status, expected in cases:
            with self.subTest(name):
                mock_send_inactivity_ping.reset_mock()
                user = UserMainRequestorFactory()
                main = CharacterFactory(user=user)
                alt = CharacterFactory(user=user, is_main=False)
                for character, has_status in [
                    (main, main_has_status),
                    (alt, alt_has_status),
                ]:
                    if has_status:
                        CharacterOnlineStatusFactory(
                            character=character,
                            last_login=last_login,
                            last_logout=last_login + dt.timedelta(hours=4),
                        )
                # when
                tasks.check_inactivity_for_user(user_pk=user.pk)
                # then
                self.assertEqual(mock_send_inactivity_ping.apply_async.called, expected)

    def test_should_only_wait_for_online_status_which_can_be_updated(
        self, mock_send_inactivity_ping
    ):
        # given
        InactivityPingConfigFactory(days=3)
        last_login = now() - dt.timedelta(days=5)
        online_status = Character.UpdateSection.ONLINE_STATUS
        assets = Character.UpdateSection.ASSETS
        cases = [
            # name, alt is disabled, sections of alt with has_token_error, ping expected
            ("not yet updated", False, {}, False),
            ("disabled", True, {}, True),
            ("token error", False, {online_status: True}, True),
            ("other error", False, {online_status: False}, False),
            ("token error in other section", False, {assets: True}, False),
            (
                "token error in other section only",
                False,
                {online_status: False, assets: True},
                False,
            ),
        ]
        for name, is_disabled, sections, expected in cases:
            with self.subTest(name):
                mock_send_inactivity_ping.reset_mock()
                user = UserMainRequestorFactory()
                CharacterOnlineStatusFactory(
                    character=CharacterFactory(user=user),
                    last_login=last_login,
                    last_logout=last_login + dt.timedelta(hours=4),
                )
                alt = CharacterFactory(
                    user=user, is_main=False, is_disabled=is_disabled
                )
                for section, has_token_error in sections.items():
                    CharacterUpdateStatusFactory(
                        character=alt,
                        section=section,
                        is_success=False,
                        has_token_error=has_token_error,
                    )
                # when
                tasks.check_inactivity_for_user(user_pk=user.pk)
                # then
                self.assertEqual(mock_send_inactivity_ping.apply_async.called, expected)

    def test_should_not_ping_but_warn_when_no_online_status_can_be_updated(
        self, mock_send_inactivity_ping
    ):
        # given
        InactivityPingConfigFactory(days=3)
        user = UserMainRequestorFactory()
        CharacterFactory(user=user, is_disabled=True)

        # when
        with self.assertLogs(tasks.logger, level="WARNING"):
            tasks.check_inactivity_for_user(user_pk=user.pk)

        # then
        self.assertFalse(mock_send_inactivity_ping.apply_async.called)

    def test_should_not_ping_for_excused_user(self, mock_send_inactivity_ping):
        # given
        user = UserMainRequestorFactory()
        character = CharacterFactory(user=user)
        last_login = (now() - dt.timedelta(days=4)).replace(
            hour=12, minute=0, second=0, microsecond=0
        )
        CharacterOnlineStatusFactory(
            character=character,
            last_login=last_login,
            last_logout=last_login + dt.timedelta(hours=4),
        )
        LeaveOfAbsenceFactory(
            user=user,
            start=last_login,
            end=now().date() + dt.timedelta(days=7),
            is_approved=True,
        )
        InactivityPingConfigFactory(days=3)

        # when
        tasks.check_inactivity_for_user(user_pk=user.pk)

        # then
        self.assertFalse(mock_send_inactivity_ping.apply_async.called)

    def test_should_not_ping_when_already_pinged(self, mock_send_inactivity_ping):
        # given
        user = UserMainRequestorFactory()
        character = CharacterFactory(user=user)
        last_login = (now() - dt.timedelta(days=4)).replace(
            hour=12, minute=0, second=0, microsecond=0
        )
        CharacterOnlineStatusFactory(
            character=character,
            last_login=last_login,
            last_logout=last_login + dt.timedelta(hours=4),
        )
        config = InactivityPingConfigFactory(days=3)
        InactivityPingFactory(user=user, config=config)

        # when
        tasks.check_inactivity_for_user(user_pk=user.pk)

        # then
        self.assertFalse(mock_send_inactivity_ping.apply_async.called)

    def test_should_ping_when_existing_loa_expired(self, mock_send_inactivity_ping):
        # given
        user = UserMainRequestorFactory()
        character = CharacterFactory(user=user)
        last_login = (now() - dt.timedelta(days=4)).replace(
            hour=12, minute=0, second=0, microsecond=0
        )
        CharacterOnlineStatusFactory(
            character=character,
            last_login=last_login,
            last_logout=last_login + dt.timedelta(hours=4),
        )
        LeaveOfAbsenceFactory(
            user=user,
            start=now().date() - dt.timedelta(days=14),
            end=now().date() - dt.timedelta(days=7),
            is_approved=True,
        )
        InactivityPingConfigFactory(days=3)

        # when
        tasks.check_inactivity_for_user(user_pk=user.pk)

        # then
        self.assertTrue(mock_send_inactivity_ping.apply_async.called)

    def test_should_ping_when_loa_not_approved_yet(self, mock_send_inactivity_ping):
        # given
        user = UserMainRequestorFactory()
        character = CharacterFactory(user=user)
        last_login = (now() - dt.timedelta(days=4)).replace(
            hour=12, minute=0, second=0, microsecond=0
        )
        CharacterOnlineStatusFactory(
            character=character,
            last_login=last_login,
            last_logout=last_login + dt.timedelta(hours=4),
        )
        LeaveOfAbsenceFactory(
            user=user,
            start=last_login,
            end=now().date() + dt.timedelta(days=7),
            is_approved=False,
        )
        InactivityPingConfigFactory(days=3)

        # when
        tasks.check_inactivity_for_user(user_pk=user.pk)

        # then
        self.assertTrue(mock_send_inactivity_ping.apply_async.called)

    def test_should_ping_when_loa_was_denied(self, mock_send_inactivity_ping):
        # given
        InactivityPingConfigFactory(days=3)
        last_login = now() - dt.timedelta(days=10)
        today = now().date()
        cases = [
            ("current", today + dt.timedelta(days=7)),
            ("recently ended", today - dt.timedelta(days=1)),
        ]
        for name, end in cases:
            with self.subTest(loa=name):
                mock_send_inactivity_ping.reset_mock()
                user = UserMainRequestorFactory()
                CharacterOnlineStatusFactory(
                    character=CharacterFactory(user=user),
                    last_login=last_login,
                    last_logout=last_login + dt.timedelta(hours=4),
                )
                LeaveOfAbsenceFactory(
                    user=user,
                    start=today - dt.timedelta(days=8),
                    end=end,
                    is_denied=True,
                )
                # when
                tasks.check_inactivity_for_user(user_pk=user.pk)
                # then
                self.assertTrue(mock_send_inactivity_ping.apply_async.called)

    def test_should_respect_time_frame_of_approved_loas(
        self, mock_send_inactivity_ping
    ):
        # given
        InactivityPingConfigFactory(days=3)
        last_login = now() - dt.timedelta(days=60)
        today = localdate()
        cases = [
            # name, start and end of each loa in days from today, ping expected
            ("starts tomorrow", [(1, 7)], True),
            ("first day", [(0, 7)], False),
            ("in the middle", [(-7, 7)], False),
            ("last day", [(-7, 0)], False),
            ("one day only", [(0, 0)], False),
            ("open end, starts tomorrow", [(1, None)], True),
            ("open end, first day", [(0, None)], False),
            ("open end, started earlier", [(-7, None)], False),
            ("first day of grace period", [(-14, -1)], False),
            ("last day of grace period", [(-14, -3)], False),
            ("grace period is over", [(-14, -4)], True),
            ("grace period of the latest loa", [(-14, -2), (-40, -30)], False),
            ("grace period before the next loa", [(-14, -2), (5, 7)], False),
            ("between two loas", [(-14, -4), (1, 7)], True),
        ]
        for name, loas, expected in cases:
            with self.subTest(name):
                mock_send_inactivity_ping.reset_mock()
                user = UserMainRequestorFactory()
                CharacterOnlineStatusFactory(
                    character=CharacterFactory(user=user),
                    last_login=last_login,
                    last_logout=last_login + dt.timedelta(hours=4),
                )
                for start, end in loas:
                    LeaveOfAbsenceFactory(
                        user=user,
                        start=today + dt.timedelta(days=start),
                        end=None if end is None else today + dt.timedelta(days=end),
                        is_approved=True,
                    )
                # when
                tasks.check_inactivity_for_user(user_pk=user.pk)
                # then
                self.assertEqual(mock_send_inactivity_ping.apply_async.called, expected)

    def test_should_apply_grace_period_per_policy(self, mock_send_inactivity_ping):
        # given
        short_policy = InactivityPingConfigFactory(days=3)
        InactivityPingConfigFactory(days=10)
        last_login = now() - dt.timedelta(days=60)
        user = UserMainRequestorFactory()
        CharacterOnlineStatusFactory(
            character=CharacterFactory(user=user),
            last_login=last_login,
            last_logout=last_login + dt.timedelta(hours=4),
        )
        LeaveOfAbsenceFactory(
            user=user,
            start=localdate() - dt.timedelta(days=14),
            end=localdate() - dt.timedelta(days=5),
            is_approved=True,
        )
        # when
        tasks.check_inactivity_for_user(user_pk=user.pk)
        # then
        config_pks = [
            call.kwargs["kwargs"]["config_pk"]
            for call in mock_send_inactivity_ping.apply_async.call_args_list
        ]
        self.assertEqual(config_pks, [short_policy.pk])


@patch(TASKS_PATH + ".send_inactivity_ping", spec=True)
class TestRemoveOutdatedPings(NoSocketsTestCase):
    @staticmethod
    def _create_user_with_last_login(days_ago: int):
        user = UserMainRequestorFactory()
        last_login = now() - dt.timedelta(days=days_ago)
        CharacterOnlineStatusFactory(
            character=CharacterFactory(user=user),
            last_login=last_login,
            last_logout=last_login + dt.timedelta(hours=4),
        )
        return user

    def test_should_keep_ping_while_user_is_inactive(self, _):
        # given
        user = self._create_user_with_last_login(days_ago=10)
        ping = InactivityPingFactory(user=user)
        # when
        tasks.check_inactivity_for_user(user_pk=user.pk)
        # then
        self.assertTrue(InactivityPing.objects.filter(pk=ping.pk).exists())

    def test_should_remove_ping_when_user_is_active_again(self, _):
        # given
        user = self._create_user_with_last_login(days_ago=1)
        InactivityPingFactory(user=user)
        other_ping = InactivityPingFactory()
        # when
        tasks.check_inactivity_for_user(user_pk=user.pk)
        # then
        self.assertEqual(InactivityPing.objects.get(), other_ping)

    def test_should_remove_ping_when_user_is_on_leave(self, _):
        # given
        user = self._create_user_with_last_login(days_ago=10)
        InactivityPingFactory(user=user)
        other_ping = InactivityPingFactory()
        LeaveOfAbsenceFactory(user=user, start=localdate(), end=None, is_approved=True)
        # when
        tasks.check_inactivity_for_user(user_pk=user.pk)
        # then
        self.assertEqual(InactivityPing.objects.get(), other_ping)

    def test_should_remove_ping_when_policy_no_longer_applies(self, _):
        # given
        user = self._create_user_with_last_login(days_ago=10)
        old_policy = InactivityPingConfigFactory(groups=[GroupFactory()])
        InactivityPingFactory(user=user, config=old_policy)
        current_ping = InactivityPingFactory(user=user)
        other_ping = InactivityPingFactory(config=old_policy)
        # when
        tasks.check_inactivity_for_user(user_pk=user.pk)
        # then
        self.assertCountEqual(InactivityPing.objects.all(), [current_ping, other_ping])

    def test_should_remove_ping_when_user_has_no_registered_characters(self, _):
        # given
        user = self._create_user_with_last_login(days_ago=10)
        current_ping = InactivityPingFactory(user=user)
        InactivityPingFactory()
        # when
        with patch(TASKS_PATH + ".check_inactivity_for_user", spec=True):
            tasks.check_inactivity()
        # then
        self.assertEqual(InactivityPing.objects.get(), current_ping)


@patch(TASKS_PATH + ".check_inactivity_for_user", spec=True)
class TestCheckInactivity(NoSocketsTestCase):
    def test_should_check_inactivity_for_registered_users_only(
        self, mock_check_inactivity_for_user
    ):
        # given
        InactivityPingConfigFactory()
        user = UserMainRequestorFactory()
        CharacterFactory(user=user)
        UserMainRequestorFactory()  # will not be checked

        # when
        tasks.check_inactivity()

        # then
        users_pks_checked = {
            obj[1]["kwargs"]["user_pk"]
            for obj in mock_check_inactivity_for_user.apply_async.call_args_list
        }
        self.assertSetEqual(users_pks_checked, {user.pk})

    def test_should_do_nothing_when_no_config(self, mock_check_inactivity_for_user):
        # given
        user = UserMainRequestorFactory()
        CharacterFactory(user=user)
        UserMainRequestorFactory()  # will not be checked

        # when
        tasks.check_inactivity()

        # then
        users_pks_checked = {
            obj[1]["kwargs"]["user_pk"]
            for obj in mock_check_inactivity_for_user.apply_async.call_args_list
        }
        self.assertSetEqual(users_pks_checked, set())


class FakeResponse:
    def __init__(self, status: int, headers: dict | None = None):
        self.status = int(status)
        self.reason = "Dummy reason"
        self.text = "Dummy text"
        if headers:
            self.headers = {str(key): str(value) for key, value in headers.items()}


@patch(TASKS_PATH + ".cache.lock", spec=True)
@patch(TASKS_PATH + ".discord.SyncWebhook.send", spec=True)
class TestSendMessageToWebhook(NoSocketsTestCase):
    def test_send_message(self, mock_send, mock_cache_lock):
        # given
        webhook = WebhookFactory()

        # when
        tasks.send_message_to_webhook(webhook.pk, "dummy")

        # then
        self.assertTrue(mock_send.called)

    def test_should_use_lock_that_expires(self, mock_send, mock_cache_lock):
        # given
        webhook = WebhookFactory()

        # when
        tasks.send_message_to_webhook(webhook.pk, "dummy")

        # then
        self.assertEqual(
            mock_cache_lock.call_args.kwargs.get("timeout"), tasks.LOCK_TIMEOUT
        )

    def test_retry_when_rate_limited(self, mock_send, mock_cache_lock):
        # given
        response = FakeResponse(
            status=HTTPStatus.TOO_MANY_REQUESTS,
            headers={"Retry-After": 99},
        )
        my_exception = discord.HTTPException(
            response=response, message="Test exception"
        )
        mock_send.side_effect = my_exception
        webhook = WebhookFactory()

        # when/then
        with self.assertRaises(CeleryRetry):
            tasks.send_message_to_webhook(webhook.pk, "dummy")

    def test_raise_error_when_other_http_error(self, mock_send, mock_cache_lock):
        # given
        response = FakeResponse(status=HTTPStatus.INTERNAL_SERVER_ERROR)
        my_exception = discord.HTTPException(
            response=response, message="Test exception"
        )
        mock_send.side_effect = my_exception
        webhook = WebhookFactory()

        # when/then
        with self.assertRaises(discord.HTTPException):
            tasks.send_message_to_webhook(webhook.pk, "dummy")


class TestModifiedSession(NoSocketsTestCase):
    @patch(TASKS_PATH + ".cache.lock")
    @patch(TASKS_PATH + ".requests.Session.send", spec=True)
    def test_should_send_messages_with_timeout(self, mock_send, _):
        # given
        mock_send.return_value = requests.Response()
        mock_send.return_value.status_code = HTTPStatus.NO_CONTENT
        webhook = WebhookFactory()

        # when
        tasks.send_message_to_webhook(webhook.pk, "dummy")

        # then
        self.assertEqual(mock_send.call_args.kwargs["timeout"], tasks.REQUEST_TIMEOUT)
