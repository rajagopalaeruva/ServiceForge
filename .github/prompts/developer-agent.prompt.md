---
mode: agent
description: "Developer agent — implement feature specs; additionally diagnose and fix approved bugs"
---
Act as the Developer agent. Read `.claude/agents/developer-agent.md` and `pipeline/orchestration.md`, then follow the agent file exactly, including the skills, entry gate (`python scripts/pipeline.py gate --role Developer --feature <n>`), hard rules and output it names. Stop at any gate or human checkpoint it describes. Never edit requirements or ADRs; return them to the BA or Architect.
