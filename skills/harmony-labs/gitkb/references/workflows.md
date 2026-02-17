# GitKB Workflows

Detailed multi-step workflows for common development tasks.

---

## 1. Start Work on a Task

Use when a user says "work on task X" or "pick up where I left off."

```bash
# 1. See what's available
git kb board

# 2. Checkout the task to workspace
git kb checkout tasks/my-task

# 3. Read the task document
cat .kb/workspace/tasks/my-task.md

# 4. Make changes to the workspace file as you work
# ... edit .kb/workspace/tasks/my-task.md ...

# 5. Save progress
git kb commit -m "Progress on feature implementation"
```

**Decision points:**
- If the task is `draft`, suggest setting it to `active`: `git kb set tasks/my-task status=active`
- If the task has acceptance criteria, work through them in order
- Commit frequently — progress is visible to other agents and survives restarts

**Expected output from `git kb board`:**
```
+--------------------+--------------------+--------------------+
| DRAFT              | ACTIVE             | COMPLETED          |
+--------------------+--------------------+--------------------+
| tasks/feature-3    | tasks/feature-1    | tasks/feature-0    |
| tasks/feature-4    | tasks/feature-2    |                    |
+--------------------+--------------------+--------------------+
```

---

## 2. Investigate a Bug with Code Intelligence

Use when a user reports a bug or says "something is wrong with X."

```bash
# 1. Find the relevant symbols
git kb symbols "authenticate"

# 2. Find callers — who touches this code?
git kb callers "src/auth.rs::authenticate"

# 3. Check blast radius — what else could be affected?
git kb impact src/auth.rs

# 4. Look at callees — what does the function depend on?
git kb callees "src/auth.rs::authenticate"
```

**Decision points:**
- If `git kb symbols` returns nothing, code may not be indexed yet. Run `git kb index .` first.
- If there are many callers (10+), the bug may have wide impact — flag this to the user.
- Use `git kb callers --depth 1` to see transitive callers (callers of callers).

**Expected output from `git kb callers`:**
```
Callers of src/auth.rs::authenticate (3 direct):
  src/routes/login.rs:45      handle_login()
  src/middleware/auth.rs:22    verify_request()
  tests/auth_test.rs:15       test_authenticate()
```

---

## 3. Create and Complete a Task

Use when a user says "create a task for X" or "track this work."

```bash
# 1. Create the task
git kb create task --title "Fix authentication timeout"

# 2. Check out to edit
git kb checkout tasks/fix-authentication-timeout

# 3. Edit the workspace file to add details:
#    - Acceptance criteria (checkboxes)
#    - Implementation notes
#    - Related documents
# ... edit .kb/workspace/tasks/fix-authentication-timeout.md ...

# 4. Commit the task definition
git kb commit -m "Define task with acceptance criteria"

# 5. Set to active when starting work
git kb set tasks/fix-authentication-timeout status=active

# 6. Work through implementation...

# 7. When done, update the document with completion evidence:
#    - Check off acceptance criteria: - [x] Criterion
#    - Add commit hashes
#    - Add test results
git kb checkout tasks/fix-authentication-timeout
# ... edit to add completion evidence ...
git kb commit -m "Complete task with evidence"

# 8. Mark as completed
git kb set tasks/fix-authentication-timeout status=completed
```

**Decision points:**
- Never mark a task `completed` without updating the document body first
- If you discover new work during implementation, add it to the acceptance criteria before continuing
- Link related code commits in the document body

**Task document structure:**
```markdown
---
title: Fix authentication timeout
type: task
status: active
priority: high
---

## Overview
What this task accomplishes.

## Acceptance Criteria
- [ ] Timeout increased to 30s
- [ ] Retry logic added
- [ ] Tests updated

## Progress
- 2026-02-17: Started investigation, found root cause in auth.rs:45
```

---

## 4. Load Project Context

Use at the start of a session or when the user asks "what's the current state?"

```bash
# 1. See what's active
git kb board

# 2. Load the active context document
git kb show context/overridable/active

# 3. Check recent progress
git kb show context/overridable/progress

# 4. List all context documents for deeper understanding
git kb list --type context --all

# 5. Load specific context as needed
git kb show context/immutable/architecture
git kb show context/immutable/patterns
git kb show context/extensible/tech
```

**Decision points:**
- If `context/overridable/active` doesn't exist, the KB may not have context documents set up. Suggest creating them.
- Start with `active` context (what's happening now), then load `architecture` and `patterns` only if needed for the current task.

---

## 5. Before Refactoring

Use when the user wants to rename, move, or change a function/type signature.

```bash
# 1. Find the symbol
git kb symbols "processEvent"

# 2. Get ALL callers (these will break if you change the signature)
git kb callers "src/events.rs::processEvent"

# 3. Get transitive callers (callers of callers)
git kb callers "src/events.rs::processEvent" --depth 1

# 4. Check file-level blast radius
git kb impact src/events.rs

# 5. Check what this function calls (dependencies)
git kb callees "src/events.rs::processEvent"
```

**Decision points:**

| Callers | Risk | Action |
|---------|------|--------|
| 0-2, same module | Low | Proceed |
| 3-10, multiple modules | Medium | Update all call sites carefully |
| 10+ or public API | High | Confirm with user first |

**Update order:** Start with leaf callers (those with no further dependents), work inward. Update tests alongside production code.

**Expected output from `git kb impact`:**
```
Impact analysis for src/events.rs:
  Direct dependents: 5 files
  Transitive dependents: 12 files
  Symbols affected: 18

  src/handlers/webhook.rs    (3 symbols)
  src/handlers/stream.rs     (2 symbols)
  src/services/processor.rs  (4 symbols)
  tests/events_test.rs       (5 symbols)
  tests/integration_test.rs  (4 symbols)
```

---

## 6. Find and Remove Dead Code

Use when the user says "clean up unused code" or "find dead code."

```bash
# 1. Find all dead code
git kb dead

# 2. Or scope to a specific file
git kb dead --file src/legacy.rs

# 3. For each candidate, verify it's truly unused:
git kb callers "src/legacy.rs::oldFunction"
# If callers returns 0 results, it's safe to remove

# 4. Remove the dead code from source files

# 5. Re-index after cleanup
git kb index .
```

**Decision points:**
- `git kb dead` may include test helpers, CLI entry points, or trait implementations that appear uncalled but are used at runtime. Exclude test functions with `git kb dead` (without `--include-tests`).
- Always verify with `git kb callers` before deleting — the dead code detector uses static analysis and may miss dynamic dispatch.
- Re-index after removal so the call graph stays accurate.

**Expected output from `git kb dead`:**
```
Potentially dead code (12 symbols with 0 callers):
  src/legacy.rs:15       fn old_handler()          function
  src/legacy.rs:45       fn deprecated_parse()     function
  src/utils.rs:100       fn unused_helper()        function
  src/models.rs:200      struct OldConfig          struct
```
