import datetime as dt
from unittest.mock import patch

from django.test import TestCase, override_settings
from django.utils.timezone import now

from inactivity.forms import CreateRequestForm
from inactivity.tests.factories import LeaveOfAbsenceFactory, UserMainRequestorFactory


class TestForms(TestCase):
    def test_should_create_minimal_form(self):
        # given
        form_data = {"start": now() + dt.timedelta(days=1), "notes": "dummy"}
        user = UserMainRequestorFactory()
        # when
        form = CreateRequestForm(data=form_data, user=user)
        # then
        self.assertTrue(form.is_valid())

    def test_should_not_allow_empty_form(self):
        # given
        form_data = {}
        user = UserMainRequestorFactory()
        # when
        form = CreateRequestForm(data=form_data, user=user)
        # then
        self.assertFalse(form.is_valid())

    def test_should_not_allow_end_before_start(self):
        # given
        form_data = {
            "start": now() + dt.timedelta(days=3),
            "end": now() + dt.timedelta(days=1),
            "notes": "dummy",
        }
        user = UserMainRequestorFactory()
        # when
        form = CreateRequestForm(data=form_data, user=user)
        # then
        self.assertFalse(form.is_valid())

    def test_should_not_allow_start_date_in_the_past(self):
        # given
        user = UserMainRequestorFactory()
        form_data = {
            "start": now() - dt.timedelta(days=3),
            "end": now() + dt.timedelta(days=1),
            "notes": "dummy",
        }
        # when
        form = CreateRequestForm(data=form_data, user=user)
        # then
        self.assertFalse(form.is_valid())

    @override_settings(TIME_ZONE="America/New_York")
    def test_should_use_local_date_as_today(self):
        # given
        user = UserMainRequestorFactory()
        my_now = dt.datetime(2026, 1, 10, 1, tzinfo=dt.timezone.utc)  # Jan 9 locally
        cases = [(dt.date(2026, 1, 9), True), (dt.date(2026, 1, 8), False)]
        for start, expected in cases:
            with (
                self.subTest(start=start),
                patch("django.utils.timezone.now", return_value=my_now),
            ):
                # when
                form = CreateRequestForm({"start": start, "notes": "dummy"}, user=user)
                # then
                self.assertEqual(form.is_valid(), expected)


class TestFormsOverlapping(TestCase):
    def setUp(self) -> None:
        self.today = now().date()

    def _some_date(self, delta_days: int):
        return self.today + dt.timedelta(days=delta_days)

    def _create_form(self, start: int, end: int):
        return {
            "start": self._some_date(start),
            "end": self._some_date(end),
            "notes": "dummy",
        }

    def test_should_not_allow_inside_existing(self):
        # given
        loa_request = LeaveOfAbsenceFactory(
            start=self._some_date(1), end=self._some_date(7)
        )
        form_data = self._create_form(2, 3)
        # when
        form = CreateRequestForm(data=form_data, user=loa_request.user)
        # then
        self.assertFalse(form.is_valid())

    def test_should_not_allow_overlap_at_beginning(self):
        # given
        loa_request = LeaveOfAbsenceFactory(
            start=self._some_date(1), end=self._some_date(4)
        )
        form_data = self._create_form(3, 7)
        # when
        form = CreateRequestForm(data=form_data, user=loa_request.user)
        # then
        self.assertFalse(form.is_valid())

    def test_should_not_allow_overlap_at_end(self):
        # given
        loa_request = LeaveOfAbsenceFactory(
            start=self._some_date(3), end=self._some_date(7)
        )
        form_data = self._create_form(1, 4)
        # when
        form = CreateRequestForm(data=form_data, user=loa_request.user)
        # then
        self.assertFalse(form.is_valid())

    def test_should_not_allow_encompassing_existing(self):
        # given
        loa_request = LeaveOfAbsenceFactory(
            start=self._some_date(3), end=self._some_date(4)
        )
        form_data = self._create_form(1, 7)
        # when
        form = CreateRequestForm(data=form_data, user=loa_request.user)
        # then
        self.assertFalse(form.is_valid())

    def test_should_allow_existing_before(self):
        # given
        loa_request = LeaveOfAbsenceFactory(
            start=self._some_date(3), end=self._some_date(4)
        )
        form_data = self._create_form(5, 7)
        # when
        form = CreateRequestForm(data=form_data, user=loa_request.user)
        # then
        self.assertTrue(form.is_valid())

    def test_should_allow_existing_after(self):
        # given
        loa_request = LeaveOfAbsenceFactory(
            start=self._some_date(4), end=self._some_date(7)
        )
        form_data = self._create_form(1, 3)
        # when
        form = CreateRequestForm(data=form_data, user=loa_request.user)
        # then
        self.assertTrue(form.is_valid())

    def test_should_ignore_overlaps_from_other_users(self):
        # given
        current_user = UserMainRequestorFactory()
        LeaveOfAbsenceFactory(start=self._some_date(3), end=self._some_date(5))
        form_data = self._create_form(3, 7)
        # when
        form = CreateRequestForm(data=form_data, user=current_user)
        # then
        self.assertTrue(form.is_valid())

    def test_should_not_allow_sharing_a_day_with_pending_request(self):
        # given
        cases = [
            # name, existing start and end, new start and end, is valid
            ("same single day", (3, 3), (3, 3), False),
            ("single day, day before", (3, 3), (2, 2), True),
            ("single day, day after", (3, 3), (4, 4), True),
            ("single day is first day of existing", (3, 5), (3, 3), False),
            ("single day is last day of existing", (3, 5), (5, 5), False),
            ("starts on last day of existing", (3, 5), (5, 7), False),
            ("ends on first day of existing", (3, 5), (1, 3), False),
            ("new has open end, starts on last day", (3, 5), (5, None), False),
            ("new has open end, starts day after", (3, 5), (6, None), True),
            ("existing has open end, ends on first day", (3, None), (1, 3), False),
            ("existing has open end, ends day before", (3, None), (1, 2), True),
            ("both have open end", (3, None), (7, None), False),
        ]
        for name, existing, new, expected in cases:
            with self.subTest(name):
                loa_request = LeaveOfAbsenceFactory(
                    start=self._some_date(existing[0]),
                    end=None if existing[1] is None else self._some_date(existing[1]),
                )
                form_data = {"start": self._some_date(new[0]), "notes": "dummy"}
                if new[1] is not None:
                    form_data["end"] = self._some_date(new[1])
                # when
                form = CreateRequestForm(data=form_data, user=loa_request.user)
                # then
                self.assertEqual(form.is_valid(), expected)

    def test_should_ignore_processed_requests(self):
        for params in [{"is_approved": True}, {"is_denied": True}]:
            with self.subTest(params):
                # given
                loa_request = LeaveOfAbsenceFactory(
                    start=self._some_date(1), end=self._some_date(7), **params
                )
                form_data = self._create_form(2, 3)
                # when
                form = CreateRequestForm(data=form_data, user=loa_request.user)
                # then
                self.assertTrue(form.is_valid())
