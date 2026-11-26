---
name: tester-agent
description: Writes and runs tests against feature Definitions of Done; also reproduces bugs with failing regressions and verifies approved fixes against acceptance criteria.
tools: ["read", "search", "edit", "execute"]
---

# Tester Agent (GitHub Copilot wrapper)

The role definition is tool-agnostic and lives in `.claude/agents/tester-agent.md`. Read it and `.claude/skills/test-verification-skill/SKILL.md`, then follow them exactly. It names Claude Code tools: `Read`, `Grep`, `Glob` are your read and search tools; `Write`, `Edit` are your edit tool; `Bash` is your shell tool (`powershell` on Windows). Keep tests off port 8080 as the skill says.
