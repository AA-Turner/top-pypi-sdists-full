"""Slack resource — read connected Slack workspaces."""

from __future__ import annotations

from typing import Any, Dict, List

from cekura.resources._base import SyncResource, make_async


class Slack(SyncResource):
    def list_workspaces(self, **params: Any) -> List[Dict[str, Any]]:
        """List Slack workspaces connected to the organization."""
        return self._http.request("GET", "/slack/slack-workspaces/", params=params)


AsyncSlack = make_async(Slack)
