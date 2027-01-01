"""Dashboards resource — analytics dashboards and their widgets.

Note: dashboard routes require trailing slashes (the backend's URL config
does not add them via APPEND_SLASH for this app).
"""

from __future__ import annotations

from typing import Any, Dict, List

from cekura.resources._base import SyncResource, make_async


class Dashboards(SyncResource):
    # --- Dashboards ---

    def list(self, **params: Any) -> List[Dict[str, Any]]:
        return self._http.request("GET", "/dashboards/dashboards/", params=params)

    def get(self, id: int) -> Dict[str, Any]:
        return self._http.request("GET", "/dashboards/dashboards/{id}/", params={"id": id})

    def create(self, **data: Any) -> Dict[str, Any]:
        return self._http.request("POST", "/dashboards/dashboards/", json_body=data)

    def update(self, id: int, **data: Any) -> Dict[str, Any]:
        return self._http.request(
            "PATCH", "/dashboards/dashboards/{id}/", params={"id": id}, json_body=data
        )

    def delete(self, id: int) -> Dict[str, Any]:
        return self._http.request("DELETE", "/dashboards/dashboards/{id}/", params={"id": id})

    def duplicate(self, id: int, **data: Any) -> Dict[str, Any]:
        return self._http.request(
            "POST", "/dashboards/dashboards/{id}/duplicate/", params={"id": id}, json_body=data
        )

    def bulk_widgets(self, id: int, **data: Any) -> Dict[str, Any]:
        """Create multiple widgets on a dashboard in one call."""
        return self._http.request(
            "POST", "/dashboards/dashboards/{id}/bulk_widgets/", params={"id": id}, json_body=data
        )

    # --- Widgets ---

    def widgets_list(self, **params: Any) -> List[Dict[str, Any]]:
        return self._http.request("GET", "/dashboards/widgets/", params=params)

    def widgets_get(self, id: int) -> Dict[str, Any]:
        return self._http.request("GET", "/dashboards/widgets/{id}/", params={"id": id})

    def widgets_create(self, **data: Any) -> Dict[str, Any]:
        return self._http.request("POST", "/dashboards/widgets/", json_body=data)

    def widgets_update(self, id: int, **data: Any) -> Dict[str, Any]:
        return self._http.request(
            "PATCH", "/dashboards/widgets/{id}/", params={"id": id}, json_body=data
        )

    def widgets_delete(self, id: int) -> Dict[str, Any]:
        return self._http.request("DELETE", "/dashboards/widgets/{id}/", params={"id": id})

    def widget_data(self, id: int, **params: Any) -> Dict[str, Any]:
        """Fetch the rendered data for a widget."""
        return self._http.request(
            "GET", "/dashboards/widgets/{id}/data/", params={"id": id, **params}
        )

    def widgets_bulk_data(self, **data: Any) -> Dict[str, Any]:
        """Fetch rendered data for multiple widgets in one call."""
        return self._http.request("POST", "/dashboards/widgets/bulk_data/", json_body=data)

    def widgets_preview_data(self, **data: Any) -> Dict[str, Any]:
        """Preview widget data without persisting the widget."""
        return self._http.request("POST", "/dashboards/widgets/preview_data/", json_body=data)


AsyncDashboards = make_async(Dashboards)
