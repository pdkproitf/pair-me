# Evaluate checklist

Used by Phase 2 of `pr-review`. Check each item. Skip the ones the PR does not touch.

- **Ownership layer** (the same checks as `feature` Step 3 item 7). Does each
  decision live in the component that owns it? Flag code that overrides an
  upstream decider (for example a regex that overrides an LLM planner's answer).
- **Hardcoded heuristics** (regex, keyword lists, markers):
  - coverage gaps: other phrasings, other languages;
  - false positives, and what a wrong match costs downstream;
  - whether it overrides or only backs up a smarter component;
  - whether eval data shows it is needed.
- **Hardcoded values** (constants, limits, thresholds, floors, weights, string
  literals):
  - whether the value is tuned on one eval set;
  - whether it bypasses a scoring or decision step (a floor that skips a filter);
  - whether it belongs in config or a shared constant, and whether two places
    hold two copies of it;
  - where it is configured today, and why this number and not a near one
    (6400, not 6000 or 6200);
  - whether it ties the code to one model, store or region when that choice is
    already managed elsewhere (a token budget written for one model).
- **Code pattern.**
  - Reuses existing helpers and the codebase's patterns (name the pattern it
    follows or breaks). Prefer the pattern the surrounding code already uses over
    the one you would choose.
  - Follows the repo's linter and style config from Phase 1.
  - No second implementation of a concept that exists (two resolvers, two
    filters, two warning sets).
  - No module-level mutable state; no logic duplicated across branches; a new
    case is added in one place.
  - Pure logic kept apart from I/O; functions small enough to test.
- **Per-file need.** For each changed file, say why the PR needs it. Flag:
  - files the fix does not need: docs, scripts, `CLAUDE.md`, unrelated
    refactors;
  - test files changed when the behavior they test did not change;
  - a new file or module that an existing one should hold.
- **Feature flags.** A new flag reuses the codebase's flag mechanism, is read in
  one place inside the module that owns the behavior, and defaults to off. Flag a
  second flag helper, or a flag value threaded through callers that do not use it.
- **Contracts.** Changes to API responses, DTOs, events or stream payloads:
  which consumers break, whether the change sits in the folder that owns the
  contract (for example the module's own DTO, or the stream's folder), and
  whether the service manifest needs an update.
- **Prompts.** For a changed prompt, give a table of size before and after, in
  characters and in tokens against the model's budget. Say what the new text
  pushes out. Prompt examples must not reuse test or dataset lines.
- **Generic.** Works for other languages, stores, schema shapes and phrasings, or
  the PR states the limit. Run the code on one input outside the PR's tests to
  check.
- **Security.** Authentication and authorization checks on sensitive actions,
  input validation and injection surfaces, secrets or credentials in the diff,
  and data exposed in logs or API responses.
- **Performance.** Inefficient algorithms, nested loops over large inputs, N+1
  queries, unbounded result sets, and repeated work that could be hoisted or
  cached. State the concrete cost ("one query per row, over an unbounded list"),
  not a general worry.
- **Failure modes.** For each new external call (store, model, network): what
  happens on timeout or error, and whether one failure takes down sibling calls
  in the same `gather`. Give the timeout and retry values and check them against
  the caller's latency budget. Flag errors that are caught and silently dropped.
- **Scope.** One concern per PR. Flag a PR that bundles changes that can merge
  on their own.
- **Stack.** Dependency PRs not yet in the base branch, their open findings, and
  the landing order.
- **Time handling.** Dates resolved on the user's local calendar, not UTC; clocks
  tz-aware.
- **Hidden defaults.** A missing value silently becoming a real value (a missing
  field parsed as a default enum member), which stops callers from telling "not
  given" from "given".
- **Tests.** Positive and negative case for every new rule. Tests stay simple.
