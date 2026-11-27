# ReplayGate

**Deterministic Agent VCR, Trajectory Diff & Reliability Harness.**

`ReplayGate` records AI agent tool trajectories (args, outputs, `git write-tree` hashes, rollback flags, and `GroundGate` verification outcomes) into JSONL cassettes so you can:

1. **Replay Deterministically (`ReplayVCR`)**: Re-run an agent against a recorded cassette without touching external APIs or mutating state, flagging `REPLAY_DIVERGENCE` whenever a new prompt/model diverges.
2. **Score Reliability (`score`)**: Compute deterministic reliability metrics (`total_steps`, `failed_steps`, `rollback_count`, `ground_passes`, `reliability_score`).

## Installation

### Zero-Install with `uvx` (Recommended)

```bash
uvx --from git+https://github.com/ravizikrillah/replaygate.git replaygate --help
```

### Local Clone

```bash
cd replaygate
uv venv
uv pip install -e ".[dev]"
uv run pytest -v
```

## Quickstart

```bash
uv run replaygate init --repo . --session sess-01
uv run replaygate record --repo . --session sess-01 --tool pytest --args '{"q": true}' --result '"4 passed"'
uv run replaygate score --repo . --session sess-01
```

## Installing the Agent Skill

```bash
npx skills add ravizikrillah/replaygate
```

Or locally:

```bash
chmod +x install-skill.sh
./install-skill.sh
```

## License

MIT
