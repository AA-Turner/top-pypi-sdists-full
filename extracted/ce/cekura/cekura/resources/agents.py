"""Agents resource — manage AI voice agent configurations.

Core agent management targets the v2 API (``/test_framework/v2/aiagents``),
matching the surface exposed to MCP/agent clients. Per-tool mock management
(``tools``/``tool``/``mcp``) has no v2 equivalent yet and remains on v1.
"""

from __future__ import annotations

from typing import Any, Dict, List

from cekura.resources._base import SyncResource, make_async

_V2 = "/test_framework/v2/aiagents"


class Agents(SyncResource):
    def list(self, **params: Any) -> List[Dict[str, Any]]:
        return self._http.request("GET", _V2 + "/", params=params)

    def short_list(self, **params: Any) -> List[Dict[str, Any]]:
        """Lightweight agent list (id/name) for pickers."""
        return self._http.request("GET", _V2 + "/short_list/", params=params)

    def get(self, id: int) -> Dict[str, Any]:
        return self._http.request("GET", _V2 + "/{id}/", params={"id": id})

    def create(self, **data: Any) -> Dict[str, Any]:
        return self._http.request("POST", _V2 + "/", json_body=data)

    def update(self, id: int, **data: Any) -> Dict[str, Any]:
        """Partial update (PATCH). Use replace() for a full PUT."""
        return self._http.request(
            "PATCH", _V2 + "/{id}/", params={"id": id}, json_body=data
        )

    def replace(self, id: int, **data: Any) -> Dict[str, Any]:
        """Full update of an agent (PUT). Use update() for partial PATCH."""
        return self._http.request(
            "PUT", _V2 + "/{id}/", params={"id": id}, json_body=data
        )

    def delete(self, id: int) -> Dict[str, Any]:
        return self._http.request("DELETE", _V2 + "/{id}/", params={"id": id})

    def duplicate(self, id: int, **data: Any) -> Dict[str, Any]:
        return self._http.request(
            "POST", _V2 + "/{id}/duplicate/", params={"id": id}, json_body=data
        )

    # --- Auto-fetch (import agent config from a provider) ---

    def auto_fetch(self, id: int, **data: Any) -> Dict[str, Any]:
        """Queue an auto-fetch of the agent's configuration from its provider."""
        return self._http.request(
            "POST", _V2 + "/{id}/auto-fetch/", params={"id": id}, json_body=data
        )

    def auto_fetch_progress(self, id: int, **params: Any) -> Dict[str, Any]:
        """Check progress of a background auto-fetch job."""
        return self._http.request(
            "GET", _V2 + "/{id}/auto-fetch-progress/", params={"id": id, **params}
        )

    # --- Knowledge base ---

    def get_knowledge_base(self, id: int) -> Dict[str, Any]:
        """Retrieve the knowledge base metadata for an agent."""
        return self._http.request(
            "GET", _V2 + "/{id}/knowledge_base/", params={"id": id}
        )

    def upload_knowledge_base(self, id: int, **data: Any) -> Dict[str, Any]:
        """Upload knowledge base files for an agent (base64-encoded content)."""
        return self._http.request(
            "POST", _V2 + "/{id}/upload_knowledge_base/", params={"id": id}, json_body=data
        )

    def delete_knowledge_base(self, id: int) -> Dict[str, Any]:
        """Remove the knowledge base from an agent."""
        return self._http.request(
            "DELETE", _V2 + "/{id}/delete_knowledge_base/", params={"id": id}
        )

    # --- Personality management ---

    def get_personalities(self, id: int) -> List[Dict[str, Any]]:
        """List personalities enabled for an agent."""
        return self._http.request(
            "GET", _V2 + "/{id}/personalities/", params={"id": id}
        )

    def enable_personalities(self, id: int, **data: Any) -> Dict[str, Any]:
        """Enable one or more personalities for an agent."""
        return self._http.request(
            "POST", _V2 + "/{id}/enable_personalities/", params={"id": id}, json_body=data
        )

    def disable_personalities(self, id: int, **data: Any) -> Dict[str, Any]:
        """Disable one or more personalities for an agent."""
        return self._http.request(
            "POST", _V2 + "/{id}/disable_personalities/", params={"id": id}, json_body=data
        )

    # --- Version history ---

    def history(self, id: int, **params: Any) -> List[Dict[str, Any]]:
        """List the edit history for an agent."""
        return self._http.request(
            "GET", _V2 + "/{id}/history/", params={"id": id, **params}
        )

    def edit_history(self, id: int, **data: Any) -> Dict[str, Any]:
        """Edit a history entry's metadata (e.g. label a version)."""
        return self._http.request(
            "PATCH", _V2 + "/{id}/history/edit/", params={"id": id}, json_body=data
        )

    def restore(self, id: int, **data: Any) -> Dict[str, Any]:
        """Restore an agent to a previous version from its history."""
        return self._http.request(
            "POST", _V2 + "/{id}/restore/", params={"id": id}, json_body=data
        )

    # --- Run analytics ---

    def runs_overview(self, id: int, from_date: str, to_date: str = None, **params: Any) -> Dict[str, Any]:
        """Get a runs overview for a specific agent.

        Args:
            id: agent ID
            from_date: start date string (e.g. '2026-01-01') — required by API
            to_date: end date string (optional)
        """
        query = {"id": id, "from": from_date, **params}
        if to_date:
            query["to"] = to_date
        return self._http.request(
            "GET", _V2 + "/{id}/runs_overview/", params=query
        )

    def runs_overview_project(self, from_date: str, to_date: str = None, **params: Any) -> Dict[str, Any]:
        """Get a runs overview aggregated across a project.

        Args:
            from_date: start date string (e.g. '2026-01-01') — required by API
            to_date: end date string (optional)
        """
        query = {"from": from_date, **params}
        if to_date:
            query["to"] = to_date
        return self._http.request(
            "GET", _V2 + "/runs_overview_project/", params=query
        )

    # --- Mock tools CRUD (v1 — no v2 equivalent) ---

    def tools_list(self, agent_id: int, **params: Any) -> List[Dict[str, Any]]:
        """List mock tools configured on an agent."""
        return self._http.request(
            "GET", "/test_framework/v1/aiagents/{agent_id}/tools",
            params={"agent_id": agent_id, **params},
        )

    def tools_create(self, agent_id: int, **data: Any) -> Dict[str, Any]:
        """Create a mock tool on an agent."""
        return self._http.request(
            "POST", "/test_framework/v1/aiagents/{agent_id}/tools",
            params={"agent_id": agent_id}, json_body=data,
        )

    def tool_get(self, agent_id: int, tool_name: str) -> Dict[str, Any]:
        """Retrieve a single mock tool by name."""
        return self._http.request(
            "GET", "/test_framework/v1/aiagents/{agent_id}/tool/{tool_name}",
            params={"agent_id": agent_id, "tool_name": tool_name},
        )

    def tool_create(self, agent_id: int, tool_name: str, **data: Any) -> Dict[str, Any]:
        """Create or overwrite a specific mock tool by name."""
        return self._http.request(
            "POST", "/test_framework/v1/aiagents/{agent_id}/tool/{tool_name}",
            params={"agent_id": agent_id, "tool_name": tool_name}, json_body=data,
        )

    def tool_update(self, agent_id: int, tool_name: str, **data: Any) -> Dict[str, Any]:
        """Partial-update a mock tool."""
        return self._http.request(
            "PATCH", "/test_framework/v1/aiagents/{agent_id}/tool/{tool_name}",
            params={"agent_id": agent_id, "tool_name": tool_name}, json_body=data,
        )

    def tool_delete(self, agent_id: int, tool_name: str) -> Dict[str, Any]:
        """Delete a mock tool by name."""
        return self._http.request(
            "DELETE", "/test_framework/v1/aiagents/{agent_id}/tool/{tool_name}",
            params={"agent_id": agent_id, "tool_name": tool_name},
        )

    # --- MCP mock-call paths ---

    def mcp_create(self, agent_id: int, mock_index: int, **data: Any) -> Dict[str, Any]:
        """Create an MCP mock call path entry on an agent at a given mock_index."""
        return self._http.request(
            "POST", "/test_framework/v1/aiagents/{agent_id}/mcp/{mock_index}",
            params={"agent_id": agent_id, "mock_index": mock_index}, json_body=data,
        )


AsyncAgents = make_async(Agents)
