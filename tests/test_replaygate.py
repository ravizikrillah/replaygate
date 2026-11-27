"""Tests for ReplayGate cassette recording, deterministic replay, and scoring."""

from __future__ import annotations

import json
from pathlib import Path

from replaygate.cli import main as cli_main
from replaygate.vcr import ReplayVCR


def test_record_replay_and_divergence_detection(tmp_path: Path) -> None:
    vcr = ReplayVCR(tmp_path, session_id="t1")
    vcr.init(reset=True)
    vcr.record("read_file", {"path": "a.py"}, result={"lines": 10}, ground_passed=True)
    vcr.record("pytest", {"q": True}, result="4 passed", exit_code=0, ground_passed=True)

    r1 = vcr.replay_next("read_file", {"path": "a.py"})
    assert r1.matched and r1.code == "REPLAY_HIT"
    assert r1.result == {"lines": 10}

    # Divergent args should be flagged
    r_div = vcr.replay_next("pytest", {"q": False})
    assert not r_div.matched and r_div.code == "REPLAY_DIVERGENCE"

    # Matching args succeed
    r2 = vcr.replay_next("pytest", {"q": True})
    assert r2.matched and r2.result == "4 passed"

    # Exhausted cassette
    r_end = vcr.replay_next("pytest", {"q": True})
    assert not r_end.matched and r_end.code == "CASSETTE_EXHAUSTED"


def test_reliability_score_and_cli(tmp_path: Path, capsys) -> None:
    assert cli_main(["init", "--repo", str(tmp_path), "--session", "s1"]) == 0
    assert (
        cli_main(
            [
                "record",
                "--repo",
                str(tmp_path),
                "--session",
                "s1",
                "--tool",
                "edit_file",
                "--args",
                '{"path": "x.py"}',
                "--result",
                '"ok"',
                "--ground-passed",
                "true",
            ]
        )
        == 0
    )
    capsys.readouterr()
    assert cli_main(["score", "--repo", str(tmp_path), "--session", "s1"]) == 0
    report = json.loads(capsys.readouterr().out)
    assert report["total_steps"] == 1
    assert report["reliability_score"] == 1.0
