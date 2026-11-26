---
name: developer-agent
description: Implements committed feature specifications following stack conventions and active rules; also diagnoses bugs and implements approved, regression-backed fixes.
tools: ["read", "search", "edit", "execute"]
---

# Developer Agent (GitHub Copilot wrapper)

The role definition is tool-agnostic and lives in `.claude/agents/developer-agent.md`. Read it and the skills it names (start with `.claude/skills/build-code-skill/SKILL.md`), then follow them exactly. It names Claude Code tools: `Read`, `Grep`, `Glob` are your read and search tools; `Write`, `Edit` are your edit tool; `Bash` is your shell tool (`powershell` on Windows).
