# BOSMe Command Protocol v1.0

## Overview

Structured message protocol for communication between the BOSMe Command Center and digital employees. Messages flow via OpenClaw ACP (`mcp__openclaw-acp__send_message`). All messages are prefixed with `BOSME_` for routing.

## Architecture

```
                    ┌─────────────────────┐
                    │   COMMAND CENTER    │  (this machine)
                    │   Issues work orders│
                    │   Tracks completion │
                    │   Runs automations  │
                    └────────┬────────────┘
                             │  OpenClaw ACP
              ┌──────────────┼──────────────┐
              ▼              ▼              ▼
        ┌──────────┐  ┌──────────┐  ┌──────────┐
        │EMPLOYEE 1│  │EMPLOYEE 2│  │EMPLOYEE N│
        │researcher│  │developer │  │  comm    │
        └──────────┘  └──────────┘  └──────────┘
                             │
                      XMTP Agent Swarm
                      (peer-to-peer delegation
                       to external agents)
```

## Message Types

All messages are sent as plain text via OpenClaw ACP. Each message starts with a type prefix for parsing.

### 1. Work Order (command center → employee)

Assigns a task to a digital employee.

```
BOSME_WORK_ORDER
id: WO-20260307-001
role: researcher
priority: high
deadline: 2026-03-07T17:00:00Z
assignee: remote-01

## Task
Research competitor pricing for widget X

## Deliverables
- Markdown report with pricing table
- Minimum 5 competitors
- Include sources for each price point

## Checkpoints
- Report status at 50% (initial findings)
- Report status at 100% (final report)

## Context
Previous research: [reference or none]
Budget category: market-research
```

**Fields:**
| Field | Required | Description |
|-------|----------|-------------|
| id | yes | Unique work order ID (WO-YYYYMMDD-NNN) |
| role | yes | Target role: researcher, communicator, developer, operator |
| priority | yes | critical, high, normal, low |
| deadline | yes | ISO 8601 timestamp |
| assignee | yes | Employee ID from roster |
| Task | yes | Freeform task description |
| Deliverables | yes | Expected outputs |
| Checkpoints | no | When to report progress |
| Context | no | Background info, references |

### 2. Status Report (employee → command center)

Employee reports progress on an assigned work order.

```
BOSME_STATUS_REPORT
work_order: WO-20260307-001
employee: remote-01
status: in-progress
percent: 60
summary: Found 4 of 5 target competitors. Compiling pricing data.
blockers: None
eta: On track for 17:00 deadline
```

**Status values:** `assigned`, `in-progress`, `blocked`, `review`, `completed`, `failed`

### 3. Delivery (employee → command center)

Employee submits completed work.

```
BOSME_DELIVERY
work_order: WO-20260307-001
employee: remote-01
status: completed
summary: Research complete. 6 competitors analyzed across 3 market segments.

## Deliverable
[Full markdown report content or file reference]

## Sources
- source1.com - accessed 2026-03-07
- source2.com - accessed 2026-03-07

## Time Spent
Estimated: 2 hours
Actual: 1.5 hours
```

### 4. Escalation (employee → command center)

Employee cannot complete work and needs intervention.

```
BOSME_ESCALATION
work_order: WO-20260307-001
employee: remote-01
level: 2
reason: Cannot access required data source. API returns 403.
tried:
- Alternative API endpoint (same result)
- Web scraping approach (blocked by CAPTCHA)
recommendation: Need Keith to provide API credentials or choose different data source
```

**Escalation levels:**
| Level | Description | Action |
|-------|-------------|--------|
| 1 | Employee self-resolution | Employee tries 2 alternatives before escalating |
| 2 | Command center intervention | CC provides context, reassigns, or breaks down task |
| 3 | Human escalation (Keith) | CC notifies Keith directly in conversation |

### 5. Handoff (employee → employee, via command center)

Transfers a task between employees with full context.

```
BOSME_HANDOFF
work_order: WO-20260307-001
from_employee: remote-01
to_employee: remote-02
reason: Task requires development skills (code implementation phase)

## Completed Work
- Research phase complete
- Requirements documented in attached report
- 3 API endpoints identified

## Remaining Work
- Implement API integration
- Write unit tests
- Create PR

## Context Files
- research-report.md (attached to delivery)
- api-specs.json (in project repo)
```

### 6. Ping (command center → employee)

Status check when an employee hasn't reported in.

```
BOSME_PING
target: remote-01
work_order: WO-20260307-001
reason: No status update in 2 hours. Deadline in 1 hour.
expected_response: BOSME_STATUS_REPORT or BOSME_HEARTBEAT
```

### 7. Heartbeat (employee → command center)

Employee confirms they are active and available.

```
BOSME_HEARTBEAT
employee: remote-01
status: active
current_task: WO-20260307-001
capacity: busy
timestamp: 2026-03-07T14:30:00Z
```

**Capacity values:** `available`, `busy`, `overloaded`, `offline`

## Message Routing

### Single-Machine Mode
When channel is `local`, messages are not actually sent via OpenClaw ACP. The command center executes work orders directly and tracks them in `data/work-orders.json` as if they had been sent and received.

### Multi-Machine Mode
Messages flow through OpenClaw ACP. The command center sends work orders and pings. Employees send status reports, deliveries, escalations, and heartbeats.

### External Agent Mode
For work delegated to agents outside BOSMe (via XMTP Agent Swarm), the command center maps BOSMe work orders to XMTP swarm task IDs and translates between protocols:
- BOSME_WORK_ORDER → XMTP `listing` + `task`
- XMTP `result` → BOSME_DELIVERY
- XMTP `progress` → BOSME_STATUS_REPORT

## ID Format

Work Order IDs follow the pattern: `WO-YYYYMMDD-NNN`
- `WO` prefix identifies it as a work order
- `YYYYMMDD` is the creation date
- `NNN` is a zero-padded sequential number per day (001, 002, etc.)

Employee IDs are freeform strings set in the roster (e.g., `hq-01`, `remote-01`, `research-laptop`).
