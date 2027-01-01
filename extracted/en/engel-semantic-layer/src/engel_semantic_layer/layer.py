from __future__ import annotations

from pathlib import Path

from .compiler import SemanticCompiler
from .loader import load_model
from .models import CompiledQuery, QueryRequest
from .schema_registry import ColumnRegistry


class SemanticLayer:
    def __init__(self, compiler: SemanticCompiler):
        self._compiler = compiler

    @property
    def reporting_timezone(self) -> str | None:
        return self._compiler.reporting_timezone

    @classmethod
    def from_path(
        cls,
        path: str | Path,
        *,
        strict_column_lint: bool = False,
        strict_relationships: bool = False,
        column_registry: ColumnRegistry | None = None,
        target_project: str = "demo-project-123456",
        target_schema: str = "analytics_prod",
        target_table: str = "fct_targets_monthly",
    ) -> "SemanticLayer":
        model = load_model(path)
        return cls(
            SemanticCompiler(
                modules=model.modules,
                cross_module_metrics=model.cross_module_metrics,
                source_files=model.files,
                reporting_timezone=model.reporting_timezone,
                strict_column_lint=strict_column_lint,
                strict_relationships=strict_relationships,
                column_registry=column_registry,
                target_project=target_project,
                target_schema=target_schema,
                target_table=target_table,
            )
        )

    def compile_sql(self, metric_id: str, request: QueryRequest) -> str:
        return self.compile(metric_id, request).sql

    def compile(self, metric_id: str, request: QueryRequest) -> CompiledQuery:
        return self._compiler.compile_metric(metric_id=metric_id, request=request)
