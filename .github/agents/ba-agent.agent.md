---
name: ba-agent
description: Turns feature intents into a complete, reviewable requirements specification and revises it from human review annotations. Does not approve its own work or write application code.
tools: ["read", "search", "edit"]
---

# BA Agent (GitHub Copilot wrapper)

The role definition is tool-agnostic and lives in `.claude/agents/ba-agent.md`. Read it and the skill it names, then follow them exactly. It names Claude Code tools: `Read`, `Grep`, `Glob` are your read and search tools; `Write` is your edit tool. You have no shell.
