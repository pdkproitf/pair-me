# harvest-global-skills

Bring work done in your globally installed skills and agents back into this repository. A bundled read-only script (`scripts/inventory.py`) compares every installed copy with the repo copy and sorts each one into a group: same, stale, needs review, new, third-party, or not installed. It reads the skill installer's lock file to tell your own skills apart from other packages. The skill then checks every review item against git history, so text that the repo rewrote, moved or made generic on purpose is never put back. It shows you the list and waits for your confirmation, then merges only the content that is really new, keeping the repo as the base. New skills you choose are adapted to repo conventions, with private details removed. It never edits the global copies, and it commits only when you ask.

```bash
npx skills add pdkproitf/skills@harvest-global-skills
```
