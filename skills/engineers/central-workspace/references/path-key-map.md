# Reference: Path → Config Key Map

| Path pattern | Config key |
|---|---|
| `.docs/`, `docs/` | `docs_dir` |
| `.docs/doc_dictionary.md`, `docs/doc_dictionary.md` | `docs_dictionary_file` |
| `.docs/CONTEXT.md`, `README.md` | `docs_context` |
| `.docs/system.md`, `docs/system.md` | `system_context` |
| `.docs/service-manifest.md` | `service_manifest` |
| `.docs/specs/`, `docs/specs/`, `specs/` | `specs_dir` |
| `.docs/sessions/`, `docs/sessions/` | `sessions_dir` |
| `.docs/research/`, `docs/research/` | `research_dir` |
| `.docs/core/`, `docs/core/` | `core_docs_dir` |
| `.docs/TODO.md`, `TODO.md` | `todo_file` |
| `.rubocop.yml`, `pyproject.toml`, `eslint.config.*` | `lint_config` |

**Renamed key — migration:** `docs_dictionary_dir` was renamed to `docs_dictionary_file` (it always
pointed at a file, never a directory). If an existing `{tool-config-path}` still defines
`docs_dictionary_dir`, treat it as `docs_dictionary_file`, rewrite the key in place, and note the
migration in the Step 7 report. Never leave both keys defined.

Ignored directories (never extracted): `lib/`, `test/`, `tests/`, `app/`, `assets/`, `src/`, `config/`

Unknown paths → ask the user to name the key in Step 4.
