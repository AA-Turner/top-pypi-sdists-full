__lazy_modules__ = ["django.contrib.auth.models", "django.http"]

import logging
from typing import TYPE_CHECKING

from django.contrib.auth.decorators import login_required
from django.shortcuts import render

from allianceauth.hooks import get_hooks

from .forms import FleetFormatterForm

if TYPE_CHECKING:
    from django.contrib.auth.models import User
    from django.http import HttpRequest, HttpResponse

logger = logging.getLogger(__name__)


@login_required
def services_view(request: "HttpRequest") -> "HttpResponse":
    logger.debug(f"services_view called by user {request.user}")
    context = {'service_ctrls': []}
    for fn in get_hooks('services_hook'):
        # Render hooked services controls
        svc = fn()
        if svc.show_service_ctrl(request.user):
            context['service_ctrls'].append(svc.render_services_ctrl(request))

    return render(request, 'services/services.html', context=context)


def superuser_test(user: "User") -> bool:
    return user.is_superuser
