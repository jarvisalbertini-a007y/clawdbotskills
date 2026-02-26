---
name: orchestrator
description: "Long-running task automation framework. Use when: (1) tasks take >30s, (2) multi-step workflows with dependencies, (3) parallel execution needed, (4) you want instant response while work happens in background. NOT for: quick edits (<10s), single-shot commands, or simple tool calls."
metadata:
  openclaw:
    emoji: "🔁"
    requires:
      anyBins: ["python3"]
---

# Orchestrator

Turn blocking operations into background daemons with instant response + completion callbacks.

## The Problem

Agents block on long tasks. You wait. Can't do anything else.

**Before:**
```
You: "Analyze this large dataset"
Agent: *analyzing... analyzing... analyzing...* (5 minutes)
You: 😴 *can't ask anything else*
```

**After:**
```
You: "Analyze this large dataset"
Agent: "✅ Started loop-001" (0.1 seconds)
You: "What's the weather?" *continues working*
Agent: "Sunny, 72°F"
Loop: *analyzing in background...*
Agent: "🔔 Analysis complete! [results]"
```

## Quick Start

### 1. Create a loop

```bash
cd ~/clawd
python3 orchestrator/create_loop.py \
  --id data-analysis \
  --mission "Process multiple datasets in parallel" \
  --tasks '[
    {"id": "t1", "name": "Analyze dataset A", "worker": "claude", "command": "Summarize trends in dataset A"},
    {"id": "t2", "name": "Analyze dataset B", "worker": "claude", "command": "Summarize trends in dataset B"}
  ]'
```

This creates `~/clawd/loops/data-analysis/` with:
- `manifest.json` — loop state + config
- `inbox.jsonl` — commands from you → loop
- `outbox.jsonl` — events from loop → you
- `context.md` — mission + context layers

### 2. Start the loop

```bash
python3 orchestrator/launcher.py start data-analysis
```

Loop runs as independent daemon. You can close terminal, agent can restart, loop keeps running.

### 3. Monitor progress

```bash
# Check status
python3 orchestrator/launcher.py status data-analysis

# Read manifest
cat ~/clawd/loops/data-analysis/manifest.json | jq '.status, .tasks[].status'

# Watch outbox (live feed)
tail -f ~/clawd/loops/data-analysis/outbox.jsonl
```

### 4. Add tasks dynamically

```bash
echo '{"type": "ADD_TASK", "task": {"id": "t3", "name": "Check API status", "worker": "shell", "command": "curl https://api.example.com/health"}}' \
  >> ~/clawd/loops/data-analysis/inbox.jsonl
```

### 5. Stop the loop

```bash
python3 orchestrator/launcher.py stop data-analysis
```

## Core Concepts

### Protocol: JSONL Files

Communication happens via append-only JSONL files. Simple, debuggable, crash-safe.

**Inbox** (you → loop):
- `START` — begin execution
- `ADD_TASK` — add new task
- `CANCEL` — cancel a task
- `DECIDE` — answer a NEED_DECISION question
- `SHUTDOWN` — graceful stop

**Outbox** (loop → you):
- `TASK_STARTED` — task began
- `TASK_DONE` — task completed (success/fail)
- `PROGRESS` — update from running task
- `NEED_DECISION` — loop needs your input
- `ERROR` — something broke
- `ALL_DONE` — all tasks complete

### Workers

Four types of workers execute tasks:

| Worker | Use For | Example |
|--------|---------|---------|
| `shell` | Shell commands, scripts | `docker system df`, `git status` |
| `opencode` | Code editing, builds | `opencode run "Fix bug #123"` |
| `claude` | Analysis, research, writing | "Summarize this dataset" |
| `python` | Inline Python scripts | Quick calculations, JSON processing |

Each worker runs in a subprocess with timeout + retry support.

### Context Layers

Context flows through 4 layers (L0 → L3):

| Layer | Purpose | Example |
|-------|---------|---------|
| **L0** | Project overview | "Data Processing Pipeline" |
| **L1** | Loop mission | "Build 8-deliverable pipeline" |
| **L2** | Progress log | Auto-accumulated from completed tasks |
| **L3** | Task-specific | Individual task instructions |

**L2 auto-accumulation:**
Each completed task adds:
- Task name + status
- Key outputs (stdout snippets, file changes)
- Decisions made

Later tasks see earlier results automatically — no manual context passing.

### Sub-Agents (auto_judge)

When `auto_judge: true`, loop delegates decisions to sub-agents before escalating to you:

| Role | Model | Purpose |
|------|-------|---------|
| **JUDGE** | sonnet | Simple yes/no decisions |
| **LOG_ANALYST** | gemini | Parse logs, extract errors |
| **REVIEWER** | sonnet | Code review, validation |
| **REPORTER** | gemini | Summarize results |

**Decision flow:**
1. Task encounters `NEED_DECISION`
2. Loop asks JUDGE sub-agent first
3. If JUDGE is confident → proceed
4. If JUDGE is uncertain → escalate to you

Saves your attention for hard problems.

## Advanced Features

### Dependencies (DAG Execution)

Tasks can depend on other tasks. Loop builds a dependency graph and executes in order.

```yaml
tasks:
  - id: fetch
    name: "Fetch data"
    worker: shell
    command: "curl https://api.example.com/data > data.json"

  - id: analyze
    name: "Analyze data"
    worker: python
    command: |
      import json
      data = json.load(open('data.json'))
      print(f"Found {len(data)} records")
    depends_on:
      - fetch  # Waits for 'fetch' to complete

  - id: report
    name: "Generate report"
    worker: claude
    command: "Summarize the analysis results"
    depends_on:
      - analyze
```

**Parallel execution:** Tasks without dependencies run concurrently (up to `max_concurrent_workers`).

### Validation

Tasks can validate their own output:

```yaml
- id: build
  name: "Build Docker image"
  worker: shell
  command: "docker build -t myapp ."
  validate:
    worker: shell
    command: "docker images myapp:latest --format '{{.Size}}' | grep -v '0B'"
```

If validation fails, loop marks task as failed and optionally retries.

### Retry & Timeout

```yaml
- id: flaky-api
  name: "Call flaky API"
  worker: shell
  command: "curl https://flaky.example.com/data"
  timeout: 30      # Seconds
  retry: 3         # Attempts
  on_fail: warn    # continue | warn | abort (default: abort)
```

### Dynamic Task Management

Add tasks mid-flight:

```bash
# Add a new task
echo '{"type": "ADD_TASK", "task": {...}}' >> inbox.jsonl

# Cancel a running/pending task
echo '{"type": "CANCEL", "task_id": "t5"}' >> inbox.jsonl

# Update a pending task
echo '{"type": "UPDATE_TASK", "task_id": "t3", "updates": {"timeout": 120}}' >> inbox.jsonl
```

Loop processes inbox events every 3 seconds.

## YAML Config Reference

Full task spec:

```yaml
id: unique-task-id          # Required: unique identifier
name: "Human-readable name" # Required: for logs/reports
worker: shell               # Required: shell | opencode | claude | python
command: "echo hello"       # Required: what to execute
workdir: ~/project          # Optional: working directory (default: loop dir)
timeout: 300                # Optional: seconds (default: 600)
retry: 2                    # Optional: attempts (default: 0)
depends_on:                 # Optional: list of task IDs
  - other-task-id
validate:                   # Optional: validation step
  worker: shell
  command: "test -f output.txt"
on_fail: abort              # Optional: abort | warn | continue
model: "openai/o3"          # Optional: for 'claude' worker (default: sonnet)
```

Top-level loop config:

```yaml
mission: "High-level goal"  # Optional but recommended
max_concurrent_workers: 4   # Optional (default: 3)
auto_judge: true            # Optional (default: false)
notify_on_complete: true    # Optional: wake agent when done
context_layers:             # Optional: structured context
  L0_PROJECT: "Project name"
  L1_MISSION: "Loop mission"
```

## Examples

See `examples/` directory:
- **simple.yaml** — Two parallel checks (holidays + disk) — proven in loop-pilot-001
- **stress-test.yaml** — 10 tasks with various delays — proven in loop-stress-001

Load an example:

```bash
python3 orchestrator/create_loop.py --from-yaml examples/simple.yaml --id my-loop
python3 orchestrator/launcher.py start my-loop
```

## Troubleshooting

### Loop doesn't wake agent when done

**Symptom:** Tasks complete but no completion notification.

**Cause:** `openclaw system event` command bug (sends doctor output instead of event).

**Workaround:** Check `outbox.jsonl` manually:
```bash
tail ~/clawd/loops/<id>/outbox.jsonl | grep ALL_DONE
```

Track: https://github.com/openclaw/openclaw/issues/XXXX

### Task fails immediately

**Debug:**
1. Check task status: `jq '.tasks[] | select(.id=="t1")' manifest.json`
2. Read worker logs: `cat workers/t1.log`
3. Check outbox: `grep '"task_id":"t1"' outbox.jsonl`

Common causes:
- Timeout too short
- Missing dependencies (command not found)
- Wrong workdir (file paths broken)

### Loop zombie (runs forever)

**Kill the daemon:**
```bash
python3 orchestrator/launcher.py stop <id>
# If that fails:
cat ~/clawd/loops/<id>/.pid | xargs kill -9
```

### Sub-agent judgment is wrong

Turn off auto_judge and handle decisions manually:

```bash
# In manifest.json, set:
"auto_judge": false
```

Loop will escalate all NEED_DECISION events to you via outbox.

## Best Practices

1. **Start small** — Test with 2-3 tasks before building complex pipelines
2. **Use dependencies** — Don't rely on task execution order (it's parallel!)
3. **Set realistic timeouts** — Allow 2-3x expected duration
4. **Validate critical steps** — Add validation for builds, deployments, API calls
5. **Monitor L2 context size** — If it grows huge, summarize completed phases
6. **One loop per workflow** — Don't reuse loop IDs (create fresh ones)

## Integration with Agent Workflow

**When agent receives a long-running request:**

1. Agent creates loop (0.1s)
2. Agent replies: "✅ Started loop-XXX, running in background"
3. User continues working (agent responsive)
4. Loop sends wake event when done
5. Agent reports results

**Agent turn is minimal:**
- Write inbox.jsonl (add tasks)
- Read manifest.json (check status)
- NO polling, NO sleep, NO blocking

**Loop handles:**
- Task execution
- Dependency resolution
- Retries
- Sub-agent consultation
- Wake events

## Architecture

```
┌─────────────────┐
│  Agent Session  │  ← Responds instantly
└────────┬────────┘
         │ Creates loop
         ↓
┌─────────────────┐
│   Loop Daemon   │  ← Runs independently
│  (launcher.py)  │
└────────┬────────┘
         │ Spawns workers
         ↓
    ┌────────┬────────┬────────┐
    │ Shell  │ Claude │ Python │  ← Execute tasks
    └────────┴────────┴────────┘
         │
         ↓
    ┌──────────────────┐
    │ openclaw system  │  ← Wake agent
    │     event        │
    └──────────────────┘
```

**File Protocol:**
```
loops/<id>/
├── manifest.json   ← State (loop status, task statuses)
├── inbox.jsonl     ← Commands (agent → loop)
├── outbox.jsonl    ← Events (loop → agent)
├── context.md      ← Mission + layers
└── workers/        ← Task logs
    ├── t1.log
    └── t2.log
```

## Requirements

- Python 3.9+
- OpenClaw 2026.1.10+
- Standard library only (no pip installs)

Workers require their respective tools:
- `opencode` worker → OpenCode installed
- `claude` worker → Claude available via sessions_spawn
- Shell/Python workers → always available

## License

MIT — Use freely, modify as needed, share improvements.

---

**Questions? Issues?** Open a PR or issue on the skills repo.

Built with ❤️ by Storm ([@jshstorm](https://t.me/jshstorm))
