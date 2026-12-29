import datetime as dt
from http import HTTPStatus
from unittest.mock import MagicMock, patch

from django.test import override_settings
from django.utils.timezone import localdate, now

from app_utils.testdata_factories import GroupFactory
from app_utils.testing import NoSocketsTestCase
from memberaudit.tests.testdata.factories_2 import (
    CharacterFactory,
    CharacterOnlineStatusFactory,
)

from inactivity.models import InactivityPing, LeaveOfAbsence, Webhook
from inactivity.tasks import check_inactivity
from inactivity.tests.factories import (
    InactivityPingConfigFactory,
    InactivityPingFactory,
    LeaveOfAbsenceFactory,
    UserMainManagerFactory,
    UserMainRequestorFactory,
    WebhookFactory,
)

MODELS_PATH = "inactivity.models"
TASKS_PATH = "inactivity.tasks"
VIEWS_PATH = "inactivity.views"


@override_settings(CELERY_ALWAYS_EAGER=True, CELERY_EAGER_PROPAGATES_EXCEPTIONS=True)
@patch(TASKS_PATH + ".discord.SyncWebhook.send", spec=True)
@patch(VIEWS_PATH + ".messages", spec=True)
class TestFrontend(NoSocketsTestCase):
    def test_should_create_new_request_and_notify_when_matching_webhook(
        self, mock_messages, mock_send
    ):
        # given
        group = GroupFactory()
        config = InactivityPingConfigFactory(groups=[group])
        WebhookFactory(
            ping_configs=[config], notification_types=[Webhook.NotificationType.LOA_NEW]
        )
        user = UserMainRequestorFactory(groups=[group])
        self.client.force_login(user)
        start = now().date() + dt.timedelta(days=3)
        end = start + dt.timedelta(days=7)
        # when
        response = self.client.post(
            "/inactivity/loa_requests/create",
            data={"start": start, "end": end, "notes": "test"},
        )
        # then
        self.assertEqual(response.status_code, HTTPStatus.FOUND)
        self.assertEqual(response.url, "/inactivity/")
        obj = LeaveOfAbsence.objects.first()
        self.assertEqual(obj.user, user)
        self.assertEqual(obj.start, start)
        self.assertEqual(obj.end, end)
        self.assertEqual(obj.notes, "test")
        self.assertTrue(mock_messages.info.called)
        self.assertTrue(mock_send.called)

    def test_should_create_new_request_and_not_notify_when_no_matching_webhook(
        self, mock_messages, mock_send
    ):
        # given
        group = GroupFactory()
        config = InactivityPingConfigFactory(groups=[group])
        WebhookFactory(
            ping_configs=[config],
            notification_types=[Webhook.NotificationType.LOA_APPROVED],
        )
        user = UserMainRequestorFactory()
        self.client.force_login(user)
        start = now().date() + dt.timedelta(days=3)
        # when
        self.client.post(
            "/inactivity/loa_requests/create", data={"start": start, "notes": "test"}
        )
        # then
        self.assertTrue(LeaveOfAbsence.objects.filter(user=user, start=start).exists())
        self.assertTrue(mock_messages.info.called)
        self.assertFalse(mock_send.called)

    def test_should_escape_mentions_in_webhook_messages(self, mock_messages, mock_send):
        # given
        WebhookFactory()
        self.client.force_login(UserMainRequestorFactory())
        start = now().date() + dt.timedelta(days=3)
        # when
        self.client.post(
            "/inactivity/loa_requests/create",
            data={"start": start, "notes": "@everyone"},
        )
        # then
        content = mock_send.call_args.kwargs["content"]
        self.assertIn("everyone", content)
        self.assertNotIn("@everyone", content)

    def test_should_approve_request_and_notify(self, mock_messages, mock_send):
        # given
        WebhookFactory()
        loa = LeaveOfAbsenceFactory()
        user = UserMainManagerFactory()
        self.client.force_login(user)
        # when
        response = self.client.post(f"/inactivity/loa_requests/{loa.pk}/approve")
        # then
        self.assertEqual(response.status_code, HTTPStatus.FOUND)
        self.assertEqual(response.url, "/inactivity/manage_requests")
        loa.refresh_from_db()
        self.assertEqual(loa.approver, user)
        self.assertTrue(mock_messages.success.called)
        self.assertTrue(mock_send)

    def test_should_remove_user_from_inactive_users_when_leave_is_approved(
        self, mock_messages, mock_send
    ):
        # given
        loa = LeaveOfAbsenceFactory(
            start=localdate(), end=localdate() + dt.timedelta(days=7)
        )
        InactivityPingFactory(user=loa.user)
        other_ping = InactivityPingFactory()
        self.client.force_login(UserMainManagerFactory())
        # when
        self.client.post(f"/inactivity/loa_requests/{loa.pk}/approve")
        # then
        self.assertEqual(InactivityPing.objects.get(), other_ping)

    def test_should_cancel_request(self, mock_messages, mock_send):
        # given
        loa = LeaveOfAbsenceFactory()
        self.client.force_login(loa.user)
        # when
        response = self.client.post(f"/inactivity/loa_requests/{loa.pk}/cancel")
        # then
        self.assertEqual(response.status_code, HTTPStatus.FOUND)
        self.assertEqual(response.url, "/inactivity/")
        self.assertFalse(LeaveOfAbsence.objects.filter(pk=loa.pk).exists())
        self.assertTrue(mock_messages.info.called)

    def test_should_not_cancel_processed_request(self, mock_messages, mock_send):
        # given
        loa = LeaveOfAbsenceFactory(is_approved=True)
        self.client.force_login(loa.user)
        # when
        response = self.client.post(f"/inactivity/loa_requests/{loa.pk}/cancel")
        # then
        self.assertEqual(response.status_code, HTTPStatus.FOUND)
        self.assertEqual(response.url, "/inactivity/")
        self.assertTrue(LeaveOfAbsence.objects.filter(pk=loa.pk).exists())
        self.assertTrue(mock_messages.warning.called)

    def test_manager_can_reject_a_request(self, mock_messages, mock_send):
        # given
        WebhookFactory()
        loa = LeaveOfAbsenceFactory()
        manager = UserMainManagerFactory()
        self.client.force_login(manager)
        # when
        response = self.client.post(
            f"/inactivity/loa_requests/{loa.pk}/reject",
            data={"reason": "do not like you much"},
        )
        # then
        loa.refresh_from_db()
        self.assertEqual(loa.approver, manager)
        self.assertTrue(loa.reason)
        self.assertEqual(response.status_code, HTTPStatus.FOUND)
        self.assertEqual(response.url, "/inactivity/manage_requests")

    def test_should_not_approve_processed_request(self, mock_messages, mock_send):
        # given
        WebhookFactory()
        loa = LeaveOfAbsenceFactory(is_denied=True, reason="Not now")
        self.client.force_login(UserMainManagerFactory())
        # when
        response = self.client.post(f"/inactivity/loa_requests/{loa.pk}/approve")
        # then
        self.assertEqual(response.url, "/inactivity/manage_requests")
        approver = loa.approver
        loa.refresh_from_db()
        self.assertEqual(loa.approver, approver)
        self.assertEqual(loa.reason, "Not now")
        self.assertTrue(mock_messages.warning.called)
        self.assertFalse(mock_send.called)

    def test_should_not_deny_processed_request(self, mock_messages, mock_send):
        # given
        loa = LeaveOfAbsenceFactory(is_approved=True)
        self.client.force_login(UserMainManagerFactory())
        # when
        response = self.client.post(
            f"/inactivity/loa_requests/{loa.pk}/reject", data={"reason": "Not now"}
        )
        # then
        self.assertEqual(response.url, "/inactivity/manage_requests")
        approver = loa.approver
        loa.refresh_from_db()
        self.assertEqual(loa.approver, approver)
        self.assertIsNone(loa.reason)
        self.assertTrue(mock_messages.warning.called)

    def test_should_clear_old_reason_when_approving(self, mock_messages, mock_send):
        # given
        loa = LeaveOfAbsenceFactory(approver=None, reason="Not now")
        self.client.force_login(UserMainManagerFactory())
        # when
        self.client.post(f"/inactivity/loa_requests/{loa.pk}/approve")
        # then
        loa.refresh_from_db()
        self.assertIsNone(loa.reason)


@override_settings(CELERY_ALWAYS_EAGER=True, CELERY_EAGER_PROPAGATES_EXCEPTIONS=True)
@patch(TASKS_PATH + ".discord.SyncWebhook.send", spec=True)
@patch(TASKS_PATH + ".notify.danger", spec=True)
class TestTasksEnd2End(NoSocketsTestCase):
    def test_check_inactivity_e2e(
        self, mock_notify_user: MagicMock, mock_send: MagicMock
    ):
        # given
        user = UserMainRequestorFactory()
        character = CharacterFactory(user=user)
        last_login = now() - dt.timedelta(days=5)
        CharacterOnlineStatusFactory(
            character=character,
            last_login=last_login,
            last_logout=last_login + dt.timedelta(hours=4),
        )
        InactivityPingConfigFactory(days=3)
        WebhookFactory()
        mock_notify_user.reset_mock()
        mock_send.reset_mock()

        # when
        check_inactivity.delay()

        # then
        self.assertTrue(mock_notify_user.called)
        self.assertTrue(mock_send.called)

    def test_check_inactivity_e2e_when_no_login(
        self, mock_notify_user: MagicMock, mock_send: MagicMock
    ):
        """Reproduces issue #7"""
        # given
        user = UserMainRequestorFactory()
        character = CharacterFactory(user=user)
        CharacterOnlineStatusFactory(
            character=character,
            last_login=None,
            last_logout=now() - dt.timedelta(days=5),
        )
        InactivityPingConfigFactory(days=3)
        WebhookFactory()
        mock_notify_user.reset_mock()
        mock_send.reset_mock()

        # when
        check_inactivity.delay()

        # then
        self.assertTrue(mock_notify_user.called)
        self.assertTrue(mock_send.called)
