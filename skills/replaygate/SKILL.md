---
name: replaygate
description: Use ReplayGate to record deterministic AI agent tool cassettes, replay trajectories without side effects, detect REPLAY_DIVERGENCE, and compute reliability scorecards.
---

# ReplayGate Agent Workflow

Use this skill to record agent tool sessions into reproducible cassettes and evaluate reliability across runs.

## Quick Commands

- Initialize cassette: `replaygate init --repo . --session <id>`
- Record a tool frame: `replaygate record --repo . --session <id> --tool <name> --args '<json>' --result '<json>'`
- Compute reliability score: `replaygate score --repo . --session <id>`

## Rules

1. Always record significant tool calls and `GroundGate` verification outcomes into the active session cassette.
2. During deterministic replay, if `ReplayVCR.replay_next` returns `REPLAY_DIVERGENCE`, inspect the expected vs actual step rather than calling live external endpoints.
