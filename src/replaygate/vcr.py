"""Deterministic JSONL cassette recorder, replayer, and reliability scorer."""

from __future__ import annotations

import hashlib
import json
import time
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any


def _canonical_args_hash(args: dict[str, Any]) -> str:
    payload = json.dumps(args, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()[:16]


@dataclass(frozen=True)
class CassetteFrame:
    """Single deterministic step recorded in an agent session cassette."""

    seq: int
    tool: str
    args: dict[str, Any]
    args_hash: str
    result: Any
    exit_code: int = 0
    tree_hash: str = ""
    rolled_back: bool = False
    ground_passed: bool | None = None
    timestamp: float = field(default_factory=time.time)

    def to_json(self) -> str:
        return json.dumps(asdict(self), ensure_ascii=False)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> CassetteFrame:
        return cls(**data)


@dataclass(frozen=True)
class ReplayResult:
    """Result of replaying a tool call against a recorded cassette."""

    matched: bool
    code: str
    seq: int
    result: Any = None
    reason: str = ""

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class ReliabilityReport:
    """Deterministic reliability scorecard computed from a session cassette."""

    session_id: str
    total_steps: int
    failed_steps: int
    rollback_count: int
    ground_checks: int
    ground_passes: int
    reliability_score: float

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


class ReplayVCR:
    """Records and deterministically replays agent tool trajectories."""

    def __init__(self, repo_root: Path, session_id: str = "default") -> None:
        self.repo_root = repo_root.resolve()
        self.session_id = session_id
        self.cassette_path = (
            self.repo_root / ".replaygate" / "cassettes" / f"{session_id}.jsonl"
        )
        self._cursor = 0

    def init(self, reset: bool = False) -> Path:
        self.cassette_path.parent.mkdir(parents=True, exist_ok=True)
        if reset or not self.cassette_path.exists():
            self.cassette_path.write_text("", encoding="utf-8")
        self._cursor = 0
        return self.cassette_path

    def load_frames(self) -> list[CassetteFrame]:
        if not self.cassette_path.exists():
            return []
        frames: list[CassetteFrame] = []
        for raw in self.cassette_path.read_text(encoding="utf-8").splitlines():
            line = raw.strip()
            if line:
                frames.append(CassetteFrame.from_dict(json.loads(line)))
        return frames

    def record(
        self,
        tool: str,
        args: dict[str, Any],
        result: Any,
        exit_code: int = 0,
        tree_hash: str = "",
        rolled_back: bool = False,
        ground_passed: bool | None = None,
    ) -> CassetteFrame:
        self.cassette_path.parent.mkdir(parents=True, exist_ok=True)
        existing = self.load_frames()
        frame = CassetteFrame(
            seq=len(existing) + 1,
            tool=tool,
            args=args,
            args_hash=_canonical_args_hash(args),
            result=result,
            exit_code=exit_code,
            tree_hash=tree_hash,
            rolled_back=rolled_back,
            ground_passed=ground_passed,
        )
        with self.cassette_path.open("a", encoding="utf-8") as fh:
            fh.write(frame.to_json() + "\n")
        return frame

    def replay_next(self, tool: str, args: dict[str, Any]) -> ReplayResult:
        """Serve the next recorded frame if (tool, args) match; else flag divergence."""
        frames = self.load_frames()
        if self._cursor >= len(frames):
            return ReplayResult(
                matched=False,
                code="CASSETTE_EXHAUSTED",
                seq=self._cursor + 1,
                reason=f"No recorded frame at step {self._cursor + 1} for tool '{tool}'.",
            )

        expected = frames[self._cursor]
        actual_hash = _canonical_args_hash(args)
        if expected.tool != tool or expected.args_hash != actual_hash:
            return ReplayResult(
                matched=False,
                code="REPLAY_DIVERGENCE",
                seq=expected.seq,
                reason=(
                    f"Step {expected.seq} diverged: expected {expected.tool}({expected.args_hash}), "
                    f"got {tool}({actual_hash})."
                ),
            )

        self._cursor += 1
        return ReplayResult(
            matched=True,
            code="REPLAY_HIT",
            seq=expected.seq,
            result=expected.result,
            reason=f"Served deterministic replay for step {expected.seq}.",
        )

    def score(self) -> ReliabilityReport:
        """Compute deterministic reliability metrics for the recorded cassette."""
        frames = self.load_frames()
        total = len(frames)
        failed = sum(1 for f in frames if f.exit_code != 0)
        rollbacks = sum(1 for f in frames if f.rolled_back)
        g_checks = sum(1 for f in frames if f.ground_passed is not None)
        g_passes = sum(1 for f in frames if f.ground_passed is True)

        if total == 0:
            score_val = 1.0
        else:
            penalty = (failed * 0.5 + rollbacks * 0.25 + (g_checks - g_passes) * 0.5) / total
            score_val = round(max(0.0, 1.0 - penalty), 4)

        return ReliabilityReport(
            session_id=self.session_id,
            total_steps=total,
            failed_steps=failed,
            rollback_count=rollbacks,
            ground_checks=g_checks,
            ground_passes=g_passes,
            reliability_score=score_val,
        )
