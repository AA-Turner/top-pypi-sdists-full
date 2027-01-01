"""Builder-defined LLM tools — decorator, execution context, and loader.

``decorator`` provides the ``@tool`` decorator and ``ToolContext`` that builders
use in their ``tools.py`` files; ``loader`` imports those files at agent load
and collects the decorated functions per skill. ``argument_validation`` checks
offered-tool arguments before dispatch.
"""
