"""Raindrop evals with Python execution and pytest."""

from .agents import AgentContext, DefinedEvalAgent, EvalParameterError, define_agent
from .client import (
    EvalAPIError,
    EvalClient,
)
from .datasets import (
    list_evaluators,
    publish_eval_suite,
    read_dataset,
    read_evaluator,
)
from .definitions import (
    define_eval_set,
    define_eval_suite,
    define_evaluator_program,
    define_local_evaluator,
    define_local_grader,
    is_eval_suite_definition,
    is_published_eval_suite,
)
from .models import (
    AgentEndpoint,
    BooleanThreshold,
    BooleanVerdict,
    Counts,
    Dataset,
    DatasetColumn,
    DatasetRow,
    Destination,
    Eval,
    EvalProgram,
    EvalSuite,
    Evaluator,
    LocalEvaluator,
    LocalEvaluatorContext,
    NumberVerdict,
    PreferenceVerdict,
    NumericThreshold,
    ReplayMessage,
    ReferenceOutput,
    RepetitionSettings,
    RepetitionSummary,
    ReplayRow,
    RowResult,
    ScoreVerdict,
    Selection,
    SuiteResult,
    SuiteRunVerdict,
    SuiteRunVerdictCheck,
    SuiteRunVerdictComparison,
    SuiteVerdictCriteria,
    VerdictAssessment,
)
from .runner import (
    EvalSuiteRunSession,
    create_eval_suite_run,
    evaluate_eval_run,
    grade_eval_run,
    read_eval_run,
    read_eval_set_run,
    run_eval_suite,
)

from .server import EvalHandler, create_eval_handler
from .portable import (
    PortableEvalLimits,
    PortableEvaluator,
    PortableJudgeRequest,
    evaluate_portable_evaluator,
    evaluate_portable_grader,
    import_portable_evaluator,
    load_eval_set_snapshot,
    load_eval_snapshot,
    pull_eval,
    pull_eval_set,
    verify_portable_eval_artifact,
)
from .trace_tools import (
    project_workshop_trace,
    format_trace,
    trace_output,
    trace_tool_calls,
    trace_tools,
    validate_trace,
)


# Preserve type identity for existing imports, isinstance checks and saved definitions.
EvalSet = EvalSuite
EvalSetResult = SuiteResult
EvalSetRunSession = EvalSuiteRunSession
EvalSetRunVerdict = SuiteRunVerdict
EvalSetRunVerdictCheck = SuiteRunVerdictCheck
EvalSetRunVerdictComparison = SuiteRunVerdictComparison
EvalSetVerdictCriteria = SuiteVerdictCriteria
Grader = Evaluator
GraderProgram = EvalProgram
LocalGrader = LocalEvaluator
LocalGraderContext = LocalEvaluatorContext
PortableGrader = PortableEvaluator
PortableGraderLimits = PortableEvalLimits
Scenario = ReplayRow
ScenarioResult = RowResult

create_eval_set_run = create_eval_suite_run
define_grader_program = define_evaluator_program
import_portable_grader = import_portable_evaluator
is_eval_set_definition = is_eval_suite_definition
is_published_eval_set = is_published_eval_suite
list_graders = list_evaluators
publish_eval_set = publish_eval_suite
read_grader = read_evaluator
run_eval_set = run_eval_suite
verify_portable_grader_artifact = verify_portable_eval_artifact


__all__ = [
    "Eval",
    "EvalSet",
    "EvalSetResult",
    "EvalSetRunSession",
    "EvalSetRunVerdict",
    "EvalSetRunVerdictCheck",
    "EvalSetRunVerdictComparison",
    "EvalSetVerdictCriteria",
    "Grader",
    "GraderProgram",
    "LocalGrader",
    "LocalGraderContext",
    "PortableGrader",
    "PortableGraderLimits",
    "Scenario",
    "ScenarioResult",
    "create_eval_set_run",
    "define_eval_set",
    "define_grader_program",
    "define_local_grader",
    "evaluate_portable_grader",
    "grade_eval_run",
    "import_portable_grader",
    "is_eval_set_definition",
    "is_published_eval_set",
    "list_graders",
    "load_eval_set_snapshot",
    "publish_eval_set",
    "pull_eval_set",
    "read_eval_set_run",
    "read_grader",
    "run_eval_set",
    "verify_portable_grader_artifact",
    "AgentContext",
    "DefinedEvalAgent",
    "EvalParameterError",
    "define_agent",
    "EvalAPIError",
    "EvalClient",
    "list_evaluators",
    "publish_eval_suite",
    "read_dataset",
    "read_evaluator",
    "define_eval_suite",
    "define_evaluator_program",
    "define_local_evaluator",
    "is_eval_suite_definition",
    "is_published_eval_suite",
    "AgentEndpoint",
    "BooleanThreshold",
    "BooleanVerdict",
    "Counts",
    "Dataset",
    "DatasetColumn",
    "DatasetRow",
    "Destination",
    "EvalProgram",
    "EvalSuite",
    "Evaluator",
    "LocalEvaluator",
    "LocalEvaluatorContext",
    "NumberVerdict",
    "PreferenceVerdict",
    "NumericThreshold",
    "ReplayMessage",
    "ReferenceOutput",
    "RepetitionSettings",
    "RepetitionSummary",
    "ReplayRow",
    "RowResult",
    "ScoreVerdict",
    "Selection",
    "SuiteResult",
    "SuiteRunVerdict",
    "SuiteRunVerdictCheck",
    "SuiteRunVerdictComparison",
    "SuiteVerdictCriteria",
    "VerdictAssessment",
    "EvalSuiteRunSession",
    "create_eval_suite_run",
    "evaluate_eval_run",
    "read_eval_run",
    "run_eval_suite",
    "EvalHandler",
    "create_eval_handler",
    "PortableEvalLimits",
    "PortableEvaluator",
    "PortableJudgeRequest",
    "evaluate_portable_evaluator",
    "import_portable_evaluator",
    "load_eval_snapshot",
    "pull_eval",
    "verify_portable_eval_artifact",
    "project_workshop_trace",
    "format_trace",
    "trace_output",
    "trace_tool_calls",
    "trace_tools",
    "validate_trace",
]
