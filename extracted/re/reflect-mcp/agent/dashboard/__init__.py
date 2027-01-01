# @scry.entry
# id: code.dashboard-package~f8a3c901
# kind: code
# status: active
# weight: 0.8
# tags:
#   - "topic:dashboard"
#   - "dashboard"
#   - "scope:reflect-mcp"
#   - "reflect-mcp"
#   - "agent/dashboard"
# summary: >
#   agent.dashboard package — reflect web dashboard bundled inside the
#   wheel. app.py is the FastAPI application. doc_routes.py is the path
#   resolver + HTML enrichment. relay_voice.py is the voice WebSocket
#   relay. Moved from agent/scripts/ in v0.9.2. Also: agent.dashboard,
#   reflect-dash, local mode, --no-login, package dashboard.
# rationale: >
#   Keeps dashboard importable as a package after installation via pip or
#   uv tool install, without needing the source tree present.
# applies: >
#   importing the dashboard, adding new dashboard modules, packaging the wheel
# seeded_questions:
#   - "Where is the reflect dashboard code?"
#   - "agent.dashboard package"
#   - "reflect-dash console script entry point"
# @scry.entry.end
"""Reflect web dashboard package (agent/dashboard/).

Modules:
  app         — FastAPI application; ``reflect-dash`` console-script entry point
  doc_routes  — path resolver + HTML enrichment for dashboard routes
  relay_voice — voice WebSocket relay (ElevenLabs + Claude)
"""
