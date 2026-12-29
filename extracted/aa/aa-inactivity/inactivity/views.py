"""Views for Inactivity."""

import humanize

from django.contrib import messages
from django.contrib.auth.decorators import login_required, permission_required
from django.http import HttpRequest, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.template.loader import render_to_string
from django.urls import reverse
from django.utils.html import escape, format_html
from django.utils.translation import gettext_lazy as _
from django.views.decorators.http import require_POST

from allianceauth.notifications import notify

from inactivity.forms import CreateRequestForm, RejectRequestForm
from inactivity.helpers import user_for_display
from inactivity.models import (
    InactivityPing,
    InactivityPingConfig,
    LeaveOfAbsence,
    Webhook,
)
from inactivity.tasks import check_inactivity_for_user


@login_required
@permission_required("inactivity.basic_access")
def index(request: HttpRequest):
    """Render index page."""
    return redirect("inactivity:my_requests")


# ---- my requests -----


@login_required
@permission_required("inactivity.basic_access")
def my_requests(request: HttpRequest):
    """Render view showing "my requests" page for current user."""
    context = {"page_title": _("My Requests")}
    return render(request, "inactivity/my_requests.html", _add_common_context(context))


@login_required
@permission_required("inactivity.basic_access")
def my_open_requests_data(request: HttpRequest):
    """Render data view showing open loa requests for current user."""
    data = []
    for loa_request in (
        LeaveOfAbsence.objects.filter_pending()
        .filter(user=request.user)
        .select_related_for_display()
    ):
        row = _make_loa_row(loa_request)
        actions = _make_action_form_html(
            request,
            label=_("Cancel"),
            url=reverse("inactivity:cancel_loa_request", args=[loa_request.pk]),
            button_type="danger",
            tooltip="Cancel this request",
            icon="fa-solid fa-xmark",
        )
        row["actions"] = actions
        data.append(row)
    return JsonResponse({"data": data})


@login_required
@permission_required("inactivity.basic_access")
def my_completed_requests_data(request: HttpRequest) -> JsonResponse:
    """Render data view showing completed loa requests for current user."""
    data = []
    for loa_request in (
        LeaveOfAbsence.objects.filter_closed()
        .filter(user=request.user)
        .annotate_status()
        .select_related_for_display()
    ):
        row = _make_loa_row(loa_request)
        data.append(row)
    return JsonResponse({"data": data})


@login_required
@permission_required("inactivity.basic_access")
def create_loa_request(request: HttpRequest):
    """Render view to create a new loa request."""
    if request.method == "POST":
        form = CreateRequestForm(request.POST, user=request.user)
        if form.is_valid():
            loa: LeaveOfAbsence = form.save()
            messages.info(
                request,
                _("Your request has been submitted for review: %s") % loa,
            )
            message = _("New request: %s") % loa
            Webhook.objects.send_message_to_active_webhooks(
                loa, Webhook.NotificationType.LOA_NEW, message
            )
            return redirect("inactivity:index")

    else:
        form = CreateRequestForm(user=request.user)

    context = {"page_title": _("Create Request"), "form": form}
    return render(request, "inactivity/create_loa.html", _add_common_context(context))


@login_required
@permission_required("inactivity.basic_access")
@require_POST
def cancel_loa_request(request: HttpRequest, loa_request_pk: int):
    """Render view to cancel a loa request."""
    loa = get_object_or_404(LeaveOfAbsence, pk=loa_request_pk, user=request.user)
    if loa.approver:
        messages.warning(request, _("This request has already been processed."))
        return redirect("inactivity:index")

    loa.delete()
    messages.info(request, _("%s has been canceled.") % loa)
    return redirect("inactivity:index")


# ---- manage requests -----


@login_required
@permission_required("inactivity.manage_leave")
def manage_requests(request: HttpRequest):
    """Render view to manage loa requests."""
    context = {"page_title": _("Manage Requests")}
    return render(
        request, "inactivity/manage_requests.html", _add_common_context(context)
    )


@login_required
@permission_required("inactivity.manage_leave")
def list_pending_loa_requests(request: HttpRequest):
    """Render list view returning all pending loa requests."""
    data = []
    pending_requests = LeaveOfAbsence.objects.filter_pending()
    for loa_request in pending_requests.select_related_for_display():
        row = _make_loa_row(loa_request)
        actions = [
            _make_action_form_html(
                request,
                label="Approve",
                url=reverse("inactivity:approve_loa_request", args=[loa_request.pk]),
                button_type="success",
                tooltip=_("Approve this request"),
                icon="fa-solid fa-check",
            ),
            _make_action_link_html(
                label=_("Deny"),
                url=reverse("inactivity:deny_loa_request", args=[loa_request.pk]),
                button_type="danger",
                tooltip=_("Deny this request"),
                icon="fa-solid fa-xmark",
            ),
        ]
        row["actions"] = " ".join(actions)
        data.append(row)
    return JsonResponse({"data": data})


@login_required
@permission_required("inactivity.manage_leave")
def list_processed_loa_requests(request: HttpRequest) -> JsonResponse:
    """Render list view for processed loa requests."""
    data = []
    for loa_request in (
        LeaveOfAbsence.objects.filter_closed()
        .annotate_status()
        .select_related_for_display()
    ):
        row = _make_loa_row(loa_request)
        row["actions"] = ""
        data.append(row)
    return JsonResponse({"data": data})


@login_required
@permission_required("inactivity.manage_leave")
@require_POST
def approve_loa_request(request: HttpRequest, loa_request_pk: int):
    """Render view to approve a loa request."""
    loa: LeaveOfAbsence = get_object_or_404(LeaveOfAbsence, pk=loa_request_pk)
    if loa.approver:
        messages.warning(request, _("This request has already been processed."))
        return redirect("inactivity:manage_requests")

    loa.approver = request.user
    loa.reason = None
    loa.save()
    check_inactivity_for_user.delay(user_pk=loa.user.pk)
    messages.success(request, _("You have approved: %s") % loa)
    message = _("%(loa)s has been approved by %(approver_name)s") % {
        "loa": loa,
        "approver_name": loa.approver_name,
    }
    notify.success(loa.user, title="LOA approved", message=message)
    Webhook.objects.send_message_to_active_webhooks(
        loa, Webhook.NotificationType.LOA_APPROVED, message
    )
    return redirect("inactivity:manage_requests")


@login_required
@permission_required("inactivity.manage_leave")
def deny_loa_request(request: HttpRequest, loa_request_pk: int):
    """Render view to deny a loa request."""
    loa_request: LeaveOfAbsence = get_object_or_404(LeaveOfAbsence, pk=loa_request_pk)
    if loa_request.approver:
        messages.warning(request, _("This request has already been processed."))
        return redirect("inactivity:manage_requests")

    requestor = loa_request.user

    if request.method == "POST":
        form = RejectRequestForm(request.POST)
        if form.is_valid():
            loa_request.approver = request.user
            loa_request.reason = form.cleaned_data["reason"]
            loa_request.save()
            messages.info(request, _("%s has been denied") % loa_request)
            manager_display = user_for_display(loa_request.approver)
            message = _(
                "%(loa)s has been denied by %(manager)s. Reason: %(reason)s"
            ) % {
                "loa": loa_request,
                "manager": manager_display.name,
                "reason": loa_request.reason,
            }
            notify.danger(requestor, "LOA rejected", message)
            return redirect("inactivity:manage_requests")

    else:
        form = RejectRequestForm(initial={"request": str(loa_request)})

    context = {
        "page_title": _("Deny Request"),
        "form": form,
        "loa_request": loa_request,
    }
    return render(
        request, "inactivity/reject_request.html", _add_common_context(context)
    )


# ---- inactive users -----


@login_required
@permission_required("inactivity.manage_leave")
def inactive_users(request: HttpRequest):
    """Render view showing inactive users."""
    has_policies = InactivityPingConfig.objects.exists()
    context = {"page_title": _("Inactive Users"), "has_policies": has_policies}
    return render(
        request, "inactivity/inactive_users.html", _add_common_context(context)
    )


@login_required
@permission_required("inactivity.manage_leave")
def inactive_users_data(request: HttpRequest) -> JsonResponse:
    """Return response with data for rendering the inactive users dataTable."""
    data = []
    for obj in InactivityPing.objects.select_related(
        "config", "user__profile__main_character"
    ):
        obj: InactivityPing
        user_obj = user_for_display(obj.user)
        row = {
            "pk": obj.pk,
            "user_html": {"display": user_obj.html, "sort": user_obj.name},
            "last_login_at": {
                "display": (
                    humanize.naturaltime(obj.last_login_at)
                    if obj.last_login_at
                    else "?"
                ),
                "sort": obj.last_login_at.isoformat() if obj.last_login_at else None,
            },
            "policy": escape(obj.config.name),
            "notified_at": {
                "display": humanize.naturaltime(obj.timestamp),
                "sort": obj.timestamp.isoformat(),
            },
            "corporation_name": escape(
                user_obj.character.corporation_name if user_obj.character else ""
            ),
        }
        data.append(row)
    return JsonResponse({"data": data})


def _add_common_context(context: dict | None = None) -> dict:
    """Add common data to context used by all views."""
    context = context or {}
    new_context = {
        "app_title": "Leave of Absence",
        "unapproved_count": LeaveOfAbsence.objects.unapproved_count(),
        **context,
    }
    return new_context


def _make_loa_row(loa_request: LeaveOfAbsence) -> dict:
    """Return a leave request as row for DataTables.

    DataTables renders the values as HTML, so user content must be escaped.
    """
    requestor_display = user_for_display(loa_request.user)
    requestor_corporation_name = (
        requestor_display.character.corporation_name
        if requestor_display.character
        else ""
    )
    approver_display = (
        user_for_display(loa_request.approver) if loa_request.approver else None
    )
    duration = (
        humanize.naturaldelta(loa_request.end - loa_request.start)
        if loa_request.end
        else _("open end")
    )
    created_at_display = (
        humanize.naturaltime(loa_request.created_at) if loa_request.created_at else "?"
    )
    try:
        status = loa_request.status  # type: ignore
    except AttributeError:
        status_html = ""
    else:
        if status == LeaveOfAbsence.Status.DENIED:
            status_html = format_html(
                '<span class="text-danger text-underline-dotted" title="{}">{}</span>',
                f"Reason: {loa_request.reason}",
                status,
            )
        elif status == LeaveOfAbsence.Status.EXPIRED:
            status_html = format_html('<span class="text-secondary">{}</span>', status)
        else:
            status_html = format_html('<span class="text-success">{}</span>', status)

    return {
        "approver_html": approver_display.html if approver_display else "",
        "created_at": {
            "display": created_at_display,
            "sort": loa_request.created_at.isoformat()
            if loa_request.created_at
            else "",
        },
        "duration": duration,
        "end": loa_request.end_text,
        "notes": escape(loa_request.notes) if loa_request.notes else "-",
        "requestor_html": requestor_display.html,
        "requestor_corporation": escape(requestor_corporation_name),
        "pk": loa_request.pk,
        "start": loa_request.start,
        "status_html": status_html,
    }


def _make_action_link_html(
    *, label: str, url: str, button_type: str, tooltip: str, icon: str = ""
) -> str:
    """Make HTML for an action button that opens another page."""
    return render_to_string(
        "inactivity/partials/action_link.html",
        {
            "label": label,
            "url": url,
            "button_type": button_type,
            "tooltip": tooltip,
            "icon": icon,
        },
    )


def _make_action_form_html(
    request: HttpRequest,
    *,
    label: str,
    url: str,
    button_type: str,
    tooltip: str,
    icon: str = "",
) -> str:
    """Make HTML for an action button that changes data and therefore needs a POST."""
    return render_to_string(
        "inactivity/partials/action_form.html",
        {
            "label": label,
            "url": url,
            "button_type": button_type,
            "tooltip": tooltip,
            "icon": icon,
        },
        request=request,
    )
