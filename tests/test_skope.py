"""Tests for Skope (``.skope/sessions/<id>/journal.jsonl``) session parsing."""

import json
from pathlib import Path

from ai_replay.discover import discover_sessions
from ai_replay.parser import _detect_format_from_text, detect_format, parse_session
from ai_replay.resolve_session import resolve_session_id

FIXTURE = Path(__file__).parent / "fixtures" / "skope_journal.jsonl"


def _make_workspace(root: Path, name: str = "2026-12-14-073934-snug-valley") -> Path:
    session = root / ".skope" / "sessions" / name
    session.mkdir(parents=True)
    journal = session / "journal.jsonl"
    journal.write_text(FIXTURE.read_text())
    return journal


def test_detect_skope_format():
    assert detect_format(FIXTURE) == "skope"


def test_detect_skope_does_not_collide_with_vscode_chat():
    """VS Code's journal has an integer ``kind``; skope's is a dict."""
    text = json.dumps({"kind": 0, "v": {"requests": [], "sessionId": "x"}})
    assert _detect_format_from_text(text) == "copilot-chat"


def test_skope_turns_grouped_by_user_intent():
    turns = parse_session(FIXTURE)
    assert [t["user_text"] for t in turns] == [
        "what do I have in this workspace?",
        "count the lines in main.py",
    ]
    assert [t["index"] for t in turns] == [1, 2]


def test_skope_kernel_restart_becomes_system_event():
    turns = parse_session(FIXTURE)
    assert turns[0]["system_events"] == ["Kernel restarted (session_resumed)"]


def test_skope_read_and_glob_blocks():
    blocks = parse_session(FIXTURE)[0]["blocks"]
    assert [b["kind"] for b in blocks] == ["tool_use", "tool_use", "text"]
    glob, read = blocks[0]["tool_call"], blocks[1]["tool_call"]
    assert (glob["name"], glob["input"]) == ("Glob", {"pattern": "**/*"})
    assert (read["name"], read["input"]["file_path"]) == ("Read", "pyproject.toml")
    assert read["result"] == "Read 7 of 7 lines"


def test_skope_cell_start_and_exec_merge_into_one_tool_call():
    blocks = parse_session(FIXTURE)[1]["blocks"]
    cells = [b["tool_call"] for b in blocks if b["kind"] == "tool_use"]
    assert len(cells) == 2  # started+exec pairs are not duplicated
    ok, bad = cells
    assert ok["name"] == "Bash"
    assert ok["input"]["command"] == "print(len(open('main.py').readlines()))"
    assert ok["result"] == "6" and ok["is_error"] is False
    assert bad["is_error"] is True and "ZeroDivisionError" in bad["result"]


def test_skope_agent_turn_metadata_is_ignored():
    for turn in parse_session(FIXTURE):
        assert all("input_tokens" not in json.dumps(b) for b in turn["blocks"])


def test_skope_empty_journal_has_no_turns(tmp_path):
    f = tmp_path / "journal.jsonl"
    f.write_text("")
    assert parse_session(f) == []


def test_discover_skope_via_env(tmp_path, monkeypatch):
    journal = _make_workspace(tmp_path / "ws")
    monkeypatch.setenv("SKOPE_WORKSPACES", str(tmp_path / "ws"))
    found = discover_sessions(home=tmp_path / "home")
    assert [(s.agent, s.path, s.project) for s in found] == [("Skope", journal, "ws")]
    assert found[0].summary == "what do I have in this workspace?"


def test_discover_skope_skips_empty_journals(tmp_path, monkeypatch):
    journal = _make_workspace(tmp_path / "ws")
    journal.write_text("")
    monkeypatch.setenv("SKOPE_WORKSPACES", str(tmp_path / "ws"))
    assert discover_sessions(home=tmp_path / "home") == []


def test_discover_skope_cwd_ignored_when_home_overridden(tmp_path, monkeypatch):
    _make_workspace(tmp_path / "ws")
    monkeypatch.delenv("SKOPE_WORKSPACES", raising=False)
    monkeypatch.chdir(tmp_path / "ws")
    assert discover_sessions(home=tmp_path / "home") == []
    assert len(discover_sessions()) >= 1  # real home: cwd workspace is found


def test_resolve_skope_session_by_name_fragment(tmp_path, monkeypatch):
    journal = _make_workspace(tmp_path / "ws")
    monkeypatch.setenv("SKOPE_WORKSPACES", str(tmp_path / "ws"))
    matches = resolve_session_id("snug-valley", home=tmp_path / "home")
    assert [(m.group, m.path) for m in matches] == [("Skope", journal)]
