"""Forms for Inactivity."""

from typing import Any

from django import forms
from django.core.exceptions import ValidationError
from django.db.models import Q
from django.utils.timezone import localdate
from django.utils.translation import gettext_lazy as _

from inactivity.models import LeaveOfAbsence


class CreateRequestForm(forms.ModelForm):
    """A form for creating a new inactivity request."""

    def __init__(self, *args, **kwargs) -> None:
        """Take the requesting user as additional `user` argument."""
        self._user = kwargs.pop("user")
        super().__init__(*args, **kwargs)
        self.fields["notes"].required = True

    class Meta:
        model = LeaveOfAbsence
        fields = ["start", "end", "notes"]

    def clean(self):
        """Reject invalid time frames and overlaps with pending requests."""
        data = super().clean()
        start = data.get("start")
        end = data.get("end")
        today = localdate()

        if end and start and end < start:
            raise ValidationError({"end": _("End date must be after the start date.")})

        if start and start < today:
            raise ValidationError({"start": _("Start date can not be in the past.")})

        if start:
            pending = LeaveOfAbsence.objects.filter_pending().filter(user=self._user)
            overlapping = False
            if end:
                if pending.exclude(Q(end__lt=start) | Q(start__gt=end)).exists():
                    overlapping = True
            elif pending.exclude(end__lt=start).exists():
                overlapping = True

            if overlapping:
                raise ValidationError(
                    _(
                        "There already exists a pending request overlapping with "
                        "this time frame. "
                        "Please adjust the time frame or cancel the existing request."
                    )
                )

    def save(self, *args, **kwargs) -> Any:
        """Save the request for the current user."""
        self.instance.user = self._user  # add current user
        return super().save(*args, **kwargs)


class RejectRequestForm(forms.Form):
    """A form for rejecting an inactivity request."""

    request = forms.CharField(
        disabled=True,
        help_text="The leave of absence request to be rejected",
        required=False,
    )
    reason = forms.CharField(
        label="Reason",
        max_length=100,
        required=True,
        help_text="Reason for rejecting this request",
    )
