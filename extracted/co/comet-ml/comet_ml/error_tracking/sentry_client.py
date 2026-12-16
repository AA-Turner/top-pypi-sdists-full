# -*- coding: utf-8 -*-
# *******************************************************
#   ____                     _               _
#  / ___|___  _ __ ___   ___| |_   _ __ ___ | |
# | |   / _ \| '_ ` _ \ / _ \ __| | '_ ` _ \| |
# | |__| (_) | | | | | |  __/ |_ _| | | | | | |
#  \____\___/|_| |_| |_|\___|\__(_)_| |_| |_|_|
#
#  Sign up for free at https://www.comet.com
#  Copyright (C) 2015-2026 Comet ML INC
#  This source code is licensed under the MIT license.
# *******************************************************
from typing import Any, Optional

import sentry_sdk


def get_active_client() -> Optional[Any]:
    """
    Returns the Sentry client if Sentry is initialized, otherwise None.

    sentry-sdk 3.x removed sentry_sdk.Hub and get_client() only exists since
    2.0, so both are supported while setup.py allows sentry-sdk>=1.1.0.
    """
    get_client = getattr(sentry_sdk, "get_client", None)
    if get_client is None:
        # sentry-sdk 1.x
        return sentry_sdk.Hub.current.client

    client = get_client()
    if not client.is_active():
        return None

    return client
