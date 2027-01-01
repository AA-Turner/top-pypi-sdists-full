"""Grow local consumers when the user increases admission capacity."""
import logging
import threading

from cosmosforge.server.queue import limits

_LOG = logging.getLogger(__name__)


def watch(worker):
    def refresh():
        while not worker.stop.wait(1):
            try:
                worker.grow(limits.policy()['pools']['docker']['global'])
            except Exception:
                _LOG.exception('Could not refresh local concurrency; retaining existing consumers')
    threading.Thread(target=refresh, daemon=True, name='cf-local-concurrency').start()
