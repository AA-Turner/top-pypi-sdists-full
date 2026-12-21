import ast
import types

from mistralai.workflows import activity, workflow
from mistralai.workflows.core._graph import (
    _activity_connectors_from_ast,
    _collect_connector_bindings,
    _connector_call_names,
    _depends_import_names,
    build_graph_dynamically,
    build_graph_statically,
)
from mistralai.workflows.core.definition.workflow_definition import get_workflow_definition
from mistralai.workflows.core.wire_format import AtlasWireFormat, FlatEdge, FlatNode


def test_static_analysis_reads_keyword_only_handler_param_type() -> None:
    source = """
from mistralai.workflows import workflow


@workflow.define
class StaticWorkflow:
    @workflow.entrypoint
    async def run(self) -> None:
        pass

    @workflow.signal(name="kw_signal")
    async def handle_signal(self, *, payload: str) -> None:
        pass
"""

    graphs = build_graph_statically(source, "/tmp/workflow.py", lambda path: None)

    assert graphs[0].signals[0].param_type == "str"


class _ConnectorSlot:
    def __init__(self, connector_name: str) -> None:
        self.connector_name = connector_name


def connector(name: str) -> _ConnectorSlot:
    return _ConnectorSlot(name)


BOUND_CONNECTOR = connector("bound_connector")


class Agent:
    pass


class Runner:
    pass


@workflow.define(name="dynamic_agent_connector_workflow")
class DynamicAgentConnectorWorkflow:
    @workflow.entrypoint
    async def run(self) -> None:
        await Runner.run(
            agent=Agent(
                name="connector-agent",
                connectors=[connector("inline_connector"), BOUND_CONNECTOR],
            ),
            inputs="hello",
        )


def test_dynamic_agent_connectors_ignore_non_connectors_inline_factory() -> None:
    """Bound ``ConnectorSlot`` instances are resolved by duck-typing, but an inline call to a
    ``connector`` factory that is not the connectors plugin (here a local stand-in) is not
    mistaken for one. The plugin suite covers the positive inline case with the real factory."""
    graph = build_graph_dynamically(DynamicAgentConnectorWorkflow)

    agent_nodes = [node for node in graph.nodes if node.type == "agent"]

    assert len(agent_nodes) == 1
    assert agent_nodes[0].connectors == ["bound_connector"]


@activity(name="captured_graph_activity")
async def _captured_graph_activity(value: str) -> str:
    return value


def _make_synthesized_workflow() -> type:
    activity_fn = _captured_graph_activity

    async def run(self: object, value: str) -> str:
        return await activity_fn(value)

    async def handle_signal(self: object, value: str) -> None:
        pass

    def read_status(self: object) -> str:
        return "ready"

    workflow_cls = type(
        "SynthesizedWorkflow",
        (),
        {
            "__module__": __name__,
            "run": workflow.entrypoint(run),
            "handle_signal": workflow.signal(name="synthetic_signal")(handle_signal),
            "read_status": workflow.query(name="synthetic_status")(read_status),
        },
    )
    return workflow.define(name="synthesized-workflow")(workflow_cls)


def test_dynamic_graph_supports_synthesized_workflow_classes() -> None:
    graph = build_graph_dynamically(_make_synthesized_workflow())

    assert {"workflow", "entrypoint", "output"}.issubset(node.type for node in graph.nodes)
    assert [node.name for node in graph.nodes if node.type == "activity"] == ["captured_graph_activity"]
    assert [signal.name for signal in graph.signals] == ["synthetic_signal"]
    assert [query.name for query in graph.queries] == ["synthetic_status"]


def test_static_connectors_ignore_same_named_third_party_factory() -> None:
    source = """
from mistralai.workflows import workflow
from mistralai.workflows.plugins.mistralai.connectors import connector, uses_connectors
from aiohttp_retry import connector as tp_connector

real = connector("real_connector")
fake = tp_connector("not_a_connector")


@workflow.define
@uses_connectors(real, fake)
class ConnectorWorkflow:
    @workflow.entrypoint
    async def run(self) -> None:
        pass
"""

    graph = build_graph_statically(source, "/tmp/workflow.py", lambda path: None)[0]

    assert graph.connectors == ["real_connector"]


def test_static_connectors_ignore_attribute_connector_calls() -> None:
    source = """
from mistralai.workflows import workflow
from mistralai.workflows.plugins.mistralai.connectors import connector, uses_connectors

real = connector("real_connector")
attr = some_obj.connector("attr_connector")


@workflow.define
@uses_connectors(real, attr)
class ConnectorWorkflow:
    @workflow.entrypoint
    async def run(self) -> None:
        pass
"""

    graph = build_graph_statically(source, "/tmp/workflow.py", lambda path: None)[0]

    assert graph.connectors == ["real_connector"]


def test_static_activity_connectors_handle_aliased_depends() -> None:
    source = """
from mistralai.workflows import Depends as D
from mistralai.workflows.plugins.mistralai.connectors import connector


async def my_activity(client=D(connector("aliased_dep_connector"))) -> None:
    ...
"""
    module_ast = ast.parse(source)
    fn_def = next(n for n in module_ast.body if isinstance(n, ast.AsyncFunctionDef))
    call_names = _connector_call_names(module_ast)
    depends_names = _depends_import_names(module_ast)
    bindings = _collect_connector_bindings(module_ast, call_names)

    assert _activity_connectors_from_ast(fn_def, bindings, call_names, depends_names) == ["aliased_dep_connector"]


def test_static_connectors_via_plugin_reexport_import() -> None:
    source = """
from mistralai.workflows import workflow
from mistralai.workflows.plugins.mistralai import connector, uses_connectors

slot = connector("reexported_connector")


@workflow.define
@uses_connectors(slot)
class ConnectorWorkflow:
    @workflow.entrypoint
    async def run(self) -> None:
        pass
"""

    graph = build_graph_statically(source, "/tmp/workflow.py", lambda path: None)[0]

    assert graph.connectors == ["reexported_connector"]


def test_static_connectors_resolve_slots_imported_from_other_module() -> None:
    workflow_src = """
from mistralai.workflows import workflow
from mistralai.workflows.plugins.mistralai import Agent, Runner, uses_connectors
from shared_slots import github_slot


@workflow.define
@uses_connectors(github_slot)
class ConnectorWorkflow:
    @workflow.entrypoint
    async def run(self) -> None:
        await Runner.run(agent=Agent(name="a", connectors=[github_slot]), inputs="hi")
"""
    shared_src = """
from mistralai.workflows.plugins.mistralai.connectors import connector

github_slot = connector("github_app")
"""

    def resolver(file_path: str) -> str | None:
        return shared_src if file_path.endswith("shared_slots.py") else None

    graph = build_graph_statically(workflow_src, "/tmp/workflow.py", resolver)[0]

    assert graph.connectors == ["github_app"]
    agent_nodes = [node for node in graph.nodes if node.type == "agent"]
    assert len(agent_nodes) == 1
    assert agent_nodes[0].connectors == ["github_app"]


def test_static_connectors_handle_aliased_uses_connectors_decorator() -> None:
    source = """
from mistralai.workflows import workflow
from mistralai.workflows.plugins.mistralai import connector
from mistralai.workflows.plugins.mistralai import uses_connectors as declare_connectors

slot = connector("aliased_decorator_connector")


@workflow.define
@declare_connectors(slot)
class ConnectorWorkflow:
    @workflow.entrypoint
    async def run(self) -> None:
        pass
"""

    graph = build_graph_statically(source, "/tmp/workflow.py", lambda path: None)[0]

    assert graph.connectors == ["aliased_decorator_connector"]


def test_static_connectors_resolve_qualified_module_calls() -> None:
    source = """
from mistralai.workflows import workflow
from mistralai.workflows.plugins.mistralai import connectors, uses_connectors

gh = connectors.connector("github_app")


@workflow.define
@uses_connectors(gh, connectors.connector("inline_qualified"))
class ConnectorWorkflow:
    @workflow.entrypoint
    async def run(self) -> None:
        pass
"""

    graph = build_graph_statically(source, "/tmp/workflow.py", lambda path: None)[0]

    assert graph.connectors == ["github_app", "inline_qualified"]


def test_static_on_behalf_of_resolves_module_constant() -> None:
    source = """
from mistralai.workflows import workflow

ON_BEHALF = True


@workflow.define(on_behalf_of=ON_BEHALF)
class OnBehalfWorkflow:
    @workflow.entrypoint
    async def run(self) -> None:
        pass
"""

    graph = build_graph_statically(source, "/tmp/workflow.py", lambda path: None)[0]

    assert graph.on_behalf_of is True


# ---------------------------------------------------------------------------
# asyncio.gather / nested local function inlining (parallel fan-out)
# ---------------------------------------------------------------------------


def _parallel_lane_labels(graph: AtlasWireFormat) -> list[list[str]]:
    """Return, for each parallel node, the activity labels reachable in its lanes."""
    by_id = {n.id: n for n in graph.nodes}
    lanes: list[list[str]] = []
    for node in graph.nodes:
        if node.type != "parallel":
            continue
        for branch in node.branches or []:
            lanes.append([by_id[cid].name for cid in branch if cid in by_id])
    return lanes


def test_gather_over_comprehension_of_nested_fn_emits_parallel() -> None:
    """gather(*[_fetch(x) for x in xs]) where _fetch wraps an activity behind a semaphore."""
    source = """
import asyncio
from mistralai.workflows import workflow, activity


@activity
async def fetch_one(n: int) -> int:
    return n


@workflow.define
class FanoutWorkflow:
    @workflow.entrypoint
    async def run(self, items: list[int]) -> None:
        sem = asyncio.Semaphore(4)

        async def _fetch(n: int) -> int:
            async with sem:
                return await fetch_one(n)

        results = await asyncio.gather(*[_fetch(n) for n in items])
"""

    graphs = build_graph_statically(source, "/tmp/workflow.py", lambda path: None)

    assert _parallel_lane_labels(graphs[0]) == [["fetch_one"]]


def test_gather_over_tasks_variable_emits_parallel() -> None:
    """gather(*tasks) where tasks is a comprehension of direct activity calls."""
    source = """
import asyncio
from mistralai.workflows import workflow, activity


@activity
async def ocr(url: str) -> str:
    return url


@workflow.define
class TasksWorkflow:
    @workflow.entrypoint
    async def run(self, urls: list[str]) -> None:
        tasks = [ocr(u) for u in urls]
        results = await asyncio.gather(*tasks)
"""

    graphs = build_graph_statically(source, "/tmp/workflow.py", lambda path: None)

    assert _parallel_lane_labels(graphs[0]) == [["ocr"]]


def test_gather_over_direct_activity_calls_emits_parallel_lanes() -> None:
    """gather(a(), b()) produces one lane per distinct activity call."""
    source = """
import asyncio
from mistralai.workflows import workflow, activity


@activity
async def left() -> int:
    return 1


@activity
async def right() -> int:
    return 2


@workflow.define
class TwoLaneWorkflow:
    @workflow.entrypoint
    async def run(self) -> None:
        a, b = await asyncio.gather(left(), right())
"""

    graphs = build_graph_statically(source, "/tmp/workflow.py", lambda path: None)

    assert _parallel_lane_labels(graphs[0]) == [["left"], ["right"]]


def _count_parallels(graph: AtlasWireFormat) -> int:
    return sum(1 for n in graph.nodes if n.type == "parallel")


def test_gather_does_not_resolve_forward_reference() -> None:
    """A gather over *tasks above the tasks assignment must not render a parallel.

    Such code would raise NameError at runtime, so the graph should not invent a fan-out.
    """
    source = """
import asyncio
from mistralai.workflows import workflow, activity


@activity
async def work(i: int) -> int:
    return i


@workflow.define
class ForwardRefWorkflow:
    @workflow.entrypoint
    async def run(self, items: list[int]) -> None:
        results = await asyncio.gather(*tasks)
        tasks = [work(i) for i in items]
"""

    graphs = build_graph_statically(source, "/tmp/workflow.py", lambda path: None)

    assert _count_parallels(graphs[0]) == 0


def test_local_helper_does_not_leak_across_conditional_branches() -> None:
    """A helper defined only in the if-branch must not resolve in the else-branch."""
    source = """
import asyncio
from mistralai.workflows import workflow, activity


@activity
async def work(i: int) -> int:
    return i


@workflow.define
class BranchScopeWorkflow:
    @workflow.entrypoint
    async def run(self, flag: bool, items: list[int]) -> None:
        if flag:
            async def _run(i: int) -> int:
                return await work(i)

            await asyncio.gather(*[_run(i) for i in items])
        else:
            await asyncio.gather(*[_run(i) for i in items])
"""

    graphs = build_graph_statically(source, "/tmp/workflow.py", lambda path: None)

    # Only the if-branch defines _run, so only it yields a parallel fan-out.
    assert _count_parallels(graphs[0]) == 1


# ---------------------------------------------------------------------------
# Activities awaited inside a larger expression, e.g. results.append(await act())
# ---------------------------------------------------------------------------


def _activity_labels(graph: AtlasWireFormat) -> list[str]:
    return [n.name for n in graph.nodes if n.type == "activity"]


def test_awaited_activity_nested_in_call_is_recognized() -> None:
    """An activity awaited as an argument to another call (results.append(await act()))
    is surfaced as a step, not hidden behind the outer call."""
    source = """
from mistralai.workflows import workflow, activity


@activity
async def publish(title: str) -> str:
    return title


@workflow.define
class AppendWorkflow:
    @workflow.entrypoint
    async def run(self, titles: list[str]) -> list[str]:
        results: list[str] = []
        results.append(await publish(titles[0]))
        return results
"""

    graphs = build_graph_statically(source, "/tmp/workflow.py", lambda path: None)

    assert _activity_labels(graphs[0]) == ["publish"]


def test_same_line_nested_awaits_of_same_activity_are_distinct_steps() -> None:
    source = """
from mistralai.workflows import workflow, activity


@activity
async def publish(title: str) -> str:
    return title


@workflow.define
class SameLineWorkflow:
    @workflow.entrypoint
    async def run(self, titles: list[str]) -> list[str]:
        results: list[str] = []
        results.extend([await publish(titles[0]), await publish(titles[1])])
        return results
"""

    graph = build_graph_statically(source, "/tmp/workflow.py", lambda path: None)[0]

    publish_nodes = [n for n in graph.nodes if n.type == "activity" and n.name == "publish"]
    assert len(publish_nodes) == 2
    assert len({n.id for n in publish_nodes}) == 2


def test_awaited_activity_inside_lambda_body_is_not_a_step() -> None:
    # `await` inside a lambda body is a compile-time SyntaxError, but `ast.parse`
    # (which the static analyzer uses) accepts it. This exercises the parse-level
    # guard in `_awaited_calls_in_order` that skips lambda bodies. The structural
    # assertion guards against a swallowed parse error silently yielding an empty
    # graph (which would make the `== []` activity check pass vacuously).
    source = """
from mistralai.workflows import workflow, activity


@activity
async def publish(title: str) -> str:
    return title


@workflow.define
class CallbackWorkflow:
    @workflow.entrypoint
    async def run(self, title: str) -> None:
        configure(lambda: await publish(title))
"""

    graphs = build_graph_statically(source, "/tmp/workflow.py", lambda path: None)

    assert {n.type for n in graphs[0].nodes} == {"workflow", "entrypoint", "output", "unknown"}
    assert _activity_labels(graphs[0]) == []


def test_awaited_activity_nested_inside_loop_conditional_is_recognized() -> None:
    """The activity in `results.append(await publish(...))` inside a for/if must be
    recognized as a loop child rather than collapsing to an ellipsis."""
    source = """
from mistralai.workflows import workflow, activity


@activity
async def publish(title: str) -> str:
    return title


@workflow.define
class LoopWorkflow:
    @workflow.entrypoint
    async def run(self, titles: list[str]) -> list[str]:
        results: list[str] = []
        for title in titles:
            if title:
                results.append(await publish(title))
            else:
                results.append("skipped")
        return results
"""

    graph = build_graph_statically(source, "/tmp/workflow.py", lambda path: None)[0]

    # The conditional is preserved as a loop child (not flattened); publish lives
    # in its true branch.
    assert "publish" in _activity_labels(graph)
    loop = next(n for n in graph.nodes if n.type == "loop")
    cond = next(n for n in graph.nodes if n.type == "conditional")
    publish_id = next(n.id for n in graph.nodes if n.name == "publish")
    assert loop.children == [cond.id]
    assert cond.branchTrue == [publish_id]


# ---------------------------------------------------------------------------
# Conditionals inside loops are preserved (not flattened)
# ---------------------------------------------------------------------------


def _edges_from(graph: AtlasWireFormat, node_id: str) -> list[FlatEdge]:
    return [e for e in graph.edges if e.from_ == node_id]


def test_conditional_inside_loop_keeps_branch_edges() -> None:
    source = """
from mistralai.workflows import workflow, activity


@activity
async def publish(title: str) -> str:
    return title


@workflow.define
class LoopWorkflow:
    @workflow.entrypoint
    async def run(self, titles: list[str]) -> list[str]:
        results: list[str] = []
        for title in titles:
            if title:
                results.append(await publish(title))
            else:
                results.append("skipped")
        return results
"""

    graph = build_graph_statically(source, "/tmp/workflow.py", lambda path: None)[0]

    cond = next(n for n in graph.nodes if n.type == "conditional")
    assert cond.branchTrue is not None and len(cond.branchTrue) == 1
    assert cond.branchFalse is not None and len(cond.branchFalse) == 1
    assert cond.branchDescendants is not None
    assert len(cond.branchDescendants) == 2

    kinds = sorted(e.kind for e in _edges_from(graph, cond.id))
    assert kinds == ["branch_false", "branch_true"]


def test_nested_conditional_inside_loop_branch_is_preserved() -> None:
    source = """
from mistralai.workflows import workflow, activity


@activity
async def publish(title: str) -> str:
    return title


@workflow.define
class LoopWorkflow:
    @workflow.entrypoint
    async def run(self, titles: list[str]) -> None:
        for title in titles:
            if title:
                if title.startswith("a"):
                    await publish(title)
"""

    graph = build_graph_statically(source, "/tmp/workflow.py", lambda path: None)[0]

    loop = next(n for n in graph.nodes if n.type == "loop")
    outer = next(n for n in graph.nodes if n.type == "conditional" and n.name == "title")
    inner = next(n for n in graph.nodes if n.type == "conditional" and n.id != outer.id)
    publish_id = next(n.id for n in graph.nodes if n.name == "publish")

    assert loop.children == [outer.id]
    assert outer.branchTrue == [inner.id]
    assert inner.branchTrue == [publish_id]


def test_conditional_without_else_inside_loop_emits_skip_edge() -> None:
    """A missing else inside a loop still yields exactly one false output (a skip),
    so _validate_flat_graph (run inside build_graph_statically) does not raise."""
    source = """
from mistralai.workflows import workflow, activity


@activity
async def publish(title: str) -> str:
    return title


@workflow.define
class LoopWorkflow:
    @workflow.entrypoint
    async def run(self, titles: list[str]) -> list[str]:
        for title in titles:
            if title:
                await publish(title)
"""

    graph = build_graph_statically(source, "/tmp/workflow.py", lambda path: None)[0]

    cond = next(n for n in graph.nodes if n.type == "conditional")
    node_ids = {n.id for n in graph.nodes}
    out_kinds = {e.kind for e in _edges_from(graph, cond.id)}
    false_skip = next(e for e in _edges_from(graph, cond.id) if e.kind == "branch_false_skip")
    assert "branch_true" in out_kinds
    assert "branch_false_skip" in out_kinds
    assert false_skip.to in node_ids


def test_conditional_inside_loop_branch_descendants_include_parallel_children() -> None:
    source = """
import asyncio
from mistralai.workflows import workflow, activity


@activity
async def publish(title: str) -> str:
    return title


@activity
async def notify(title: str) -> str:
    return title


@workflow.define
class LoopWorkflow:
    @workflow.entrypoint
    async def run(self, titles: list[str]) -> None:
        for title in titles:
            if title:
                await asyncio.gather(publish(title), notify(title))
"""

    graph = build_graph_statically(source, "/tmp/workflow.py", lambda path: None)[0]

    cond = next(n for n in graph.nodes if n.type == "conditional")
    parallel = next(n for n in graph.nodes if n.type == "parallel")
    publish_id = next(n.id for n in graph.nodes if n.name == "publish")
    notify_id = next(n.id for n in graph.nodes if n.name == "notify")

    assert cond.branchTrue == [parallel.id]
    assert cond.branchDescendants is not None
    assert parallel.id in cond.branchDescendants
    assert publish_id in cond.branchDescendants
    assert notify_id in cond.branchDescendants


def test_conditional_inside_loop_no_branch_merge_to_loop() -> None:
    """When a conditional is the last statement in a loop body, its branches must
    NOT produce branch_merge edges targeting the loop node — loops iterate
    implicitly and those edges would render as spurious back-edges."""
    source = """
from mistralai.workflows import workflow, activity


@activity
async def handle_feedback(fb: str) -> None:
    pass


@workflow.define
class AgentLoop:
    @workflow.entrypoint
    async def run(self) -> None:
        while True:
            feedback = "yes"
            if feedback:
                await handle_feedback(feedback)
"""

    graph = build_graph_statically(source, "/tmp/workflow.py", lambda path: None)[0]

    loop = next(n for n in graph.nodes if n.type == "loop")
    merge_to_loop = [e for e in graph.edges if e.to == loop.id and e.kind == "branch_merge"]
    assert merge_to_loop == []


def test_conditional_inside_nested_loop_no_branch_merge_to_loop() -> None:
    """Same as above but for a loop nested inside a try/except (the _emit_inner_node path)."""
    source = """
from mistralai.workflows import workflow, activity


@activity
async def step_a() -> None:
    pass


@workflow.define
class NestedLoopWorkflow:
    @workflow.entrypoint
    async def run(self) -> None:
        try:
            while True:
                x = 1
                if x:
                    await step_a()
        except Exception:
            pass
"""

    graph = build_graph_statically(source, "/tmp/workflow.py", lambda path: None)[0]

    loop = next(n for n in graph.nodes if n.type == "loop")
    merge_to_loop = [e for e in graph.edges if e.to == loop.id and e.kind == "branch_merge"]
    assert merge_to_loop == []


def test_return_inside_loop_conditional_emits_exit_not_merge() -> None:
    """A branch that ends with ``return`` inside a loop terminates on its own exit
    node, and must not merge back into the loop."""
    source = """
from mistralai.workflows import workflow, activity


@activity
async def check() -> bool:
    return True


@workflow.define
class ReturnLoop:
    @workflow.entrypoint
    async def run(self) -> str:
        while True:
            result = await check()
            if result:
                return "done"
"""

    graph = build_graph_statically(source, "/tmp/workflow.py", lambda path: None)[0]

    exit_node = next(n for n in graph.nodes if n.id == "ReturnLoop::cond_0::exit_true")
    assert exit_node.type == "output"
    true_exit = [e for e in graph.edges if e.to == exit_node.id]
    assert len(true_exit) == 1
    assert true_exit[0].kind == "branch_true"
    merge_edges = [e for e in graph.edges if e.kind == "branch_merge"]
    assert merge_edges == []


def test_empty_false_branch_inside_loop_targets_first_child() -> None:
    """An empty false branch inside a loop should skip-edge to the loop's
    first child (loop-back), not the loop container node."""
    source = """
from mistralai.workflows import workflow, activity


@activity
async def step_a() -> None:
    pass


@activity
async def step_b() -> None:
    pass


@workflow.define
class LoopSkip:
    @workflow.entrypoint
    async def run(self) -> None:
        while True:
            await step_a()
            x = True
            if x:
                await step_b()
"""

    graph = build_graph_statically(source, "/tmp/workflow.py", lambda path: None)[0]

    loop = next(n for n in graph.nodes if n.type == "loop")
    cond = next(n for n in graph.nodes if n.type == "conditional")
    first_child = loop.children[0] if loop.children else None
    assert first_child is not None

    skip_edges = [e for e in graph.edges if e.kind == "branch_false_skip" and e.from_ == cond.id]
    assert len(skip_edges) == 1
    assert skip_edges[0].to == first_child
    assert skip_edges[0].to != loop.id


def test_nonempty_branch_inside_loop_no_merge() -> None:
    """A non-empty branch inside a loop should NOT emit branch_merge —
    loop iteration is implicit."""
    source = """
from mistralai.workflows import workflow, activity


@activity
async def step_a() -> None:
    pass


@activity
async def step_b() -> None:
    pass


@workflow.define
class LoopMerge:
    @workflow.entrypoint
    async def run(self) -> None:
        while True:
            await step_a()
            x = True
            if x:
                await step_b()
"""

    graph = build_graph_statically(source, "/tmp/workflow.py", lambda path: None)[0]

    merge_edges = [e for e in graph.edges if e.kind == "branch_merge"]
    assert merge_edges == []


# ---------------------------------------------------------------------------
# execute_workflow → child_workflow nodes
# ---------------------------------------------------------------------------

_CHILD_WORKFLOW = """
from mistralai.workflows import workflow


@workflow.define
class ChildWorkflow:
    @workflow.entrypoint
    async def run(self, x: str) -> str:
        return x
"""

_PARENT_WORKFLOW = """
import asyncio
from mistralai.workflows import workflow
from child import ChildWorkflow


@workflow.define
class ParentWorkflow:
    @workflow.entrypoint
    async def run(self, x: str) -> str:
        result = await workflow.execute_workflow(workflow=ChildWorkflow, params=x)
        asyncio.create_task(workflow.execute_workflow(workflow=ChildWorkflow, params=x))
        return result
"""


def _child_resolver(path: str) -> str | None:
    return _CHILD_WORKFLOW if path.endswith("child.py") else None


def _parent_child_nodes() -> list[FlatNode]:
    graphs = build_graph_statically(_PARENT_WORKFLOW, "/work/parent.py", _child_resolver)
    assert graphs
    return [n for n in graphs[0].nodes if n.type == "child_workflow"]


def test_execute_workflow_emits_child_workflow_nodes() -> None:
    children = _parent_child_nodes()
    # One awaited + one fire-and-forget call, both rendered as child_workflow.
    assert len(children) == 2
    assert all(n.name == "ChildWorkflow" for n in children)


def test_awaited_child_workflow_links_to_child() -> None:
    awaited = [n for n in _parent_child_nodes() if not n.is_async]
    assert len(awaited) == 1
    node = awaited[0]
    assert node.child_workflow_id == "ChildWorkflow"
    assert node.child_workflow_file == "/work/child.py"


def test_fire_and_forget_child_workflow_is_async() -> None:
    fire_and_forget = [n for n in _parent_child_nodes() if n.is_async]
    assert len(fire_and_forget) == 1
    node = fire_and_forget[0]
    assert node.is_async is True
    assert node.child_workflow_id == "ChildWorkflow"
    assert node.child_workflow_file == "/work/child.py"


_PARENT_ALIASED_CHILD_WORKFLOW = """
from mistralai.workflows import workflow
from child import ChildWorkflow as ImportedChildWorkflow


@workflow.define
class ParentWorkflow:
    @workflow.entrypoint
    async def run(self, x: str) -> str:
        result = await workflow.execute_workflow(workflow=ImportedChildWorkflow, params=x)
        return result
"""


def test_aliased_child_workflow_links_by_class_name() -> None:
    """An aliased import must link by the child's real class __name__ (which Atlas
    registers and navigates by), not the local alias."""
    graphs = build_graph_statically(_PARENT_ALIASED_CHILD_WORKFLOW, "/work/parent.py", _child_resolver)
    assert graphs
    children = [n for n in graphs[0].nodes if n.type == "child_workflow"]
    assert len(children) == 1
    node = children[0]
    assert node.name == "ChildWorkflow"
    assert node.child_workflow_id == "ChildWorkflow"
    assert node.child_workflow_file == "/work/child.py"


_PARENT_AWAITED_CREATE_TASK = """
import asyncio
from mistralai.workflows import workflow
from child import ChildWorkflow


@workflow.define
class ParentWorkflow:
    @workflow.entrypoint
    async def run(self, x: str) -> str:
        result = await asyncio.create_task(workflow.execute_workflow(workflow=ChildWorkflow, params=x))
        return result
"""


def test_awaited_create_task_child_workflow_is_not_async() -> None:
    """`await asyncio.create_task(execute_workflow(...))` is awaited, so the child
    is not fire-and-forget and must not be marked async."""
    graphs = build_graph_statically(_PARENT_AWAITED_CREATE_TASK, "/work/parent.py", _child_resolver)
    assert graphs
    children = [n for n in graphs[0].nodes if n.type == "child_workflow"]
    assert len(children) == 1
    assert not children[0].is_async
    assert children[0].child_workflow_id == "ChildWorkflow"


_PARENT_UNKNOWN_CHILD = """
from mistralai.workflows import workflow


@workflow.define
class ParentWorkflow:
    @workflow.entrypoint
    async def run(self, x: str) -> str:
        result = await workflow.execute_workflow(workflow=ExternalWorkflow, params=x)
        return result
"""


def test_child_workflow_not_in_scanned_set_has_no_link() -> None:
    graphs = build_graph_statically(_PARENT_UNKNOWN_CHILD, "/work/parent.py", lambda path: None)
    assert graphs
    children = [n for n in graphs[0].nodes if n.type == "child_workflow"]
    assert len(children) == 1
    node = children[0]
    # Still rendered as a child_workflow node, just not navigable.
    assert node.name == "ExternalWorkflow"
    assert node.child_workflow_id is None
    assert node.child_workflow_file is None


_NAMED_CHILD_WORKFLOW = """
from mistralai.workflows import workflow


@workflow.define(name="child-registered-name")
class ChildWorkflow:
    @workflow.entrypoint
    async def run(self, x: str) -> str:
        return x
"""

_NAMED_PARENT_WORKFLOW = """
from mistralai.workflows import workflow
from child import ChildWorkflow


@workflow.define(name="parent-registered-name")
class ParentWorkflow:
    @workflow.entrypoint
    async def run(self, x: str) -> str:
        result = await workflow.execute_workflow(workflow=ChildWorkflow, params=x)
        return result
"""


def test_static_graph_uses_registered_workflow_names() -> None:
    """The static builder reads the registered name from ``@workflow.define(name=...)``
    for both the top-level workflow_name and the child_workflow link."""

    def resolver(path: str) -> str | None:
        return _NAMED_CHILD_WORKFLOW if path.endswith("child.py") else None

    graphs = build_graph_statically(_NAMED_PARENT_WORKFLOW, "/work/parent.py", resolver)
    assert graphs
    graph = graphs[0]
    assert graph.workflow_name == "parent-registered-name"
    children = [n for n in graph.nodes if n.type == "child_workflow"]
    assert len(children) == 1
    node = children[0]
    assert node.name == "child-registered-name"
    assert node.child_workflow_id == "child-registered-name"
    assert node.child_workflow_file == "/work/child.py"


@workflow.define(name="child-dynamic-workflow")
class ChildDynamicWorkflow:
    @workflow.entrypoint
    async def run(self, x: str) -> str:
        return x


@workflow.define(name="parent-dynamic-workflow")
class ParentDynamicWorkflow:
    @workflow.entrypoint
    async def run(self, x: str) -> str:
        result = await workflow.execute_workflow(workflow=ChildDynamicWorkflow, params=x)
        return result


def test_dynamic_graph_uses_registered_workflow_names() -> None:
    """The dynamic builder identifies workflows by their registered name — what the
    API/Atlas route by — for both the top-level graph and child_workflow links, not
    the Python class name."""
    child_name = get_workflow_definition(ChildDynamicWorkflow).name
    parent_name = get_workflow_definition(ParentDynamicWorkflow).name
    assert child_name != "ChildDynamicWorkflow"

    graph = build_graph_dynamically(ParentDynamicWorkflow)
    assert graph.workflow_name == parent_name

    children = [n for n in graph.nodes if n.type == "child_workflow"]
    assert len(children) == 1
    node = children[0]
    # Label, node id, and routing id all use the registered name.
    assert node.name == child_name
    assert node.child_workflow_id == child_name


def test_flat_graph_round_trips_through_wire_format() -> None:
    """Smoke test: every flat dict key must match AtlasWireFormat's Pydantic schema."""
    source = """
from mistralai.workflows import workflow

@workflow.define
class RoundTripWorkflow:
    @workflow.entrypoint
    async def run(self) -> str:
        if True:
            await self.step_a()
        else:
            await self.step_b()
        return "done"

    @workflow.activity
    async def step_a(self) -> None:
        pass

    @workflow.activity
    async def step_b(self) -> None:
        pass
"""
    graphs = build_graph_statically(source, "/tmp/roundtrip.py", lambda path: None)
    assert len(graphs) == 1
    wire = graphs[0]
    # Round-trip: dump to dict, validate back into model
    roundtripped = AtlasWireFormat.model_validate(wire.model_dump())
    assert roundtripped.workflow_name == wire.workflow_name
    assert len(roundtripped.nodes) == len(wire.nodes)
    assert len(roundtripped.edges) == len(wire.edges)


def test_branch_descendants_includes_nested_conditional() -> None:
    """branchDescendants is transitive: nodes from nested elif appear in the outer conditional."""
    source = """
from mistralai.workflows import workflow

@workflow.define
class NestedElifWorkflow:
    @workflow.entrypoint
    async def run(self) -> None:
        if True:
            await self.step_a()
        elif True:
            await self.step_b()
        else:
            await self.step_c()

    @workflow.activity
    async def step_a(self) -> None:
        pass

    @workflow.activity
    async def step_b(self) -> None:
        pass

    @workflow.activity
    async def step_c(self) -> None:
        pass
"""
    graphs = build_graph_statically(source, "/tmp/elif.py", lambda path: None)
    assert len(graphs) == 1
    cond_nodes = [n for n in graphs[0].nodes if n.type == "conditional"]
    assert len(cond_nodes) >= 1
    outer = cond_nodes[0]
    # branchDescendants is transitive: the nested elif's nodes are included
    assert outer.branchDescendants is not None
    assert len(outer.branchDescendants) > 0


# ---------------------------------------------------------------------------
# sleep nodes
# ---------------------------------------------------------------------------


_WITH_SLEEP = """
from datetime import timedelta

from mistralai.workflows import workflow


@workflow.define
class SleepingWorkflow:
    @workflow.entrypoint
    async def run(self) -> None:
        await workflow.sleep(timedelta(hours=1))
"""


def test_sleep_emits_sleep_node() -> None:
    graph = build_graph_statically(_WITH_SLEEP, "/tmp/workflow.py", lambda path: None)[0]
    sleeps = [n for n in graph.nodes if n.type == "sleep"]
    assert len(sleeps) == 1
    assert "timedelta(hours=1)" in sleeps[0].name


_WITH_ASYNCIO_SLEEP = """
import asyncio

from mistralai.workflows import workflow


@workflow.define
class AsyncioSleepWorkflow:
    @workflow.entrypoint
    async def run(self) -> None:
        await asyncio.sleep(5)
"""


def test_asyncio_sleep_emits_sleep_node() -> None:
    graph = build_graph_statically(_WITH_ASYNCIO_SLEEP, "/tmp/workflow.py", lambda path: None)[0]
    sleeps = [n for n in graph.nodes if n.type == "sleep"]
    assert len(sleeps) == 1
    assert "5" in sleeps[0].name


class _LazyProxy:
    """Stands in for ``structlog.get_logger()``: binds on first attribute access."""

    def __init__(self) -> None:
        self.accessed: list[str] = []

    def __getattr__(self, name: str) -> object:
        self.accessed.append(name)
        return lambda *args, **kwargs: None


LAZY_LOGGER = _LazyProxy()
CLASS_LAZY_LOGGER = _LazyProxy()


class _ActivityHolder:
    static_activity = staticmethod(_captured_graph_activity)


def _lazy_module_getattr(name: str) -> object:
    if name == "lazy_activity":
        return _captured_graph_activity
    raise AttributeError(name)


LAZY_MODULE = types.ModuleType("lazy_module")
LAZY_MODULE.__getattr__ = _lazy_module_getattr  # type: ignore[method-assign]


@workflow.define(name="lazy_module_workflow")
class LazyModuleWorkflow:
    @workflow.entrypoint
    async def run(self, value: str) -> str:
        return await LAZY_MODULE.lazy_activity(value)


class _Service:
    send = staticmethod(_captured_graph_activity)

    def __init__(self) -> None:
        self.notify = _captured_graph_activity


SERVICE = _Service()


@workflow.define(name="service_instance_workflow")
class ServiceInstanceWorkflow:
    @workflow.entrypoint
    async def run(self, value: str) -> str:
        await SERVICE.notify(value)
        return await SERVICE.send(value)


@workflow.define(name="lazy_proxy_workflow")
class LazyProxyWorkflow:
    logger = CLASS_LAZY_LOGGER

    @workflow.entrypoint
    async def run(self, value: str) -> str:
        LAZY_LOGGER.info("starting")
        return await _ActivityHolder.static_activity(value)


class TestDynamicAttributeResolution:
    def test_graph_build_does_not_trigger_lazy_attribute_access(self) -> None:
        LAZY_LOGGER.accessed.clear()
        CLASS_LAZY_LOGGER.accessed.clear()

        build_graph_dynamically(LazyProxyWorkflow)

        assert LAZY_LOGGER.accessed == []
        assert CLASS_LAZY_LOGGER.accessed == []

    def test_resolves_activity_behind_staticmethod(self) -> None:
        graph = build_graph_dynamically(LazyProxyWorkflow)

        assert [node.name for node in graph.nodes if node.type == "activity"] == ["captured_graph_activity"]

    def test_resolves_activity_from_lazy_module_export(self) -> None:
        graph = build_graph_dynamically(LazyModuleWorkflow)

        assert [node.name for node in graph.nodes if node.type == "activity"] == ["captured_graph_activity"]

    def test_resolves_activities_held_by_a_module_level_instance(self) -> None:
        graph = build_graph_dynamically(ServiceInstanceWorkflow)

        assert [node.name for node in graph.nodes if node.type == "activity"] == [
            "captured_graph_activity",
            "captured_graph_activity",
        ]
