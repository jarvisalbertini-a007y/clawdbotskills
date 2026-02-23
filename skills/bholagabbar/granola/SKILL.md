---
name: granola
description: Access Granola AI meeting notes via MCP over Streamable HTTP with OAuth. Query meetings with natural language, list by date range, get full details, and pull verbatim transcripts. Use when the user asks about meeting notes, what was discussed, action items, decisions, or anything from their Granola meetings. Requires mcporter CLI and browser-based OAuth sign-in to Granola.
homepage: https://granola.ai
metadata: {"openclaw":{"emoji":"🥣","requires":{"bins":["mcporter"]}}}
---

# Granola MCP

Access [Granola](https://granola.ai) meeting notes via MCP (Streamable HTTP + OAuth).

## Prerequisites

- [mcporter](https://github.com/steipete/mcporter) CLI installed (`npm i -g mcporter`)
- A Granola account with meeting notes

## Setup

### 1. Add the MCP server

```bash
mcporter config add granola --url https://mcp.granola.ai/mcp
```

### 2. Authenticate via OAuth

Granola uses browser-based OAuth (no API keys). The automated flow:

```bash
# Run the OAuth script (opens browser for Granola sign-in)
bash {baseDir}/scripts/oauth_setup.sh
```

This will:
- Register a dynamic OAuth client with Granola
- Open your browser for sign-in
- Capture the tokens and configure mcporter automatically

### 3. Verify

```bash
mcporter list granola --schema
```

You should see 4 tools listed.

## Tools

```
granola.query_granola_meetings  query=<string> [document_ids=<uuid[]>]
granola.list_meetings           [time_range=this_week|last_week|last_30_days|custom] [custom_start=<ISO>] [custom_end=<ISO>]
granola.get_meetings            meeting_ids=<uuid[]>  (max 10)
granola.get_meeting_transcript  meeting_id=<uuid>
```

## Usage

- For open-ended questions ("what did we discuss about X?"), use `query_granola_meetings`
- For listing meetings in a range, use `list_meetings`
- For full details on specific meetings, use `get_meetings` with IDs from list results
- For exact quotes or verbatim content, use `get_meeting_transcript`

Prefer `query_granola_meetings` over list+get for natural language questions.

Responses include citation links (e.g. `[[0]](url)`). Preserve these in replies so the user can verify against original notes.

## Token Refresh

Access tokens expire every 6 hours. Set up auto-refresh:

```bash
# Manual refresh
bash {baseDir}/scripts/refresh_token.sh

# Cron (every 5 hours)
0 */5 * * * bash {baseDir}/scripts/refresh_token.sh >> /tmp/granola_refresh.log 2>&1
```

If a call fails with 401, run `refresh_token.sh` and retry. If refresh fails, re-run `oauth_setup.sh`.

## Config Files

After setup, credentials are stored in your mcporter config directory:
- `config/mcporter.json` — MCP server config with bearer token
- `config/granola_oauth.json` — OAuth credentials (client_id, refresh_token, token_endpoint)
