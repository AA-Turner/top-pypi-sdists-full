"""Tasks for Inactivity."""

import datetime as dt
from http import HTTPStatus

import discord
import humanize
import requests
from celery import Task, shared_task

from django.contrib.auth.models import User
from django.core.cache import cache
from django.db.models import Max, Q, QuerySet
from django.utils.timezone import localdate, now
from django.utils.translation import gettext_lazy as _

from allianceauth.notifications import notify
from allianceauth.services.hooks import get_extension_logger
from allianceauth.services.tasks import QueueOnce
from memberaudit.models import Character

from inactivity.app_settings import (
    INACTIVITY_NOTIFY_USER,
    INACTIVITY_TASKS_DEFAULT_PRIORITY,
)
from inactivity.core import check_user_active
from inactivity.models import InactivityPing, InactivityPingConfig, Webhook

logger = get_extension_logger(__name__)

REQUEST_TIMEOUT = 30
"""Timeout in seconds for requests to a webhook."""

LOCK_TIMEOUT = 300
"""Time in seconds after which a webhook lock expires,
so that a dead worker can not block a webhook forever.
"""


class ModifiedSession(requests.Session):
    """Modified requests session for adding a timeout
    when sending message to a Webhook.
    """

    def request(self, *args, **kwargs) -> requests.Response:
        """Send a request with a timeout."""
        return super().request(*args, timeout=REQUEST_TIMEOUT, **kwargs)


@shared_task
def check_inactivity():
    """Check all users with registered Member Audit characters for inactivity.
    This is the main periodic task.
    """
    if not InactivityPingConfig.objects.exists():
        logger.warning("No inactivity config found. Nothing to do.")
        return

    registered_users = User.objects.filter(
        character_ownerships__character__memberaudit_character__isnull=False
    ).distinct()
    # Unregistered users are not checked below, so their pings would stay forever
    InactivityPing.objects.exclude(user__in=registered_users).delete()
    for user_pk in registered_users.values_list("pk", flat=True):
        check_inactivity_for_user.apply_async(
            kwargs={"user_pk": user_pk}, priority=INACTIVITY_TASKS_DEFAULT_PRIORITY
        )


@shared_task
def check_inactivity_for_user(user_pk: int):
    """Perform inactivity checks for given user."""
    user = User.objects.get(pk=user_pk)
    today = localdate()

    approved_loas = user.leave_of_absence_requests.filter_approved()
    has_active_loa = approved_loas.filter(
        Q(start__lte=today), Q(end=None) | Q(end__gte=today)
    ).exists()
    user_pings = InactivityPing.objects.filter(user=user)
    if has_active_loa:
        user_pings.delete()
        return

    last_loa = approved_loas.filter(end__lt=today).order_by("-end").first()
    characters = Character.objects.owned_by_user(user)
    has_status = characters.filter(online_status__isnull=False).exists()
    # A character without online status might be the one that was active,
    # but waiting is pointless when Member Audit can not update it
    with_token_error = Character.objects.filter(
        update_status_set__section=Character.UpdateSection.ONLINE_STATUS,
        update_status_set__has_token_error=True,
    )
    is_waiting_for_status = (
        characters.filter(online_status__isnull=True, is_disabled=False)
        .exclude(pk__in=with_token_error)
        .exists()
    )
    if not has_status and not is_waiting_for_status and characters.exists():
        logger.warning(
            "%s: Can not check inactivity, because Member Audit can not update "
            "the online status of any character",
            user,
        )

    configs = InactivityPingConfig.objects.relevant_for_user(user)
    user_pings.exclude(config__in=configs).delete()
    for config in configs:
        threshold_date = today - dt.timedelta(days=config.days)
        is_active = check_user_active(user=user, threshold_date=threshold_date)
        if is_active:
            user_pings.filter(config=config).delete()

        is_excused = last_loa and threshold_date <= last_loa.end
        was_pinged = user_pings.filter(config=config).exists()

        if (
            has_status
            and not is_waiting_for_status
            and not is_active
            and not was_pinged
            and not is_excused
        ):
            send_inactivity_ping.apply_async(
                kwargs={
                    "user_pk": user_pk,
                    "config_pk": config.pk,
                },
                priority=INACTIVITY_TASKS_DEFAULT_PRIORITY,
            )


@shared_task(base=QueueOnce)
def send_inactivity_ping(user_pk: int, config_pk: int):
    """Send an inactivity ping to webhooks."""
    # The ping may have been created after this task was queued
    if InactivityPing.objects.filter(user_id=user_pk, config_id=config_pk).exists():
        return

    user = User.objects.get(pk=user_pk)
    characters: QuerySet[Character] = Character.objects.owned_by_user(user)
    last_login_at = characters.aggregate(Max("online_status__last_login")).get(
        "online_status__last_login__max"
    )

    config = InactivityPingConfig.objects.get(pk=config_pk)
    if INACTIVITY_NOTIFY_USER:
        notify.danger(user, title="Inactivity notification", message=config.text)
    InactivityPing.objects.create(config=config, user=user, last_login_at=last_login_at)

    relevant_webhooks = Webhook.objects.filter(
        Q(ping_configs=config) | Q(ping_configs=None),
        Q(is_active=True),
    ).filter_notification_type(Webhook.NotificationType.INACTIVE_USER)
    if INACTIVITY_NOTIFY_USER:
        text = _(
            "**%(user_name)s** has been inactive for **%(duration)s** "
            "and has been notified according to **%(config_name)s** policy"
        )
    else:
        text = _(
            "**%(user_name)s** has been inactive for **%(duration)s** "
            "according to **%(config_name)s** policy. "
            "The user has not been notified."
        )
    for webhook in relevant_webhooks:
        if last_login_at:
            duration = humanize.naturaldelta(now() - last_login_at)
        else:
            duration = "?"
        message = text % {
            "user_name": _main_or_username(user),
            "duration": duration,
            "config_name": config.name,
        }
        send_message_to_webhook.apply_async(
            kwargs={"webhook_pk": webhook.pk, "content": message},
            priority=INACTIVITY_TASKS_DEFAULT_PRIORITY,
        )


def _main_or_username(user: User) -> str:
    """Return the name of the user's main character or the username if there is none."""
    try:
        return user.profile.main_character.character_name
    except AttributeError:
        return user.username


@shared_task(bind=True, autoretry_for=(requests.Timeout,), retry_backoff=True)
def send_message_to_webhook(self: Task, webhook_pk: int, content: str):
    """Send a message to the webhook"""
    webhook = Webhook.objects.get(pk=webhook_pk)
    logger.info("Sending message to webhook: %s", webhook)
    with ModifiedSession() as session:
        hook = discord.SyncWebhook.from_url(webhook.url, session=session)
        try:
            with cache.lock(
                f"inactivity-lock-webhook-{webhook.pk}", timeout=LOCK_TIMEOUT
            ):
                hook.send(content=content)
        except discord.HTTPException as exc:
            if exc.status == HTTPStatus.TOO_MANY_REQUESTS:
                try:
                    retry_after = int(exc.response.headers["Retry-After"])
                except KeyError:
                    retry_after = 60
                logger.error(
                    "%s: Rate limited. Trying again in %s seconds. Error: %s",
                    webhook,
                    retry_after,
                    exc.response.text,
                )
                raise self.retry(countdown=retry_after) from exc
            raise exc
