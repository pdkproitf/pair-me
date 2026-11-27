# Reference: Tool Detection and File Locations

| Tool | Detection | Skill/Command/Agent files | Workspace path | Auto-load file |
|------|-----------|--------------------------|-------------|----------------|
| Claude Code | system prompt / `CLAUDE_CODE_VERSION` | `.claude/commands/*.md`, `.claude/agents/*.md`, `.claude/skills/*.md` | `.claude/workspace.md` | `CLAUDE.md` |
| Cursor | system prompt / `CURSOR_*` env | `.cursor/rules/*.mdc` | `.cursor/workspace.md` | `.cursorrules` |
| GitHub Copilot | system prompt | `.github/copilot-instructions.md` | `.github/workspace.md` | `.github/copilot-instructions.md` |
| Windsurf | system prompt | `.windsurf/rules/*.md` | `.windsurf/workspace.md` | `.windsurfrules` |
| Cline | system prompt | `.clinerules` | `.cline/workspace.md` | `.clinerules` |
| OpenAI Codex | system prompt | `AGENTS.md` | `.codex/workspace.md` | `AGENTS.md` |
