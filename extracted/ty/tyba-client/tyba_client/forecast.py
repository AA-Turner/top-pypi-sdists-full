from datetime import date, datetime, time, timedelta
from enum import Enum
from typing import List, Optional


class Product(str, Enum):
    DA = "da"
    RT_LMP = "rt_lmp"
    DA_ENERGY_GT_RT_ENERGY_PROBABILITY = "da_energy_gt_rt_energy_probability"
    RT_ENERGY_GT_DA_ENERGY_PROBABILITY = "rt_energy_gt_da_energy_probability"
    LOAD = "load"
    ECRS = "ecrs"
    NON_SPIN_RESERVES = "non_spin_reserves"
    RESERVES = "reserves"
    REGULATION = "regulation"
    REG_UP = "reg_up"
    REG_DOWN = "reg_down"
    IR_UP = "ir_up"
    IR_DOWN = "ir_down"
    RC_UP = "rc_up"
    RC_DOWN = "rc_down"
    RT_ECRS = "rt_ecrs"
    RT_NON_SPIN_RESERVES = "rt_non_spin_reserves"
    RT_RESERVES = "rt_reserves"
    RT_REG_UP = "rt_reg_up"
    RT_REG_DOWN = "rt_reg_down"

    def __str__(self) -> str:
        return self.value


# The server floors its vintage search at start_time - days_back_safety (5) and derives the ceiling
# from end_time, so the usable range is (5 - days_ago) days wide. At days_ago=5 that is zero-width and
# only an exact-microsecond vintage matches; beyond it the range inverts and matches nothing.
_MAX_DAYS_AGO = 4


def _operating_day_bounds(operating_date: date) -> tuple[datetime, datetime]:
    """Convert an operating date into the ``start_time``/``end_time`` pair that covers it.

    :param operating_date: The operating date, e.g. ``date(2023, 10, 10)``.
    :return: ``(start_time, end_time)``, naive datetimes that the API reads as wall-clock times in the
        object's local timezone: midnight on the operating date, and a minimal delta shy of midnight the
        following day. ``end_time`` stops short of the next midnight because ``most_recent`` treats it
        as inclusive, so a bare next-midnight would pull in the following day's first interval.
        Resolving locally also keeps the window right across DST transitions, where an operating day
        is 23 or 25 hours long.
    """
    start = datetime.combine(operating_date, time.min)
    end = start + timedelta(days=1) - timedelta.resolution
    return start, end


def _vintage_bounds(operating_date: date, as_of: datetime) -> tuple[int, time]:
    """Convert a vintage cutoff into the ``days_ago``/``before_time`` pair the vintaged endpoints expect.

    :param operating_date: The operating date, e.g. ``date(2023, 10, 10)``.
    :param as_of: The vintage cutoff as a naive datetime in the object's local timezone.
    :return: ``(days_ago, before_time)``. The collapse into a single ``as_of`` is only valid because the
        window is exactly one local day; the server applies the cutoff per forecast time, so it does not
        generalize to multi-day windows.
    """
    if as_of.tzinfo is not None:
        raise ValueError(
            "as_of must be a naive datetime in the object's local timezone, e.g. "
            "datetime(2023, 10, 9, 10, 0)"
        )
    if isinstance(operating_date, datetime):  # datetime subclasses date, so this type checks
        operating_date = operating_date.date()
    days_ago = (operating_date - as_of.date()).days
    if days_ago < 0:
        raise ValueError(
            f"as_of ({as_of.isoformat()}) is after operating_date ({operating_date.isoformat()}); "
            "a vintage cannot be later than the operating date"
        )
    if days_ago > _MAX_DAYS_AGO:
        raise ValueError(
            f"as_of ({as_of.isoformat()}) is {days_ago} days before operating_date "
            f"({operating_date.isoformat()}); the vintaged endpoints support at most {_MAX_DAYS_AGO} days"
        )
    return days_ago, as_of.time()


class Forecast(object):
    """-"""
    def __init__(self, client):
        self.client = client

    def get(self, route, params=None):
        response = self.client.get(f"forecasts/{route}", params=params)
        response.raise_for_status()
        return response.json()

    def most_recent(
        self,
        object_name: str,
        product: Product | str,
        start_time: datetime,
        end_time: datetime,
        forecast_type=None,
        predictions_per_hour=None,
        prediction_lead_time_mins=None,
        horizon_mins=None,
    ):
        """

        :param object_name:
        :param product:
        :param start_time:
        :param end_time:
        :param forecast_type:
        :param predictions_per_hour:
        :param prediction_lead_time_mins:
        :param horizon_mins:
        :return:
        """
        return self.get(
            "most_recent_forecast",
            params={
                "object_name": object_name,
                "product": product,
                "start_time": start_time,
                "end_time": end_time,
                "forecast_type": forecast_type,
                "predictions_per_hour": predictions_per_hour,
                "prediction_lead_time_mins": prediction_lead_time_mins,
                "horizon_mins": horizon_mins,
            },
        )

    def most_recent_by_operating_date(
        self,
        object_name: str,
        product: Product,
        operating_date: date,
    ):
        """Fetch the most recent forecasts covering a single operating date.

        A convenience wrapper around :meth:`most_recent` that turns the operating date into the
        ``start_time``/``end_time`` pair that endpoint expects.

        :param object_name:
        :param product:
        :param operating_date: The operating date, e.g. ``date(2023, 10, 10)``. The window fetched
            covers that whole local day: 24 hours normally, 23 or 25 across a DST transition.
        :return:
        """
        start_time, end_time = _operating_day_bounds(operating_date)
        return self.most_recent(
            object_name=object_name,
            product=product,
            start_time=start_time,
            end_time=end_time,
        )

    def most_recent_probabilistic(
        self,
        object_name: str,
        product: Product | str,
        start_time: datetime,
        end_time: datetime,
        quantiles: List[float],
        forecast_type=None,
        predictions_per_hour=None,
        prediction_lead_time_mins=None,
        horizon_mins=None,

    ):
        """

        :param object_name:
        :param product:
        :param start_time:
        :param end_time:
        :param quantiles:
        :param forecast_type:
        :param predictions_per_hour:
        :param prediction_lead_time_mins:
        :param horizon_mins:
        :return:
        """
        return self.get(
            "most_recent_probabilistic_forecast",
            params={
                "object_name": object_name,
                "product": product,
                "start_time": start_time,
                "end_time": end_time,
                "quantiles": quantiles,
                "forecast_type": forecast_type,
                "predictions_per_hour": predictions_per_hour,
                "prediction_lead_time_mins": prediction_lead_time_mins,
                "horizon_mins": horizon_mins,
            },
        )

    def vintaged(
        self,
        object_name: str,
        product: Product | str,
        start_time: datetime,
        end_time: datetime,
        days_ago: int,
        before_time: time,
        exact_vintage: bool = False,
        forecast_type=None,
        predictions_per_hour=None,
        prediction_lead_time_mins=None,
        horizon_mins=None,
    ):
        """

        :param object_name:
        :param product:
        :param start_time:
        :param end_time:
        :param days_ago:
        :param before_time:
        :param exact_vintage:
        :param forecast_type:
        :param predictions_per_hour:
        :param prediction_lead_time_mins:
        :param horizon_mins:
        :return:
        """
        return self.get(
            "vintaged_forecast",
            params={
                "object_name": object_name,
                "product": product,
                "start_time": start_time,
                "end_time": end_time,
                "days_ago": days_ago,
                "before_time": before_time,
                "exact_vintage": exact_vintage,
                "forecast_type": forecast_type,
                "predictions_per_hour": predictions_per_hour,
                "prediction_lead_time_mins": prediction_lead_time_mins,
                "horizon_mins": horizon_mins,
            },
        )

    def vintaged_by_operating_date(
        self,
        object_name: str,
        product: Product,
        operating_date: date,
        as_of: datetime,
    ):
        """Fetch the forecasts for a single operating date as they stood at a given point in time.

        A convenience wrapper around :meth:`vintaged` that turns the operating date into the
        ``start_time``/``end_time`` pair and the ``as_of`` timestamp into the ``days_ago``/``before_time``
        pair that endpoint expects.

        :param object_name:
        :param product:
        :param operating_date: The operating date, e.g. ``date(2023, 10, 10)``. The window fetched
            covers that whole local day: 24 hours normally, 23 or 25 across a DST transition.
        :param as_of: The vintage cutoff, i.e. the latest moment a forecast could have been made and still
            be returned, as a naive datetime in the object's local timezone. It is split into ``days_ago``
            (whole local days before the operating date) and ``before_time`` (its local time of day). Must
            not be later than the operating date.
        :return:
        """
        start_time, end_time = _operating_day_bounds(operating_date)
        days_ago, before_time = _vintage_bounds(operating_date, as_of)
        return self.vintaged(
            object_name=object_name,
            product=product,
            start_time=start_time,
            end_time=end_time,
            days_ago=days_ago,
            before_time=before_time,
        )

    def vintaged_probabilistic(
        self,
        object_name: str,
        product: Product | str,
        start_time: datetime,
        end_time: datetime,
        quantiles: List[float],
        days_ago: int,
        before_time: time,
        exact_vintage: bool = False,
        forecast_type=None,
        predictions_per_hour=None,
        prediction_lead_time_mins=None,
        horizon_mins=None,
    ):
        """

        :param object_name:
        :param product:
        :param start_time:
        :param end_time:
        :param quantiles:
        :param days_ago:
        :param before_time:
        :param exact_vintage:
        :param forecast_type:
        :param predictions_per_hour:
        :param prediction_lead_time_mins:
        :param horizon_mins:
        :return:
        """
        return self.get(
            "vintaged_probabilistic_forecast",
            params={
                "object_name": object_name,
                "product": product,
                "start_time": start_time,
                "end_time": end_time,
                "quantiles": quantiles,
                "days_ago": days_ago,
                "before_time": before_time,
                "exact_vintage": exact_vintage,
                "forecast_type": forecast_type,
                "predictions_per_hour": predictions_per_hour,
                "prediction_lead_time_mins": prediction_lead_time_mins,
                "horizon_mins": horizon_mins,
            },
        )

    def by_vintage(
        self,
        object_name: str,
        product: Product | str,
        vintage_start_time: datetime,
        vintage_end_time: datetime,
        forecast_type=None,
        predictions_per_hour=None,
        prediction_lead_time_mins=None,
        horizon_mins=None,
    ):
        """

        :param object_name:
        :param product:
        :param vintage_start_time:
        :param vintage_end_time:
        :param forecast_type:
        :param predictions_per_hour:
        :param prediction_lead_time_mins:
        :param horizon_mins:
        :return:
        """
        return self.get(
            "forecasts_by_vintage",
            params={
                "object_name": object_name,
                "product": product,
                "start_time": vintage_start_time,
                "end_time": vintage_end_time,
                "forecast_type": forecast_type,
                "predictions_per_hour": predictions_per_hour,
                "prediction_lead_time_mins": prediction_lead_time_mins,
                "horizon_mins": horizon_mins,
            },
        )

    def by_vintage_probabilistic(
        self,
        object_name: str,
        product: Product | str,
        quantiles: List[float],
        vintage_start_time: datetime,
        vintage_end_time: datetime,
        forecast_type=None,
        predictions_per_hour=None,
        prediction_lead_time_mins=None,
        horizon_mins=None,
    ):
        """

        :param object_name:
        :param product:
        :param quantiles:
        :param vintage_start_time:
        :param vintage_end_time:
        :param forecast_type:
        :param predictions_per_hour:
        :param prediction_lead_time_mins:
        :param horizon_mins:
        :return:
        """
        return self.get(
            "probabilistic_forecasts_by_vintage",
            params={
                "object_name": object_name,
                "product": product,
                "quantiles": quantiles,
                "start_time": vintage_start_time,
                "end_time": vintage_end_time,
                "forecast_type": forecast_type,
                "predictions_per_hour": predictions_per_hour,
                "prediction_lead_time_mins": prediction_lead_time_mins,
                "horizon_mins": horizon_mins,
            },
        )

    def actuals(
        self, object_name: str, product: Product | str, start_time: datetime, end_time: datetime,
        predictions_per_hour: Optional[int] = None
    ):
        """

        :param object_name:
        :param product:
        :param start_time:
        :param end_time:
        :return:
        """
        return self.get(
            "actuals",
            params={
                "object_name": object_name,
                "product": product,
                "start_time": start_time,
                "end_time": end_time,
                "predictions_per_hour": predictions_per_hour,
            },
        )
