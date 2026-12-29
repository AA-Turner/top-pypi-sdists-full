import datetime as dt
from unittest.mock import patch

from django.utils.timezone import localdate

from app_utils.testdata_factories import GroupFactory
from app_utils.testing import NoSocketsTestCase

from inactivity.models import InactivityPingConfig, LeaveOfAbsence, Webhook
from inactivity.tests.factories import (
    InactivityPingConfigFactory,
    LeaveOfAbsenceFactory,
    UserMainRequestorFactory,
    WebhookFactory,
)

MODELS_PATH = "inactivity.models"


class TestLeaveOfAbsenceManager(NoSocketsTestCase):
    def test_should_ping_for_inactive_user(self):
        # given
        LeaveOfAbsenceFactory(is_approved=True)
        LeaveOfAbsenceFactory()
        # when
        self.assertEqual(LeaveOfAbsence.objects.unapproved_count(), 1)

    def test_should_annotate_status_correctly(self):
        # given
        pending = LeaveOfAbsenceFactory()
        approved = LeaveOfAbsenceFactory(is_approved=True)
        denied = LeaveOfAbsenceFactory(is_denied=True)
        # when
        result = {obj.pk: obj for obj in LeaveOfAbsence.objects.annotate_status()}
        # then
        self.assertEqual(result[pending.pk].status, LeaveOfAbsence.Status.PENDING)
        self.assertEqual(result[approved.pk].status, LeaveOfAbsence.Status.APPROVED)
        self.assertEqual(result[denied.pk].status, LeaveOfAbsence.Status.DENIED)

    def test_should_be_either_pending_or_closed(self):
        # given
        status = LeaveOfAbsence.Status
        cases = [
            # name, end in days from today, factory params, expected status
            ("open end", None, {}, status.PENDING),
            ("ends tomorrow", 1, {}, status.PENDING),
            ("last day", 0, {}, status.PENDING),
            ("ended yesterday", -1, {}, status.EXPIRED),
            ("approved, not over yet", 1, {"is_approved": True}, status.APPROVED),
            ("approved, open end", None, {"is_approved": True}, status.APPROVED),
            ("approved, is over", -1, {"is_approved": True}, status.APPROVED),
            ("denied, not over yet", 1, {"is_denied": True}, status.DENIED),
            ("denied, is over", -1, {"is_denied": True}, status.DENIED),
        ]
        for name, end, params, expected in cases:
            with self.subTest(name):
                obj = LeaveOfAbsenceFactory(
                    start=localdate() - dt.timedelta(days=7),
                    end=None if end is None else localdate() + dt.timedelta(days=end),
                    **params,
                )
                objects = LeaveOfAbsence.objects
                # when
                got = objects.annotate_status().get(pk=obj.pk).status
                is_pending = objects.filter_pending().filter(pk=obj.pk).exists()
                is_closed = objects.filter_closed().filter(pk=obj.pk).exists()
                # then
                self.assertEqual(got, expected)
                self.assertEqual(is_pending, expected == status.PENDING)
                self.assertEqual(is_closed, expected != status.PENDING)


class TestInactivityPingConfigManager(NoSocketsTestCase):
    def test_should_filter_relevant_for_user(self):
        # given
        config_1 = InactivityPingConfigFactory()
        group_1 = GroupFactory()
        config_2 = InactivityPingConfigFactory(groups=[group_1])
        group_2 = GroupFactory()
        InactivityPingConfigFactory(groups=[group_2])

        user = UserMainRequestorFactory(groups=[group_1])
        # when
        result = InactivityPingConfig.objects.relevant_for_user(user)
        # then
        result_pks = set(result.values_list("pk", flat=True))
        self.assertSetEqual(result_pks, {config_1.pk, config_2.pk})


class TestWebhookManager(NoSocketsTestCase):
    def test_should_filter_relevant_for_user(self):
        # given
        group_1 = GroupFactory()
        config_1 = InactivityPingConfigFactory(groups=[group_1])
        webhook = WebhookFactory(ping_configs=[config_1])
        group_2 = GroupFactory()
        config_2 = InactivityPingConfigFactory(groups=[group_2])
        WebhookFactory(ping_configs=[config_2])
        user = UserMainRequestorFactory(groups=[group_1])
        # when
        result = Webhook.objects.relevant_for_user(user)
        # then
        result_pks = set(result.values_list("pk", flat=True))
        self.assertSetEqual(result_pks, {webhook.pk})

    def test_should_return_each_relevant_webhook_once(self):
        # given
        user = UserMainRequestorFactory()
        match_1 = InactivityPingConfigFactory()
        match_2 = InactivityPingConfigFactory()
        other_1 = InactivityPingConfigFactory(groups=[GroupFactory()])
        other_2 = InactivityPingConfigFactory(groups=[GroupFactory()])
        cases = [
            # name, linked policies, webhook expected
            ("no policy", [], True),
            ("one matching", [match_1], True),
            ("several matching", [match_1, match_2], True),
            ("matching and not matching", [match_1, match_2, other_1], True),
            ("one not matching", [other_1], False),
            ("several not matching", [other_1, other_2], False),
        ]
        for name, policies, expected in cases:
            with self.subTest(name):
                webhook = WebhookFactory(ping_configs=policies)
                # when
                result = Webhook.objects.relevant_for_user(user)
                # then
                self.assertEqual(list(result).count(webhook), int(expected))

    def test_should_send_one_message_to_each_active_webhook(self):
        # given
        loa = LeaveOfAbsenceFactory()
        policies = [InactivityPingConfigFactory(), InactivityPingConfigFactory()]
        webhook_1 = WebhookFactory()
        webhook_2 = WebhookFactory(ping_configs=policies)
        WebhookFactory(is_active=False)
        WebhookFactory(notification_types=[Webhook.NotificationType.LOA_APPROVED])
        WebhookFactory(
            ping_configs=[InactivityPingConfigFactory(groups=[GroupFactory()])]
        )
        # when
        with patch(MODELS_PATH + ".Webhook.send_message", autospec=True) as mock_send:
            Webhook.objects.send_message_to_active_webhooks(
                loa, Webhook.NotificationType.LOA_NEW, "dummy"
            )
        # then
        webhooks = [call.args[0] for call in mock_send.call_args_list]
        self.assertCountEqual(webhooks, [webhook_1, webhook_2])


class TestWebhookQuerySet(NoSocketsTestCase):
    def test_should_filter_notification_type(self):
        hook_1 = WebhookFactory(
            notification_types=[Webhook.NotificationType.INACTIVE_USER],
        )
        hook_2 = WebhookFactory(
            notification_types=[
                Webhook.NotificationType.INACTIVE_USER,
                Webhook.NotificationType.LOA_APPROVED,
            ],
        )
        hook_3 = WebhookFactory(
            notification_types=[
                Webhook.NotificationType.LOA_APPROVED,
                Webhook.NotificationType.INACTIVE_USER,
            ],
        )
        WebhookFactory(
            notification_types=[
                Webhook.NotificationType.LOA_APPROVED,
                Webhook.NotificationType.LOA_NEW,
            ],
        )
        WebhookFactory(
            notification_types=[],
        )
        qs = Webhook.objects.filter_notification_type(
            Webhook.NotificationType.INACTIVE_USER
        )
        got = set(qs.values_list("pk", flat=True))
        want = {hook_1.pk, hook_2.pk, hook_3.pk}
        self.assertEqual(got, want)
