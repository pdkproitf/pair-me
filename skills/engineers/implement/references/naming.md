# Naming rules

Apply these rules to every name that the current phase creates or changes: variables, functions, methods, classes, files, folders, constants.

A good name lets a new reader answer three questions without reading the body:

- **What does it return or hold?**
- **Can it fail, or be empty?**
- **What does it change** (I/O, storage, state)?

If one answer is "I must read the code", rename it.

---

## 0. Name tells behavior

The name tells what the thing holds or does — its behavior and intent — not how the code does it inside.

- **Variable: name what it holds.**
  - Name the content, not the source, the type, or the step that made it.
  - Bad: `response`, `rows`, `tmp`, `tasks[0]`. Good: `user_profile`, `told_claims`, `assistant_memory_task`.
  - When a transform changes the content, give the new content a new name: `raw_query` → `rewritten_query`. Do not reuse `query`.
- **Function: name what it does, as an outcome.**
  - The verb tells the action and its cost (rule 4). The object tells what it acts on.
  - Name the outcome, not the steps inside. Bad: `loop_claims_and_check_date`. Good: `filter_expired_claims`.
  - Name the intent, not the mechanism. Bad: `sort_by_cosine`. Good: `rank_by_relevance` — unless the mechanism is the point the caller needs to know.
- **Class: name its one job.**
  - Use a role noun that tells the job: `ClaimSearcher`, `PlanBuilder`, `ForgetRepository`.
  - If the name needs `And`, `Manager`, `Helper` or `Util` to fit, the class has more than one job. Split it, or report it as structure drift (Step 4.1).
- **Boolean: name the question it answers.** `is_stale`, `has_pending_forget`, `can_retry`.
- **Test:** cover the body and read only the name. If you cannot tell what it holds or does, rename it.

## 1. Existing convention first

- Use the casing, prefixes and vocabulary that the codebase already uses. Consistency in one project is more important than a general rule.
- If the codebase has no convention for this case, use the language standard:

| Language | Variable / function | Class / type | Constant | Private | Boolean |
|---|---|---|---|---|---|
| Python | `snake_case` | `PascalCase` | `UPPER_SNAKE` | `_leading_underscore` | `is_active` |
| JS / TS | `camelCase` | `PascalCase` | `UPPER_SNAKE` | `#field` or module-local | `isActive` |
| Java / Kotlin | `camelCase` | `PascalCase` | `UPPER_SNAKE` | `private` keyword | `isActive` |
| Go | `camelCase` (unexported), `PascalCase` (exported) | `PascalCase` | `PascalCase` / `camelCase` | lower-case first letter | `isActive`, `active` |
| Ruby | `snake_case` | `PascalCase` | `UPPER_SNAKE` | `private` keyword | `active?` |

- **Keep the visibility marker in a rename.** A private `_said` becomes `_search_companion_replies`, not `search_companion_replies`. A rename never changes visibility by accident.

## 2. One term per concept

- Use the terms of the spec and the domain. Do not use synonyms for one thing (`user` and `account`, `replies` and `said lines`).
- Use one spelling (`neighbor` or `neighbour`), the one the codebase uses.
- Siblings use one pattern. When the folder already names the context, no sibling repeats it:
  - Bad: `companion/CompanionCanonSearcher`
  - Good: `companion/CanonSearcher`, `companion/RepliesSearcher`
- Sibling folders use one layout:
  - Bad: `recall/user_memory/` and `companion/recall/`
  - Good: `recall/user/` and `recall/companion/`

## 3. Name by kind

| Kind | Rule | Bad | Good |
|---|---|---|---|
| Function / method | verb phrase that tells the outcome | `user_data()` | `fetch_user()` |
| Class / type | noun | `ProcessUsers` | `UserImporter` |
| Boolean | `is` / `has` / `can` / `should` prefix (or the language form, e.g. Ruby `?`); never negative | `active`, `is_not_disabled` | `is_active`, `is_enabled` |
| Constant | `UPPER_SNAKE` with the unit | `TIMEOUT = 30` | `TIMEOUT_S = 30` |
| Collection | plural noun | `user_list` | `users` |
| Map / dict | `value_by_key` | `user_map` | `user_by_id` |
| Count | `*_count` | `users_num` | `user_count` |
| Async task / future | the work + `_task` | `tasks[0]` | `assistant_memory_task` |
| File / module | the main class or concern in it, without folder context | `recall/recall_searcher.py` | `recall/searcher.py` |

## 4. The verb tells cost and side effect

Pick the verb from this table. The verb is a promise to the caller.

| Verb | Promise | Example |
|---|---|---|
| `get_*` | cheap, no I/O, no change | `get_name()` |
| `fetch_*` / `load_*` | does I/O (network, DB, disk, vector store) | `fetch_neighbor_scores()` |
| `find_*` | can return `None` / null | `find_user_by_email()` |
| `require_*` / `ensure_*` | raises an error if missing | `require_user(id)` |
| `search_*` | query that returns zero or more hits | `search_companion_replies()` |
| `compute_*` / `calculate_*` | CPU work, no I/O, no change | `compute_score()` |
| `build_*` / `create_*` | makes a new object in memory, does not save it, no I/O | `build_payload()` |
| `save_*` / `persist_*` | writes to storage | `save_claim()` |
| `to_*` | converts to a new type | `to_json()` |
| `with_*` | returns a copy of the input with something added | `with_neighbor_scores(hits)` |
| `try_*` | returns a failure value, does not raise | `try_parse_date()` |
| `start_*` | starts work and returns without waiting for it | `start_plan_searches()` |
| `validate_*` / `check_*` | checks input; `validate` raises, `check` returns a result | `validate_request()` |
| `on_*` / `handle_*` | event handler | `on_message()` |

- Do not use verbs that say nothing: `process`, `handle` (outside events), `do`, `run`, `manage`, `perform`. If one is necessary, add the object: `run_recall`, not `run`.
- **Name matches behavior.** A `get_*` or `is_*` has no side effects. A `build_*` that awaits a search is a `load_*`. If the behavior changes, change the name in the same phase.
- **No misleading words.** `until` means "repeat until"; do not use it for a function that fails at a deadline, and put the deadline in the docstring. `mask` means a true/false array; a set of IDs is `*_ids`.
- **"And" in a name shows two responsibilities.** Split the function (`search_raw_query`, `search_nicknames`), or make sure the name tells both side effects. Never hide one.
- Two names must not start the same way and differ only in a vague word. `search_raw_query_early` and `search_raw_query_and_nicknames` force the reader to open both. Name the difference in behavior, not in timing: `start_raw_query_search` (returns without waiting), not `search_raw_query_during_plan`.
- **Behavior, never the condition.** No `_if_`, `_when_`, `_unless_`, `_only_` or `_unchanged` clause in a name. Put the condition in the docstring, because the condition can change and the name would then lie.
  - Bad: `_search_then_plan_if_thin`
  - Good: `_search_then_plan`

## 5. Clear words

- Do not use vague words in a large scope: `data`, `info`, `temp`, `obj`, `item`, `result`, `value`, `manager`, `helper`, `util`, `pipeline`, `flow`, `core`, `misc`, `base`, `block`, `assembly`. In a scope of a few lines (`result` returned on the next line) they are fine. A framework term (Django `Manager`) is fine.
- **Name length follows scope.** A loop index (`i`) or a short lambda argument can be one letter. A module-level name must be long and specific.
- **Do not turn a word from the chat into a code name.** A metaphor such as "party" names nothing in the code. Name the role: `MemorySearcher`.
- **A parameter names its domain.** `rerank_strategy`, not `strategy`.
- **Do not repeat context.** A name never repeats its class, module or any folder on its path.
  - `User.name`, not `User.user_name`.
  - `recall/searcher.py`, not `recall/recall_searcher.py`.
  - `recall/memory/user/`, not `recall/user_memory/`.
  - `PlanLoader.load`, not `PlanLoader.load_plan`.
  - Test: read the full import path and cut every word said twice.
- **Do not put the type in the name.** `users`, not `user_list`; `name`, not `name_str`.
- **Put units and meaning in the name.** `timeout_s`, `size_mb`, `created_at` (timestamp), `created_on` (date), `user_index` (position) vs `user_id` (key).
- **No magic numbers.** Give each literal a named constant: `if age > LEGAL_AGE`, not `if age > 18`. `0`, `1` and `-1` used as plain arithmetic are fine.
- **Abbreviations:** use only well-known ones: `id`, `url`, `api`, `db`, `io`, `ui`, `html`, `json`, `config`, `env`, `min`, `max`, `src`, `dest`, `err` (error context), `req` / `res` (HTTP context). Never make a new one (`usr_cfg`, `calc_ttl`).
- **Paired opposites:** `start`/`stop`, `open`/`close`, `add`/`remove`, `begin`/`end`, `first`/`last`, `src`/`dest`, `old`/`new`. Do not pair `start` with `end`.
- **No boolean flag parameters.** `send(msg, True)` hides what `True` does. Use a keyword argument (`send(msg, retry=True)`) or two functions.
- **The name says what, the docstring says why.** If a side effect or failure mode cannot fit in the name (`raises 504 at the deadline`), write a one-line docstring.

## 6. Scope of a rename

- Rename only the names that this phase creates or touches.
- A misleading name outside the phase: report it in the final Report and do not change it. One concern per step.
- **Contract names need a stop and ask.** Renaming any of these breaks a caller outside the file: API endpoint or field, DB table or column, env var, event or message field, CLI flag, public export imported by another module or repo. Find every caller first, then ask before you change it.
- Use the IDE or a reference search to update every caller of a rename. Do not rename by text replace.

## 7. Test names

- Follow `define-test-case` → **Naming Conventions**. Do not apply this file to test names.

---

## Self-check (Step 4.4)

For each new or renamed name in the phase diff:

- [ ] The name tells the behavior — what it holds, does, or its one job — not the mechanism (rule 0).
- [ ] It follows the existing convention of the codebase (rule 1).
- [ ] It keeps its visibility marker (rule 1).
- [ ] Its siblings use the same pattern (rule 2).
- [ ] Its verb promise is true: cost, I/O, failure, side effect (rule 4).
- [ ] It has no vague, misleading or new abbreviated word (rules 4, 5).
- [ ] No word repeats a folder, module or class on its full path (rule 5).
- [ ] No condition clause in a name; the condition is in the docstring (rule 4).
- [ ] A new reader can tell what it returns, whether it can fail or be empty, and what it changes.

Before the commit, run this check on the staged diff. Any hit fails the phase:

```bash
git diff --cached -U0 | grep -nE '^\+\s*(async\s+)?def\s+\w*(_if_|_when_|_unless_|_unchanged)'
```
