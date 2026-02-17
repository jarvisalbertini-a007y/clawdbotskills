# GitKB CLI Reference

Complete command reference for `git kb`. All commands use the `git kb <command>` syntax (space, not hyphen).

## Environment Variables

| Variable | Purpose |
|----------|---------|
| `GITKB_ROOT` | Override KB root discovery (skips upward `.kb/` search) |
| `GITKB_AGENT_ID` | Agent identifier — auto-appended to commit messages for traceability |

## Global Flags

These flags work on all commands:

| Flag | Purpose |
|------|---------|
| `-v, --verbose` | Enable verbose output |
| `-q, --quiet` | Suppress non-essential output |
| `--color <auto\|always\|never>` | Color output mode (default: auto) |
| `--log-format <pretty\|compact\|json>` | Log format (default: pretty) |
| `-h, --help` | Print help |
| `-V, --version` | Print version |

## JSON Output Flags

**Important:** The JSON flag varies by command. This table shows the correct flag for each.

| Flag | Commands |
|------|----------|
| `--json` | `symbols`, `show`, `board`, `create`, `init`, `checkout`, `commit`, `status`, `set`, `rm`, `mv`, `link`, `unlink`, `log`, `stash`, `reset`, `clear`, `graph`, `index`, `refs`, `callers`, `callees` |
| `--format json` | `list`, `search`, `export` |
| `-o json` or `--format json` | `impact`, `dead` |

---

## Setup & Initialization

### `git kb init`
Initialize a new knowledge base in the current directory.

```
Usage: git kb init [OPTIONS]
```

| Option | Purpose |
|--------|---------|
| `--remote <URL>` | Configure remote for sync |
| `--org <ORG>` | Organization namespace |
| `--name <NAME>` | Display name for this KB |
| `--no-verify` | Skip remote connectivity check |

### `git kb service`
Manage the background daemon (file watching, auto-indexing).

```
Usage: git kb service <start|stop|status|restart>
```

| Subcommand | Purpose |
|------------|---------|
| `start` | Start daemon (add `--background` for detached mode) |
| `stop` | Stop daemon |
| `status` | Check if daemon is running |
| `restart` | Restart daemon |

### `git kb index`
Index source code symbols from files (required for code intelligence).

```
Usage: git kb index [OPTIONS] [PATHS...]
```

| Option | Purpose |
|--------|---------|
| `[PATHS...]` | Paths to index (default: current directory) |
| `--force` | Reindex even if content unchanged |
| `--dry-run` | Show what would be indexed |
| `--prune` | Remove symbols for deleted files |
| `--language <LANG>` | Only index files of this language |
| `--include-deps` | Include `target/`, `node_modules/`, etc. |

Respects `.gitignore` and `.gitkbignore` for exclusions.

---

## Document Operations

### `git kb create`
Create a new document.

```
Usage: git kb create [TYPE] [OPTIONS]
```

| Option | Purpose |
|--------|---------|
| `[TYPE]` | Document type: `task`, `spec`, `note`, `decision`, `reference` (positional or `--type`) |
| `--title <TITLE>` | Title (opens $EDITOR if omitted) |
| `--body <BODY>` | Body content (requires `--title`) |
| `--status <STATUS>` | Initial status (default: `draft`) |
| `--priority <PRIORITY>` | Priority: `high`, `medium`, `low` (default: `medium`) |
| `--tags <TAGS>` | Comma-separated tags |
| `--slug <SLUG>` | Explicit slug (overrides title-based generation) |
| `--parent <PARENT>` | Parent document slug |
| `--template <TEMPLATE>` | Template to use |

### `git kb list`
List documents with filtering.

```
Usage: git kb list [TYPE] [OPTIONS]
```

| Option | Purpose |
|--------|---------|
| `[TYPE]` | Filter by type (positional or `--type`) |
| `--status <STATUS>` | Filter by status |
| `--priority <PRIORITY>` | Filter by priority |
| `--tags <TAGS>` | Filter by tags (comma-separated) |
| `--path <PATH>` | Filter by path prefix |
| `--limit <N>` | Max results (default: 20) |
| `--all` | Show all results (no limit) |
| `--format <table\|json\|ids>` | Output format (default: `table`) |

### `git kb show`
Display one or more documents.

```
Usage: git kb show [OPTIONS] <OBJECT>...
```

| Option | Purpose |
|--------|---------|
| `<OBJECT>...` | Slugs, IDs, commit hashes, or `slug@version` |
| `--json` | Output as JSON |
| `--related` | Include related document summaries |
| `--no-body` | Metadata only |

### `git kb search`
Full-text search across documents.

```
Usage: git kb search [OPTIONS] <QUERY>
```

| Option | Purpose |
|--------|---------|
| `<QUERY>` | Search query (searches title, content, tags) |
| `--limit <N>` | Max results (default: 20) |
| `--type <TYPE>` | Filter by document type |
| `--format <table\|json\|slugs>` | Output format (default: `table`) |
| `--hybrid` | Combine keyword + vector search |

### `git kb rm`
Delete documents.

```
Usage: git kb rm <PATHSPEC>...
```

### `git kb set`
Quick metadata update (modifies workspace, commit separately).

```
Usage: git kb set <PATHSPEC> <FIELD=VALUE>...
```

Fields: `status`, `priority`, `tags`, `assignee`, `title`.

Example: `git kb set tasks/my-task status=active priority=high`

### `git kb mv`
Move or rename a document.

```
Usage: git kb mv <SOURCE> <DEST> [--force]
```

---

## Workspace Operations

The workspace (`.kb/workspace/`) is an ephemeral editing surface. The database is the source of truth.

### `git kb checkout`
Materialize documents to workspace for editing.

```
Usage: git kb checkout [OPTIONS] [PATHSPEC...]
```

| Option | Purpose |
|--------|---------|
| `[PATHSPEC...]` | Slugs, IDs, or glob patterns (e.g., `'tasks/*'`) |
| `--type <TYPE>` | Checkout all of a type |
| `--status <STATUS>` | Checkout by status |
| `--force` | Discard uncommitted changes |
| `--flat` | All files in workspace root |

### `git kb status`
Show pending workspace changes.

```
Usage: git kb status
```

### `git kb diff`
Show line-level diffs between workspace and database.

```
Usage: git kb diff
```

### `git kb commit`
Save workspace changes to database.

```
Usage: git kb commit [OPTIONS] [PATHSPEC...]
```

| Option | Purpose |
|--------|---------|
| `-m, --message <MSG>` | Commit message (opens $EDITOR if omitted) |
| `--close` | Remove files from workspace after commit |
| `--amend` | Amend previous commit |
| `[PATHSPEC...]` | Specific slugs/globs to commit (default: all) |

### `git kb stash`
Stash workspace changes.

```
Usage: git kb stash <push|pop|list|show|drop|clear> [OPTIONS]
```

### `git kb reset`
Discard workspace changes.

```
Usage: git kb reset [PATHSPEC...]
```

### `git kb clear`
Remove documents from workspace (without discarding — just removes the files).

```
Usage: git kb clear [OPTIONS] [PATHSPEC...]
```

| Option | Purpose |
|--------|---------|
| `--force` | Clear even with uncommitted changes |
| `--dry-run` | Show what would be cleared |

---

## Code Intelligence

**Prerequisite:** Code must be indexed first with `git kb index .`

### `git kb symbols`
Query indexed code symbols.

```
Usage: git kb symbols [OPTIONS] [QUERY]
```

| Option | Purpose |
|--------|---------|
| `[QUERY]` | Search by name (positional argument) |
| `--file <FILE>` | Filter by file path |
| `--kind <KIND>` | Filter by kind: `function`, `method`, `struct`, `class`, etc. |
| `--language <LANG>` | Filter by language: `rust`, `python`, `typescript`, etc. |
| `--limit <N>` | Max results (default: 50) |
| `--body` | Show full symbol bodies |
| `--count` | Count only |
| `--json` | JSON output |

### `git kb callers`
Find all callers of a function/method.

```
Usage: git kb callers [OPTIONS] <SYMBOL>
```

| Option | Purpose |
|--------|---------|
| `<SYMBOL>` | Symbol name or `file::name` identifier |
| `--depth <N>` | Traversal depth (default: 0 = direct only) |
| `--limit <N>` | Max results (default: 50) |

### `git kb callees`
Find functions/methods called by a symbol.

```
Usage: git kb callees [OPTIONS] <SYMBOL>
```

Same options as `callers`.

### `git kb impact`
Analyze change blast radius for a file via call graph.

```
Usage: git kb impact [OPTIONS] <FILE_PATH>
```

| Option | Purpose |
|--------|---------|
| `<FILE_PATH>` | File to analyze |
| `--depth <N>` | Traversal depth (default: 3) |
| `-o, --format <text\|json>` | Output format (default: `text`) |

### `git kb dead`
Find potentially dead code (symbols with zero callers).

```
Usage: git kb dead [OPTIONS]
```

| Option | Purpose |
|--------|---------|
| `--file <FILE>` | Scope to a specific file |
| `--kind <KIND>` | Filter by symbol kind |
| `--include-tests` | Include test functions in results |
| `--limit <N>` | Max results (default: 100) |
| `-o, --format <text\|json>` | Output format (default: `text`) |

### `git kb refs`
Find KB documents that reference a code symbol.

```
Usage: git kb refs <SYMBOL>
```

### `git kb semantic`
Semantic search across documents and code (requires embeddings).

```
Usage: git kb semantic [OPTIONS] <QUERY>
```

### `git kb embed`
Generate embeddings for documents and code.

```
Usage: git kb embed [OPTIONS]
```

---

## Relationships & Visualization

### `git kb link`
Add a document to a container with ordering.

```
Usage: git kb link --child <SLUG> --container <SLUG> [--position <N>]
```

### `git kb unlink`
Remove a document from a container.

```
Usage: git kb unlink --child <SLUG> --container <SLUG>
```

### `git kb graph`
Visualize document relationships.

```
Usage: git kb graph [OPTIONS] <SLUG>
```

| Option | Purpose |
|--------|---------|
| `--depth <N>` | Traversal depth |
| `--direction <both\|inbound\|outbound>` | Direction |

---

## Task Views

### `git kb board`
Display ASCII kanban board.

```
Usage: git kb board [OPTIONS]
```

| Option | Purpose |
|--------|---------|
| `--type <TYPE>` | Filter to specific type (default: task + incident) |
| `--tags <TAGS>` | Filter by tags |
| `--all` | Show all types, no truncation |
| `--json` | JSON output |
| `--width <N>` | Column width (default: 20) |

### `git kb context`
Get bootstrap context bundle for AI agent sessions.

```
Usage: git kb context [OPTIONS]
```

---

## History & Sync

### `git kb log`
Show commit history.

```
Usage: git kb log [OPTIONS] [PATHSPEC]
```

| Option | Purpose |
|--------|---------|
| `-n <N>` | Number of commits to show |
| `[PATHSPEC]` | Filter to specific document |

### `git kb push`
Push changes to a remote.

### `git kb pull`
Pull changes from a remote.

### `git kb conflict`
Manage sync conflicts.

---

## Maintenance

### `git kb backup`
Create full KB backup (documents + commits + stashes).

### `git kb restore`
Restore KB from backup file.

### `git kb export`
Export documents in various formats.

```
Usage: git kb export [OPTIONS]
```

| Option | Purpose |
|--------|---------|
| `--format <FORMAT>` | Export format |
| `--type <TYPE>` | Filter by type |
| `--status <STATUS>` | Filter by status |

### `git kb reindex`
Rebuild SQLite index from file store.

### `git kb verify`
Verify file store integrity.

### `git kb doctor`
Diagnose common configuration problems.

### `git kb info`
Show KB statistics and storage info.

---

## Ignore Patterns

Indexing respects two ignore files:

| File | Purpose |
|------|---------|
| `.gitignore` | Standard Git ignores — files ignored by Git are also skipped during indexing |
| `.gitkbignore` | GitKB-specific ignores — exclude files from code indexing that you still want tracked by Git |

`.gitkbignore` uses the same glob syntax as `.gitignore`. Place it in project root or any subdirectory.

Example `.gitkbignore`:
```
fixtures/          # test fixture data
*.generated.rs     # generated code
vendor/            # vendored dependencies
```
