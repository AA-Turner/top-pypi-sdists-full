"""Scenarios (evaluators) resource — manage test scenarios and run evaluations."""

from __future__ import annotations

from typing import Any, Dict, List, Union

from cekura.resources._base import SyncResource, make_async, omit_none


class Scenarios(SyncResource):
    def list(self, **params: Any) -> List[Dict[str, Any]]:
        return self._http.request("GET", "/test_framework/v1/scenarios", params=params)

    def get(self, id: int) -> Dict[str, Any]:
        return self._http.request("GET", "/test_framework/v1/scenarios/{id}", params={"id": id})

    def create(self, **data: Any) -> Dict[str, Any]:
        return self._http.request("POST", "/test_framework/v1/scenarios", json_body=data)

    def update(self, id: int, **data: Any) -> Dict[str, Any]:
        return self._http.request(
            "PATCH", "/test_framework/v1/scenarios/{id}", params={"id": id}, json_body=data
        )

    def delete(self, id: int) -> Dict[str, Any]:
        return self._http.request("DELETE", "/test_framework/v1/scenarios/{id}", params={"id": id})

    # --- Run modes ---

    def run(self, **data: Any) -> Dict[str, Any]:
        """Run scenarios via outbound voice call."""
        return self._http.request(
            "POST", "/test_framework/v1/scenarios/run_scenarios", json_body=data
        )

    def run_text(self, **data: Any) -> Dict[str, Any]:
        """Run scenarios via text/chat mode."""
        return self._http.request(
            "POST", "/test_framework/v1/scenarios/run_scenarios_text", json_body=data
        )

    def run_email(self, **data: Any) -> Dict[str, Any]:
        """Run scenarios against an email agent."""
        return self._http.request(
            "POST", "/test_framework/v1/scenarios/run_scenarios_email", json_body=data
        )

    def run_websocket(self, **data: Any) -> Dict[str, Any]:
        """Run scenarios via a custom WebSocket connection."""
        return self._http.request(
            "POST", "/test_framework/v1/scenarios/run_scenarios_with_websockets", json_body=data
        )

    def run_pipecat(self, **data: Any) -> Dict[str, Any]:
        """Run scenarios via Pipecat WebRTC."""
        return self._http.request(
            "POST", "/test_framework/v1/scenarios/run_scenarios_pipecat", json_body=data
        )

    def run_pipecat_v2(self, **data: Any) -> Dict[str, Any]:
        """Run scenarios via Pipecat v2."""
        return self._http.request(
            "POST", "/test_framework/v1/scenarios-external/run_scenarios_pipecat_v2", json_body=data
        )

    def run_livekit(self, **data: Any) -> Dict[str, Any]:
        """Run scenarios via LiveKit."""
        return self._http.request(
            "POST", "/test_framework/v1/scenarios-external/run_scenarios_livekit", json_body=data
        )

    def run_livekit_v2(self, **data: Any) -> Dict[str, Any]:
        """Run scenarios via LiveKit v2."""
        return self._http.request(
            "POST", "/test_framework/v1/scenarios-external/run_scenarios_livekit_v2", json_body=data
        )

    def run_retell(self, **data: Any) -> Dict[str, Any]:
        """Run scenarios via Retell WebRTC."""
        return self._http.request(
            "POST", "/test_framework/v1/scenarios-external/run_scenarios_retell_webrtc",
            json_body=data,
        )

    def run_vapi(self, **data: Any) -> Dict[str, Any]:
        """Run scenarios via VAPI WebRTC."""
        return self._http.request(
            "POST", "/test_framework/v1/scenarios-external/run_scenarios_vapi_webrtc",
            json_body=data,
        )

    def run_elevenlabs(self, **data: Any) -> Dict[str, Any]:
        """Run scenarios via ElevenLabs."""
        return self._http.request(
            "POST", "/test_framework/v1/scenarios-external/run_scenarios_elevenlabs",
            json_body=data,
        )

    def run_sip(self, **data: Any) -> Dict[str, Any]:
        """Run scenarios via SIP trunk."""
        return self._http.request(
            "POST", "/test_framework/v1/scenarios-external/run_scenarios_sip", json_body=data
        )

    # --- JSON test-suite specs ---

    def run_json(
        self,
        spec: Dict[str, Any],
        agent_id: int = None,
        channel: str = None,
        name: str = None,
        dry_run: bool = False,
        **data: Any,
    ) -> Dict[str, Any]:
        """Run test cases straight from a JSON spec, without creating evaluators.

        The spec describes only *what* to test; the target is picked per request
        so one file runs unchanged against any agent or environment.

        Args:
            spec: the spec document (see :meth:`json_schema` for its shape).
            agent_id: agent to run against. Required unless the API key is
                scoped to a single agent.
            channel: 'voice' (default), 'text', or 'elevenlabs'.
            name: label for the result in the dashboard.
            dry_run: validate and price the spec without running or charging
                anything. Returns ``{'dry_run': True, 'valid': True, 'plan': ...}``.

        Test cases materialized from a spec are cleaned up automatically once no
        run needs them.
        """
        return self._http.request(
            "POST",
            "/test_framework/v1/scenarios/run_scenarios_json",
            params={"dry_run": "true"} if dry_run else None,
            json_body=omit_none(spec=spec, agent_id=agent_id, channel=channel, name=name, **data),
        )

    def json_schema(self, version: str = None) -> Dict[str, Any]:
        """Fetch the JSON Schema a spec posted to :meth:`run_json` must satisfy.

        Args:
            version: spec version to fetch. Defaults to the current version.
        """
        return self._http.request(
            "GET", "/test_framework/v1/scenarios/json_schema", params={"version": version}
        )

    # --- Generation ---

    def generate_bg(self, **data: Any) -> Dict[str, Any]:
        """AI-generate scenarios in the background."""
        return self._http.request(
            "POST", "/test_framework/v1/scenarios/generate-bg", json_body=data
        )

    def generate_progress(self, **params: Any) -> Dict[str, Any]:
        """Check progress of background scenario generation."""
        return self._http.request(
            "GET", "/test_framework/v1/scenarios/generate-progress", params=params
        )

    def create_from_transcript_bg(self, **data: Any) -> Dict[str, Any]:
        """Create a scenario from a transcript in the background."""
        return self._http.request(
            "POST", "/test_framework/v1/scenarios-external/create-from-transcript-bg",
            json_body=data,
        )

    def create_from_transcript_progress(self, **params: Any) -> Dict[str, Any]:
        """Check progress of a background create-from-transcript job."""
        return self._http.request(
            "GET", "/test_framework/v1/scenarios-external/create-from-transcript-progress",
            params=params,
        )

    def improve_instructions(self, **data: Any) -> Dict[str, Any]:
        """AI-improve scenario instructions."""
        return self._http.request(
            "POST", "/test_framework/v1/scenarios-external/improve_instructions", json_body=data
        )

    def generate_instructions(self, **data: Any) -> Dict[str, Any]:
        """AI-generate scenario instructions from a description."""
        return self._http.request(
            "POST", "/test_framework/v1/scenarios-external/generate-instructions", json_body=data
        )

    def instructions_progress(self, **params: Any) -> Dict[str, Any]:
        """Check progress of a background generate/improve-instructions job."""
        return self._http.request(
            "GET", "/test_framework/v1/scenarios-external/instructions-progress", params=params
        )

    def update_with_transcript(self, id: int, **data: Any) -> Dict[str, Any]:
        """Update a scenario from a new transcript."""
        return self._http.request(
            "POST", "/test_framework/v1/scenarios-external/{id}/update_scenario_with_transcript",
            params={"id": id}, json_body=data,
        )

    def scenario_agent(self, **data: Any) -> Dict[str, Any]:
        """Run the scenario agent to auto-build a scenario."""
        return self._http.request(
            "POST", "/test_framework/v1/scenarios-external/scenario-agent", json_body=data
        )

    def scenario_agent_progress(self, **params: Any) -> Dict[str, Any]:
        """Check progress of a background scenario agent job."""
        return self._http.request(
            "GET", "/test_framework/v1/scenarios-external/scenario-agent-progress", params=params
        )

    # --- Management ---

    def export(self, scenario_ids: List[int], agent_id: int = None,
               project_id: int = None, export_type: str = "csv") -> Any:
        """Export scenarios as CSV/Excel.

        Args:
            scenario_ids: list of scenario IDs (required)
            agent_id: filter by agent
            project_id: filter by project (required if agent_id not provided)
            export_type: 'csv' (default) or 'excel'
        """
        params: Dict[str, Any] = {
            "scenario_ids": ",".join(str(i) for i in scenario_ids),
            "export_type": export_type,
        }
        if agent_id:
            params["agent_id"] = agent_id
        if project_id:
            params["project_id"] = project_id
        return self._http.request(
            "GET", "/test_framework/v1/scenarios-external/export_scenarios", params=params
        )

    def duplicate(self, scenarios: Union[List[int], str], project: int,
                  copy_to_project: int, **data: Any) -> Dict[str, Any]:
        """Duplicate scenarios into a (possibly different) project.

        Args:
            scenarios: list of scenario IDs, 'all', or folder path
            project: source project ID
            copy_to_project: destination project ID
        """
        return self._http.request(
            "POST", "/test_framework/v1/scenarios-external/duplicate",
            json_body={"scenarios": scenarios, "project": project,
                       "copy_to_project": copy_to_project, **data},
        )

    def delete_bulk(self, **data: Any) -> Dict[str, Any]:
        """Delete multiple scenarios at once."""
        return self._http.request(
            "POST", "/test_framework/v1/scenarios-external/delete_scenarios", json_body=data
        )

    def get_tags(self, **params: Any) -> List[str]:
        """List all tags used across scenarios."""
        return self._http.request(
            "GET", "/test_framework/v1/scenarios-external/tags", params=params
        )

    def add_tags(self, **data: Any) -> Dict[str, Any]:
        """Add tags to one or more scenarios."""
        return self._http.request(
            "POST", "/test_framework/v1/scenarios-external/add_tags", json_body=data
        )

    def update_conditional_actions(self, id: int, **data: Any) -> Dict[str, Any]:
        """Update conditional actions for a scenario."""
        return self._http.request(
            "POST",
            "/test_framework/v1/scenarios-external/{id}/update_conditional_actions",
            params={"id": id}, json_body=data,
        )

    # --- Folder management ---

    def list_folders(self, **params: Any) -> List[Dict[str, Any]]:
        """List scenario folders."""
        return self._http.request(
            "GET", "/test_framework/v1/scenarios-external/folders", params=params
        )

    def create_folder(self, **data: Any) -> Dict[str, Any]:
        """Create a new scenario folder."""
        return self._http.request(
            "POST", "/test_framework/v1/scenarios/create_folder", json_body=data
        )

    def delete_folder(self, path: str, project_id: int) -> Dict[str, Any]:
        """Delete a scenario folder (and all its contents).

        Args:
            path: folder path to delete (e.g. 'Sales.Inbound')
            project_id: project the folder belongs to
        """
        return self._http.request(
            "POST", "/test_framework/v1/scenarios-external/delete_folder",
            json_body={"path": path, "project_id": project_id},
        )

    def move_folder(self, path: str, project_id: int, new_parent_path: str = None) -> Dict[str, Any]:
        """Move a folder to a new parent.

        Args:
            path: current folder path
            project_id: project the folder belongs to
            new_parent_path: new parent path, or None/empty to move to root
        """
        return self._http.request(
            "POST", "/test_framework/v1/scenarios-external/move_folder",
            json_body={"path": path, "project_id": project_id, "new_parent_path": new_parent_path},
        )

    def rename_folder(self, path: str, name: str, project_id: int) -> Dict[str, Any]:
        """Rename a scenario folder.

        Args:
            path: current folder path (e.g. 'Sales.Inbound')
            name: new folder name (just the leaf name, not a full path)
            project_id: project the folder belongs to
        """
        return self._http.request(
            "POST", "/test_framework/v1/scenarios-external/rename_folder",
            json_body={"path": path, "name": name, "project_id": project_id},
        )

    # --- Bulk update + Chirp run ---

    def bulk_update(self, **data: Any) -> Dict[str, Any]:
        """Bulk-update multiple scenarios in one call (advanced update)."""
        return self._http.request(
            "POST", "/test_framework/v1/scenarios/adv_update", json_body=data
        )

    def run_chirp(self, **data: Any) -> Dict[str, Any]:
        """Run scenarios using the Chirp provider."""
        return self._http.request(
            "POST", "/test_framework/v1/scenarios/run_scenarios_chirp", json_body=data
        )

    def run_agora(self, **data: Any) -> Dict[str, Any]:
        """Run scenarios using the Agora provider."""
        return self._http.request(
            "POST", "/test_framework/v1/scenarios-external/run_scenarios_agora", json_body=data
        )


AsyncScenarios = make_async(Scenarios)
