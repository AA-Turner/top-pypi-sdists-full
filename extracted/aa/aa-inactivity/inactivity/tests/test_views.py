import datetime as dt
from http import HTTPStatus
from unittest.mock import patch

from django.test import RequestFactory
from django.urls import reverse
from django.utils.timezone import now

from app_utils.testing import NoSocketsTestCase, json_response_to_python

from inactivity.models import LeaveOfAbsence
from inactivity.tests.factories import (
    InactivityPingConfigFactory,
    InactivityPingFactory,
    LeaveOfAbsenceFactory,
    UserMainManagerFactory,
    UserMainRequestorFactory,
)
from inactivity.views import (
    create_loa_request,
    deny_loa_request,
    inactive_users,
    inactive_users_data,
    index,
    list_pending_loa_requests,
    list_processed_loa_requests,
    manage_requests,
    my_completed_requests_data,
    my_open_requests_data,
    my_requests,
)

MODULE_PATH = "inactivity.views"


class TestViewsAreWorking(NoSocketsTestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.factory = RequestFactory()

    def test_index(self):
        # given
        user = UserMainRequestorFactory()
        request = self.factory.get(reverse("inactivity:index"))
        request.user = user
        # when
        response = index(request)
        # then
        self.assertEqual(response.status_code, HTTPStatus.FOUND)
        self.assertEqual(response.url, reverse("inactivity:my_requests"))

    def test_my_request(self):
        # given
        user = UserMainRequestorFactory()
        request = self.factory.get(reverse("inactivity:my_requests"))
        request.user = user
        # when
        response = my_requests(request)
        # then
        self.assertEqual(response.status_code, HTTPStatus.OK)

    def test_managers_can_manage_requests(self):
        # given
        user = UserMainManagerFactory()
        request = self.factory.get(reverse("inactivity:manage_requests"))
        request.user = user
        # when
        response = manage_requests(request)
        # then
        self.assertEqual(response.status_code, HTTPStatus.OK)

    def test_normal_users_can_not_manage_requests(self):
        # given
        user = UserMainRequestorFactory()
        request = self.factory.get(reverse("inactivity:manage_requests"))
        request.user = user
        # when
        response = manage_requests(request)
        # then
        self.assertEqual(response.status_code, HTTPStatus.FOUND)

    def test_list_pending_loa_requests(self):
        # given
        user = UserMainManagerFactory()
        request = self.factory.get(reverse("inactivity:list_pending_loa_requests"))
        request.user = user
        LeaveOfAbsenceFactory(is_approved=True)
        LeaveOfAbsenceFactory(
            start=now() - dt.timedelta(days=2), end=now() - dt.timedelta(days=1)
        )
        unapproved_loa = LeaveOfAbsenceFactory(approver=None, end=None)
        # when
        response = list_pending_loa_requests(request)
        # then
        self.assertEqual(response.status_code, HTTPStatus.OK)
        data = json_response_to_python(response)
        pks = {row["pk"] for row in data["data"]}
        self.assertSetEqual(pks, {unapproved_loa.pk})

    def test_list_processed_loa_requests(self):
        # given
        LeaveOfAbsenceFactory()
        approved_loa = LeaveOfAbsenceFactory(is_approved=True)
        denied_loa = LeaveOfAbsenceFactory(is_denied=True, reason="Not now")
        expired_loa = LeaveOfAbsenceFactory(
            start=now() - dt.timedelta(days=5), end=now() - dt.timedelta(days=2)
        )
        request = self.factory.get(reverse("inactivity:list_processed_loa_requests"))
        request.user = UserMainManagerFactory()
        # when
        response = list_processed_loa_requests(request)
        # then
        self.assertEqual(response.status_code, HTTPStatus.OK)
        rows = {row["pk"]: row for row in json_response_to_python(response)["data"]}
        self.assertSetEqual(set(rows), {approved_loa.pk, denied_loa.pk, expired_loa.pk})
        self.assertIn("approved", rows[approved_loa.pk]["status_html"])
        self.assertIn("denied", rows[denied_loa.pk]["status_html"])
        self.assertIn("Not now", rows[denied_loa.pk]["status_html"])
        self.assertIn("expired", rows[expired_loa.pk]["status_html"])

    def test_my_open_requests_data(self):
        # given
        user = UserMainRequestorFactory()
        my_loa = LeaveOfAbsenceFactory(user=user)
        LeaveOfAbsenceFactory(user=user, is_approved=True)
        LeaveOfAbsenceFactory()
        request = self.factory.get(reverse("inactivity:my_open_requests_data"))
        request.user = user
        # when
        response = my_open_requests_data(request)
        # then
        self.assertEqual(response.status_code, HTTPStatus.OK)
        pks = {row["pk"] for row in json_response_to_python(response)["data"]}
        self.assertSetEqual(pks, {my_loa.pk})

    def test_my_completed_requests_data(self):
        # given
        user = UserMainRequestorFactory()
        LeaveOfAbsenceFactory(user=user)
        my_loa = LeaveOfAbsenceFactory(user=user, is_approved=True)
        my_expired_loa = LeaveOfAbsenceFactory(
            user=user,
            start=now() - dt.timedelta(days=5),
            end=now() - dt.timedelta(days=2),
        )
        LeaveOfAbsenceFactory(is_approved=True)
        request = self.factory.get(reverse("inactivity:my_completed_requests_data"))
        request.user = user
        # when
        response = my_completed_requests_data(request)
        # then
        self.assertEqual(response.status_code, HTTPStatus.OK)
        pks = {row["pk"] for row in json_response_to_python(response)["data"]}
        self.assertSetEqual(pks, {my_loa.pk, my_expired_loa.pk})

    def test_should_escape_user_content_in_loa_requests(self):
        # given
        user = UserMainRequestorFactory()
        character = user.profile.main_character
        character.corporation_name = "<b>corporation</b>"
        character.save()
        LeaveOfAbsenceFactory(user=user, notes="<script>alert(1)</script>")
        request = self.factory.get(reverse("inactivity:list_pending_loa_requests"))
        request.user = UserMainManagerFactory()
        # when
        response = list_pending_loa_requests(request)
        # then
        row = json_response_to_python(response)["data"][0]
        self.assertEqual(row["notes"], "&lt;script&gt;alert(1)&lt;/script&gt;")
        self.assertEqual(row["requestor_corporation"], "&lt;b&gt;corporation&lt;/b&gt;")

    def test_should_open_deny_page(self):
        # given
        user = UserMainManagerFactory()
        loa = LeaveOfAbsenceFactory(approver=None, end=None)
        request = self.factory.get(
            reverse("inactivity:deny_loa_request", args=[loa.pk])
        )
        request.user = user
        # when
        response = deny_loa_request(request, loa.pk)
        # then
        self.assertEqual(response.status_code, HTTPStatus.OK)

    def test_inactive_users(self):
        # given
        InactivityPingFactory()
        user = UserMainManagerFactory()
        request = self.factory.get(reverse("inactivity:inactive_users"))
        request.user = user
        # when
        response = inactive_users(request)
        # then
        self.assertEqual(response.status_code, HTTPStatus.OK)

    def test_inactive_users_data(self):
        # given
        user = UserMainManagerFactory()
        request = self.factory.get(reverse("inactivity:inactive_users_data"))
        request.user = user
        ping = InactivityPingFactory()
        # when
        response = inactive_users_data(request)
        # then
        self.assertEqual(response.status_code, HTTPStatus.OK)
        data = json_response_to_python(response)
        pks = {row["pk"] for row in data["data"]}
        self.assertSetEqual(pks, {ping.pk})

    def test_normal_users_can_not_see_inactive_users(self):
        # given
        self.client.force_login(UserMainRequestorFactory())
        for view in ["inactivity:inactive_users", "inactivity:inactive_users_data"]:
            with self.subTest(view=view):
                # when
                response = self.client.get(reverse(view))
                # then
                self.assertEqual(response.status_code, HTTPStatus.FOUND)

    def test_should_escape_names_in_inactive_users_data(self):
        # given
        user = UserMainRequestorFactory()
        character = user.profile.main_character
        character.corporation_name = "<b>corporation</b>"
        character.save()
        config = InactivityPingConfigFactory(name="<b>policy</b>")
        InactivityPingFactory(user=user, config=config)
        request = self.factory.get(reverse("inactivity:inactive_users_data"))
        request.user = UserMainManagerFactory()
        # when
        response = inactive_users_data(request)
        # then
        row = json_response_to_python(response)["data"][0]
        self.assertEqual(row["policy"], "&lt;b&gt;policy&lt;/b&gt;")
        self.assertEqual(row["corporation_name"], "&lt;b&gt;corporation&lt;/b&gt;")


@patch(MODULE_PATH + ".messages")
class TestCreateLoa(NoSocketsTestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.factory = RequestFactory()

    def test_should_show_empty_form(self, mock_messages):
        # given
        user = UserMainRequestorFactory()
        request = self.factory.get(reverse("inactivity:create_loa_request"))
        request.user = user
        # when
        response = create_loa_request(request)
        # then
        self.assertEqual(response.status_code, HTTPStatus.OK)

    def test_should_create_new_request(self, mock_messages):
        # given
        user = UserMainRequestorFactory()
        request = self.factory.post(
            reverse("inactivity:create_loa_request"),
            data={"start": now().date() + dt.timedelta(days=1), "notes": "dummy"},
        )
        request.user = user
        # when
        response = create_loa_request(request)
        # then
        self.assertEqual(response.status_code, HTTPStatus.FOUND)
        self.assertTrue(mock_messages.info.called)

    def test_should_report_form_errors(self, mock_messages):
        # given
        user = UserMainRequestorFactory()
        request = self.factory.post(
            reverse("inactivity:create_loa_request"),
            data={"start": now().date() - dt.timedelta(days=1)},
        )
        request.user = user
        # when
        response = create_loa_request(request)
        # then
        self.assertEqual(response.status_code, HTTPStatus.OK)
        self.assertFalse(mock_messages.info.called)


class TestChangingRequestsRequiresPost(NoSocketsTestCase):
    def test_should_not_approve_request_on_get(self):
        # given
        loa = LeaveOfAbsenceFactory()
        self.client.force_login(UserMainManagerFactory())
        # when
        response = self.client.get(
            reverse("inactivity:approve_loa_request", args=[loa.pk])
        )
        # then
        self.assertEqual(response.status_code, HTTPStatus.METHOD_NOT_ALLOWED)
        loa.refresh_from_db()
        self.assertIsNone(loa.approver)

    def test_should_not_cancel_request_on_get(self):
        # given
        loa = LeaveOfAbsenceFactory()
        self.client.force_login(loa.user)
        # when
        response = self.client.get(
            reverse("inactivity:cancel_loa_request", args=[loa.pk])
        )
        # then
        self.assertEqual(response.status_code, HTTPStatus.METHOD_NOT_ALLOWED)
        self.assertTrue(LeaveOfAbsence.objects.filter(pk=loa.pk).exists())

    def test_should_render_buttons_as_forms_with_csrf_token(self):
        # given
        user = UserMainManagerFactory()
        loa = LeaveOfAbsenceFactory(user=user)
        self.client.force_login(user)
        cases = [
            ("inactivity:my_open_requests_data", "inactivity:cancel_loa_request"),
            ("inactivity:list_pending_loa_requests", "inactivity:approve_loa_request"),
        ]
        for data_view, action_view in cases:
            with self.subTest(action=action_view):
                # when
                response = self.client.get(reverse(data_view))
                # then
                actions = response.json()["data"][0]["actions"]
                url = reverse(action_view, args=[loa.pk])
                self.assertIn(f'<form method="post" action="{url}"', actions)
                self.assertIn('name="csrfmiddlewaretoken"', actions)


class TestPageHeaders(NoSocketsTestCase):
    def test_should_show_title_and_open_requests_on_all_pages(self):
        # given
        user = UserMainManagerFactory()
        loa = LeaveOfAbsenceFactory(approver=None, end=None)
        self.client.force_login(user)
        cases = [
            (reverse("inactivity:my_requests"), "My Requests"),
            (reverse("inactivity:manage_requests"), "Manage Requests"),
            (reverse("inactivity:inactive_users"), "Inactive Users"),
            (reverse("inactivity:create_loa_request"), "Create Request"),
            (reverse("inactivity:deny_loa_request", args=[loa.pk]), "Deny Request"),
        ]
        for url, title in cases:
            with self.subTest(title=title):
                # when
                response = self.client.get(url)
                # then
                self.assertContains(response, f"<title>{title} - Leave of Absence")
                self.assertContains(response, "aa-page-header", count=1)
                self.assertEqual(response.context["unapproved_count"], 1)
