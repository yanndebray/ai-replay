# ai-replay 🎬

Convert Claude Code, Cursor, Codex CLI, OpenCode, Pi, Skope, and GitHub Copilot (CLI and VS Code Chat) session transcripts to interactive HTML replays.

**▶️ [See a live demo](https://yanndebray.github.io/ai-replay/demos/replay_ses_176215e90ffeY55qHgZob6CqQd.html)** — preview what a generated replay looks like before you install anything.

> Python port of [claude-replay](https://github.com/es617/claude-replay) by es617 (original JavaScript version).

Inspired by [claude-code-transcripts](https://github.com/simonw/claude-code-transcripts) by [Simon Willison](https://simonwillison.net/) — the interactive session picker, `--gist` publishing flow, and output folder naming convention (`<agent>-<sessionID>/index.html`) are all modelled after his work.

## Installation

```bash
uv tool install ai-replay
```

## Usage

```bash
# Interactive session picker (default — runs when no arguments given)
ai-replay

# Generate HTML replay from a session file
ai-replay session.jsonl -o replay.html

# Generate from a session ID (auto-discovered)
ai-replay <session-id> -o replay.html

# Extract turns from a generated replay
ai-replay extract replay.html

# Serve replay on local HTTP server
ai-replay session.jsonl --serve --port 4000
```

### OpenCode

OpenCode stores sessions in a SQLite database rather than on-disk JSONL files,
so export a session to JSON first and pass the file to `ai-replay` (the format
is auto-detected):

```bash
opencode export <sessionID> > session.json
ai-replay session.json -o replay.html
```

OpenCode's lowercase tool names (`bash`, `read`, `write`, `edit`, …) are mapped
to their Claude Code equivalents so they render with the same diff views and
command previews. Reasoning blocks render as thinking blocks.

### Pi

[Pi](https://pi.dev) stores sessions as on-disk JSONL under
`~/.pi/agent/sessions/--<cwd>--/<timestamp>_<uuid>.jsonl` (overridable via the
`PI_CODING_AGENT_DIR` environment variable), so they are auto-discovered by the
picker and parsed automatically — no export step needed:

```bash
ai-replay <session-id> -o replay.html
```

Pi's lowercase built-in tool names (`bash`, `read`, `write`, `edit`, `grep`,
`find`, `ls`) are mapped to their Claude Code equivalents so they render with
the same diff views and command previews. `thinking` blocks render as thinking
blocks.

### Skope

Skope keeps sessions per workspace, in
`<workspace>/.skope/sessions/<id>/journal.jsonl`. The picker scans the current
directory (and its parents) plus any workspaces listed in the `SKOPE_WORKSPACES`
environment variable (`:`-separated), and sessions resolve by directory name:

```bash
ai-replay snug-valley -o replay.html
```

`user_intent` starts a turn, `agent_text` is the reply, `file_read` / `glob` render
as `Read` / `Glob` calls (the journal stores counts, not content), and each Python
cell (`cell_started` + `cell_exec`) renders as one `Bash`-style call with its
stdout/stderr as the result. Kernel restarts show as system events.

### GitHub Copilot CLI

The [GitHub Copilot CLI](https://github.com/github/copilot-cli) writes an event
log to `~/.copilot/session-state/<uuid>/events.jsonl` (overridable via the
`COPILOT_CLI_DIR` environment variable), so sessions are auto-discovered by the
picker and parsed automatically — no export step needed:

```bash
ai-replay <session-id> -o replay.html
```

The session ID is the directory UUID; a leading fragment is enough. Because
Copilot names its directories by UUID rather than by path, the project name
shown in the picker comes from the `cwd` recorded in the session's
`session.start` event.

Copilot's lowercase tool names (`bash`, `view`, `create`, `edit`, `grep`, …) are
mapped to their Claude Code equivalents so they render with the same diff views
and command previews. Reasoning (`reasoningText`) renders as thinking blocks,
and the harness's own system prompt is skipped.

### VS Code Copilot Chat

Copilot Chat inside VS Code stores each conversation as a *journal* at
`~/Library/Application Support/Code/User/workspaceStorage/<workspace>/chatSessions/<id>.jsonl`
(`%APPDATA%\Code\...` on Windows, `~/.config/Code/...` on Linux). These are
auto-discovered by the picker and listed as **Copilot Chat**, or you can pass a
file or session ID directly:

```bash
ai-replay <session-id> -o replay.html
ai-replay chatSessions/<id>.jsonl -o replay.html
```

VS Code Insiders and VSCodium are scanned too; set `VSCODE_USER_DIR` to point at
a different `User` directory. Because `workspaceStorage` directories are opaque
hashes, the project name shown in the picker is read from the workspace's
`workspace.json`. VS Code creates a journal as soon as a chat panel is opened,
so sessions with no prompt in them are skipped.

Unlike every other supported format this is not an append-only transcript: the
first line is a full snapshot and later lines are patches that set or append at
a key path, so a streamed answer typically lands on a *different* line from the
question it answers. ai-replay replays the journal to its final state before
extracting turns.

VS Code tool ids (`run_in_terminal`, `copilot_readFile`, `copilot_createFile`, …)
are mapped to their Claude Code equivalents; MCP tools keep their descriptive
id. Terminal commands use the command you typed rather than VS Code's
environment-prefixed rewrite.

> VS Code also writes a `GitHub.copilot-chat/transcripts/<id>.jsonl` in the same
> Copilot CLI event format. It is often incomplete for a live session, so prefer
> the `chatSessions/` journal.

### Interactive picker options

```bash
ai-replay pick                  # explicit invocation
ai-replay pick --limit 30       # show more sessions (default: 20)
ai-replay pick --agent codex    # filter to one agent (partial match)
```

## Options

- `-o, --output FILE`: Output HTML file (default: stdout)
- `--title TEXT`: Custom page title
- `--theme NAME`: Color theme (default: dark-knight)
- `--no-redact`: Disable automatic secret redaction
- `--open`: Open in browser after generating
- `--no-compress`: Embed raw JSON instead of compressed
- `--serve`: Serve on a local HTTP server
- `--port INTEGER`: Port for --serve (default: 4000)
- `--turns TEXT`: Turn range filter (e.g. "1-10")
- `--exclude TEXT`: Exclude specific turns (e.g. "3,7")

---

## Development

### Prerequisites

- Python 3.10+
- [uv](https://github.com/astral-sh/uv) (recommended) **or** pip

### Install the dev version from this branch

**With uv (recommended):**

```bash
# Clone the repo (or your fork)
git clone https://github.com/jeanclawd/ai-replay.git
cd ai-replay

# Check out the feature branch
git checkout feat/interactive-tui-picker

# Create a virtual environment and install in editable mode
uv venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
uv pip install -e .

# Verify
ai-replay --version
```

**With pip:**

```bash
git clone https://github.com/jeanclawd/ai-replay.git
cd ai-replay
git checkout feat/interactive-tui-picker

python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -e .

# Verify
ai-replay --version
```

### Run the tests

```bash
# With uv (inside the activated venv)
uv pip install pytest
pytest

# Or without activating:
uv run pytest
```

Expected output:

```
collected 6 items

tests/test_discover.py::test_discover_claude_and_codex PASSED
tests/test_discover.py::test_discover_agent_field PASSED
tests/test_discover.py::test_discover_limit PASSED
tests/test_discover.py::test_discover_summary_extraction PASSED
tests/test_discover.py::test_discover_no_sessions PASSED
tests/test_discover.py::test_discover_skips_agent_files PASSED

6 passed in 0.17s
```

### Try the interactive picker

```bash
# Launch the TUI picker (requires Claude Code, Codex, or Cursor sessions on disk)
ai-replay

# Or explicitly:
ai-replay pick --limit 10
```

You should see an arrow-key menu like:

```
Loading sessions...
? Select a session to replay:
❯ Claude Code   2026-03-24 18:42    142 KB  Fix auth bug in middleware
  Codex         2026-03-23 11:10     98 KB  Add streaming support
  Cursor        2026-03-22 09:55    210 KB  Initial project scaffold
```

Select a session and it will:
1. Create `<agent>-<sessionID>/` in your **current working directory**
2. Write the replay as `index.html` inside that folder
3. Open it in your browser

```
Output: ./claude-abc123def456/
```

The folder naming mirrors `claude-code-transcripts` — `claude-` for Claude Code, `codex-` for Codex, `cursor-` for Cursor.

### Project structure

```
src/ai_replay/
├── __init__.py        # CLI entrypoint (click commands)
├── discover.py        # Session discovery across all agents  ← new in this branch
├── parser.py          # JSONL/JSON session parser
├── renderer.py        # HTML renderer
├── resolve_session.py # Resolve session ID → file path
├── secrets.py         # Secret redaction
└── templates/         # HTML templates
tests/
└── test_discover.py   # Discovery tests  ← new in this branch
```
