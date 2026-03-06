---
name: adam-framework
description: 5-layer persistent memory and coherence architecture for OpenClaw agents. Solves AI amnesia and within-session drift. Built and validated over 353 sessions on a live business. No CS degree required.
---

# Adam Framework

**AI Amnesia â€” Solved. Within-Session Coherence Degradation â€” Solved.**

The Adam Framework is a 5-layer persistent memory architecture for OpenClaw agents, developed over 8 months across 353 sessions and 6,619 message turns by a non-coder running a live business on consumer hardware.

## What It Solves

- **AI Amnesia** â€” your agent wakes up blank every session, forcing you to re-explain context, projects, and goals that should already be known
- **Within-Session Drift** â€” as a session accumulates context, the model's reasoning consistency quietly degrades before compaction triggers

## The 5 Layers

| Layer | Component | What It Does |
|-------|-----------|--------------|
| 1 | Vault injection via SENTINEL | Identity files loaded at every boot. Agent wakes up knowing who it is. |
| 2 | memory-core plugin | Live memory search mid-session via memory_search / memory_get tools |
| 3 | Neural graph (nmem_context) | Associative recall â€” 7,219+ neurons, 29,291+ synapses. Concepts link to concepts. |
| 4 | Nightly reconciliation | Gemini merges daily logs into CORE_MEMORY.md while you sleep. Nothing lost. |
| 5 | Coherence monitor | Scratchpad dropout detector â€” fires re-anchor into BOOT_CONTEXT.md before drift causes damage |

## Setup

Two paths:

**Path 1 â€” You do it yourself (30â€“60 min)**
Read [SETUP_HUMAN.md](https://github.com/strangeadvancedmarketing/Adam/blob/master/SETUP_HUMAN.md). Written in plain English, no technical background assumed.

**Path 2 â€” Let your agent handle it**
Paste [SETUP_AI.md](https://github.com/strangeadvancedmarketing/Adam/blob/master/SETUP_AI.md) into your agent's chat. It asks 8 questions and does the install.

## Prerequisites

- OpenClaw already running with a model
- Python 3.10+
- mcporter: `npm install -g mcporter`
- NVIDIA Developer free tier API key (Kimi K2.5, 131K context, free)
- Gemini API key (free) for nightly sleep cycle

## The Key Insight

> **The memory is in the files. The model is just the reader.**

When the system was completely wiped and rebuilt, the agent came back online with full continuity because the identity files survived. Swap the LLM, keep the Vault â€” memory persists.

## Links

- **Repo:** https://github.com/strangeadvancedmarketing/Adam
- **Live site:** https://strangeadvancedmarketing.github.io/Adam/
- **Interactive proof (353 sessions):** https://strangeadvancedmarketing.github.io/Adam/showcase/ai-amnesia-solved.html
- **Full setup guide:** https://github.com/strangeadvancedmarketing/Adam/blob/master/SETUP_HUMAN.md