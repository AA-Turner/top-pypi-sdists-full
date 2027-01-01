"""Client for the model service and the agents it runs.

The builder never hosts the agent it edits. Every call it makes to a running
agent, or to the model service that runs it, goes through
:class:`rasa.builder.runtime.client.RuntimeClient`.
"""
