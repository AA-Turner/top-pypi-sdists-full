from http import HTTPStatus
from unittest.mock import patch

from django.contrib.auth.models import User
from django.urls import reverse

from app_utils.testdata_factories import GroupFactory
from app_utils.testing import NoSocketsTestCase

from inactivity.models import InactivityPingConfig
from inactivity.tests.factories import InactivityPingConfigFactory


@patch("inactivity.admin.check_inactivity", spec=True)
class TestInactivityPingConfigAdmin(NoSocketsTestCase):
    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()
        cls.superuser = User.objects.create_superuser("admin")

    def setUp(self):
        self.client.force_login(self.superuser)

    def _save_policy(self, config: InactivityPingConfig, **changes):
        """Submit the change form of a policy with the given changes."""
        data = {"name": config.name, "days": config.days, "text": config.text}
        url = reverse("admin:inactivity_inactivitypingconfig_change", args=[config.pk])
        with self.captureOnCommitCallbacks(execute=True):
            return self.client.post(url, data={**data, **changes})

    def test_should_check_users_when_policy_is_created(self, mock_check_inactivity):
        # given
        url = reverse("admin:inactivity_inactivitypingconfig_add")

        # when
        with self.captureOnCommitCallbacks(execute=True):
            response = self.client.post(
                url, data={"name": "Alpha", "days": 30, "text": "Hello"}
            )

        # then
        self.assertEqual(response.status_code, HTTPStatus.FOUND)
        self.assertTrue(InactivityPingConfig.objects.filter(name="Alpha").exists())
        mock_check_inactivity.delay.assert_called_once_with()

    def test_should_check_users_when_policy_applies_differently(
        self, mock_check_inactivity
    ):
        group = GroupFactory()
        for changes in ({"days": 99}, {"groups": [group.pk]}):
            with self.subTest(changes=changes):
                # given
                mock_check_inactivity.reset_mock()
                config = InactivityPingConfigFactory(text="Hello")

                # when
                response = self._save_policy(config, **changes)

                # then
                self.assertEqual(response.status_code, HTTPStatus.FOUND)
                mock_check_inactivity.delay.assert_called_once_with()

    def test_should_not_check_users_when_only_texts_change(self, mock_check_inactivity):
        # given
        config = InactivityPingConfigFactory(text="Hello")

        # when
        response = self._save_policy(config, name="Bravo", text="Goodbye")

        # then
        self.assertEqual(response.status_code, HTTPStatus.FOUND)
        config.refresh_from_db()
        self.assertEqual(config.name, "Bravo")
        self.assertFalse(mock_check_inactivity.delay.called)
