#!/usr/bin/env python3
"""Create a portable AI-agent handoff scaffold using only the standard library."""

from __future__ import annotations

import argparse
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path


STATUSES = ("in-progress", "blocked", "ready-for-review", "complete")


def _one_line(value: str) -> str:
    return " ".join(value.split())


def _inline_code(value: str) -> str:
    return value.replace("`", "'")


def _git_value(workspace: Path, *args: str) -> str | None:
    try:
        completed = subprocess.run(
            ["git", "-C", str(workspace), *args],
            check=False,
            capture_output=True,
            text=True,
            timeout=5,
        )
    except (FileNotFoundError, subprocess.TimeoutExpired, OSError):
        return None
    value = completed.stdout.strip()
    return value if completed.returncode == 0 and value else None


def discover_revision(workspace: Path) -> str:
    branch = _git_value(workspace, "branch", "--show-current")
    revision = _git_value(workspace, "rev-parse", "--short", "HEAD")
    if branch and revision:
        return f"{branch} @ {revision}"
    if branch:
        return f"{branch} @ no commits"
    if revision:
        return revision
    return "Unknown — verify whether this workspace uses version control"


def build_handoff(
    *,
    goal: str,
    next_action: str,
    status: str = "in-progress",
    workspace: Path | None = None,
    updated: str | None = None,
) -> str:
    if status not in STATUSES:
        raise ValueError(f"status must be one of: {', '.join(STATUSES)}")

    workspace = (workspace or Path.cwd()).resolve()
    updated = updated or datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace(
        "+00:00", "Z"
    )
    goal = _one_line(goal)
    next_action = _one_line(next_action)
    revision = discover_revision(workspace)

    return f"""# Agent Handoff

## Snapshot

- **Status:** {status}
- **Updated:** {updated}
- **Workspace:** `{_inline_code(str(workspace))}`
- **Branch / revision:** `{_inline_code(revision)}`
- **Audience:** Next AI agent or resumed session

## Goal

{goal}

### Success criteria

- [ ] [REPLACE_ME: add a measurable outcome]

## Scope and constraints

- **In scope:** [REPLACE_ME: authorized work]
- **Out of scope:** [REPLACE_ME: boundaries]
- **Constraints:** [REPLACE_ME: user, repository, time, or tool constraints]

## Current state

[REPLACE_ME: describe the verified live state and distinguish unknowns]

## Completed work

- [REPLACE_ME: completed action and its result]

## Files and artifacts

| Path or URL | State | Why it matters |
| --- | --- | --- |
| [REPLACE_ME] | modified / staged / committed / published / reference | [REPLACE_ME] |

## Decisions

| Decision | Evidence or rationale | Reversal condition |
| --- | --- | --- |
| [REPLACE_ME or None — no material decision] | [REPLACE_ME] | [REPLACE_ME] |

## Verification

| Check | Result | Evidence |
| --- | --- | --- |
| Not run | NOT_RUN | [REPLACE_ME: run the relevant check or explain why it cannot run] |

## Blockers, risks, and unknowns

- Unknown — inspect current state and replace this entry.

## Next actions

1. {next_action}
2. [REPLACE_ME: add the next dependent action or remove this line]

## Resume instructions

1. Read this handoff and the artifacts required for the first next action.
2. Verify the recorded workspace, revision, and working-tree state against live state.
3. Start with: {next_action}
4. Stop and report any conflict that could overwrite work or exceed authorization.
"""


def write_handoff(output: Path, content: str, *, force: bool = False) -> None:
    if output.exists() and not force:
        raise FileExistsError(f"refusing to overwrite existing file: {output}")
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(content, encoding="utf-8", newline="\n")


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Create an evidence-oriented AI-agent handoff scaffold."
    )
    parser.add_argument("--goal", required=True, help="The task goal in one sentence.")
    parser.add_argument(
        "--next-action", required=True, help="The first atomic action for the receiving agent."
    )
    parser.add_argument("--output", type=Path, default=Path("HANDOFF.md"))
    parser.add_argument("--workspace", type=Path, default=Path.cwd())
    parser.add_argument("--status", choices=STATUSES, default="in-progress")
    parser.add_argument("--force", action="store_true", help="Overwrite an existing output file.")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    try:
        content = build_handoff(
            goal=args.goal,
            next_action=args.next_action,
            status=args.status,
            workspace=args.workspace,
        )
        write_handoff(args.output, content, force=args.force)
    except (FileExistsError, OSError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    print(f"Created {args.output}")
    print("Replace every REPLACE_ME field, then run validate_handoff.py --strict.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
