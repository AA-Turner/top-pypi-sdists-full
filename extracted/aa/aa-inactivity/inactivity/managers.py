"""Managers for Inactivity."""

from __future__ import annotations

import re
from typing import TYPE_CHECKING

from discord.utils import escape_mentions

from django.contrib.auth.models import User
from django.db import models
from django.db.models import Case, Q, Value, When
from django.utils.timezone import localdate

if TYPE_CHECKING:
    from inactivity.models import LeaveOfAbsence, Webhook


class LeaveOfAbsenceQuerySet(models.QuerySet):
    """Queryset for leave of absence requests."""

    def filter_pending(self):
        """Filter all pending requests."""
        return self.filter(Q(end=None) | Q(end__gte=localdate()), Q(approver=None))

    def filter_closed(self):
        """Filter all requests that were processed or have expired."""
        return self.filter(Q(approver__isnull=False) | Q(end__lt=localdate()))

    def filter_processed(self):
        """Filter all processed requests."""
        return self.filter(approver__isnull=False)

    def filter_approved(self):
        """Filter all approved requests."""
        return self.filter_processed().filter(reason__isnull=True)

    def annotate_status(self):
        """Add status annotations."""
        from .models import LeaveOfAbsence

        return self.annotate(
            status=Case(
                When(
                    approver__isnull=True,
                    end__lt=localdate(),
                    then=Value(LeaveOfAbsence.Status.EXPIRED),
                ),
                When(approver__isnull=True, then=Value(LeaveOfAbsence.Status.PENDING)),
                When(reason__isnull=False, then=Value(LeaveOfAbsence.Status.DENIED)),
                default=Value(LeaveOfAbsence.Status.APPROVED),
            )
        )

    def select_related_for_display(self):
        """Load the related objects needed for showing users with one query."""
        return self.select_related(
            "user__profile__main_character", "approver__profile__main_character"
        )


class LeaveOfAbsenceManagerBase(models.Manager):
    """Base manager for leave of absence requests."""

    def unapproved_count(self):
        """Count number of unapproved requests."""
        return self.filter_pending().count()


LeaveOfAbsenceManager = LeaveOfAbsenceManagerBase.from_queryset(LeaveOfAbsenceQuerySet)


class InactivityPingConfigQueryset(models.QuerySet):
    """Queryset for inactivity policies."""

    def relevant_for_user(self, user: User):
        """Return policies that are relevant for the given user."""
        pks = {config.pk for config in self.all() if config.is_applicable_to(user)}
        return self.filter(pk__in=pks)


class InactivityPingConfigManagerBase(models.Manager):
    """Base manager for inactivity policies."""


InactivityPingConfigManager = InactivityPingConfigManagerBase.from_queryset(
    InactivityPingConfigQueryset
)


class WebhookQueryset(models.QuerySet):
    """Queryset for webhooks."""

    def relevant_for_user(self, user: User):
        """Return webhooks that are relevant for the given user."""
        from inactivity.models import InactivityPingConfig

        configs = list(InactivityPingConfig.objects.relevant_for_user(user))
        return self.filter(
            Q(ping_configs__in=configs) | Q(ping_configs=None)
        ).distinct()

    def filter_notification_type(self, notif_type: Webhook.NotificationType):
        """Return Queryset with a filter for a notification type."""
        return self.filter(
            notification_types__regex=rf"(^|,){re.escape(notif_type)}(,|$)"
        )


class WebhookManagerBase(models.Manager):
    """Base manager for webhooks."""

    def send_message_to_active_webhooks(
        self, loa: LeaveOfAbsence, notif_type: Webhook.NotificationType, message: str
    ):
        """Send a message to all active webhooks."""
        webhooks = (
            self.relevant_for_user(loa.user)
            .filter(is_active=True)
            .filter_notification_type(notif_type)
        )
        # The message includes user input, which must not ping anyone
        safe_message = escape_mentions(message)
        for webhook in webhooks:
            webhook.send_message(safe_message)


WebhookManager = WebhookManagerBase.from_queryset(WebhookQueryset)
