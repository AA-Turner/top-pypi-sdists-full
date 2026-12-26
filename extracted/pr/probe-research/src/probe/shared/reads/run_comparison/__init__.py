"""What really differs between runs: one comparison for `probe run compare` and the MCP's run view `compare`.
The MCP loads this without the CLI's packages, so printing it stays in cli/commands/runs/compare/."""

from .compared import ComparedRow, ComparedRun, RunsNotComparable
from .run_code import CodeComparison, RunCode
from .run_comparison import MAX_RUNS, RunComparison, compare_runs

__all__ = ["MAX_RUNS", "CodeComparison", "ComparedRow", "ComparedRun", "RunCode", "RunComparison", "RunsNotComparable",
           "compare_runs"]
