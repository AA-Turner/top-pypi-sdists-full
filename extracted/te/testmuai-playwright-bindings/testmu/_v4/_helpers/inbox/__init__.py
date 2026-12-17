"""Test Inbox: the email code every host shares (exports, auteur, browser-agent, v16-runner).

- ``session``: a run's addresses and claims, and the service's email shape.
- ``document``: one email as the page every host shows.
- ``rule``: the recorded rule that selects an email again.
- ``wait``: waiting for the rule to match.
- ``client``: the inbox service's HTTP API.
- ``opener``: opening the email page.
- ``provider`` and ``block``: the ``email_page`` block that generated code runs.

browser-agent imports ``document``, ``rule``, ``session`` and ``wait`` from here, so the page
and the rule are the same in authoring, replay and every export.
"""
