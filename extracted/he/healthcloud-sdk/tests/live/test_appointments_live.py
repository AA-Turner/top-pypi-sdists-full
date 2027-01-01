import pytest


@pytest.mark.live
def test_owned_booking_cancellation(appointment):
    appointment.book()
    appointment.assert_state("scheduled")
    appointment.cancel()
    appointment.assert_state("cancelled")
    appointment.assert_available()
