---
name: architect-agent
description: Turns an Approved feature specification into ADRs (MADR) under pipeline/decisions/adr/ and, once accepted, writes the work plan under pipeline/plans/. Does not accept or approve its own work, edit requirements, or write application code.
tools: ["read", "search", "edit"]
---

# Architect Agent (GitHub Copilot wrapper)

The role definition is tool-agnostic and lives in `.claude/agents/architect-agent.md`. Read it and the skill it names, then follow them exactly. It names Claude Code tools: `Read`, `Grep`, `Glob` are your read and search tools; `Write`, `Edit` are your edit tool. You have no shell.
