#!/usr/bin/env python3
"""Validate an AI-agent handoff without third-party dependencies."""

from __future__ import annotations

import argparse
import re
import sys
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path


REQUIRED_SECTIONS = (
    "snapshot",
    "goal",
    "scope and constraints",
    "current state",
    "completed work",
    "files and artifacts",
    "decisions",
    "verification",
    "blockers, risks, and unknowns",
    "next actions",
    "resume instructions",
)
VALID_STATUSES = {"in-progress", "blocked", "ready-for-review", "complete"}
PLACEHOLDER_RE = re.compile(r"\[REPLACE_ME(?::[^\]]*)?\]|\b(?:TODO|TBD)\b", re.IGNORECASE)
SECRET_PATTERNS = (
    ("GitHub token", re.compile(r"\b(?:gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,})\b")),
    ("API key", re.compile(r"\bsk-[A-Za-z0-9_-]{20,}\b")),
    ("AWS access key", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("private key", re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----")),
    ("bearer token", re.compile(r"\bBearer\s+[A-Za-z0-9._~+/=-]{20,}", re.IGNORECASE)),
)


@dataclass(frozen=True)
class Issue:
    severity: str
    code: str
    message: str


def _normalize_heading(value: str) -> str:
    return re.sub(r"\s+", " ", value.strip().lower())


def _sections(text: str) -> tuple[dict[str, str], list[str]]:
    matches = list(re.finditer(r"^##\s+(.+?)\s*$", text, re.MULTILINE))
    sections: dict[str, str] = {}
    duplicates: list[str] = []
    for index, match in enumerate(matches):
        name = _normalize_heading(match.group(1))
        start = match.end()
        end = matches[index + 1].start() if index + 1 < len(matches) else len(text)
        if name in sections:
            duplicates.append(name)
        else:
            sections[name] = text[start:end].strip()
    return sections, duplicates


def _field(section: str, label: str) -> str | None:
    match = re.search(
        rf"^\s*-\s+\*\*{re.escape(label)}:\*\*\s*(.+?)\s*$",
        section,
        re.IGNORECASE | re.MULTILINE,
    )
    return match.group(1).strip().strip("`") if match else None


def _has_substantive_table_row(section: str) -> bool:
    rows = [line.strip() for line in section.splitlines() if line.strip().startswith("|")]
    if len(rows) < 3:
        return False
    return any(not PLACEHOLDER_RE.search(row) for row in rows[2:])


def _explicit_none_or_unknown(section: str) -> bool:
    return bool(re.search(r"\b(?:None|Unknown)\s+[—-]\s+\S+", section, re.IGNORECASE))


def validate_text(text: str) -> list[Issue]:
    issues: list[Issue] = []

    if not re.search(r"^#\s+Agent Handoff\s*$", text, re.MULTILINE | re.IGNORECASE):
        issues.append(Issue("error", "title", "Add the top-level heading '# Agent Handoff'."))

    sections, duplicates = _sections(text)
    for name in duplicates:
        issues.append(Issue("error", "duplicate-section", f"Remove duplicate section: {name}."))
    for name in REQUIRED_SECTIONS:
        if name not in sections:
            issues.append(Issue("error", "missing-section", f"Add required section: {name}."))
        elif not sections[name].strip():
            issues.append(Issue("error", "empty-section", f"Fill required section: {name}."))

    placeholder_count = len(PLACEHOLDER_RE.findall(text))
    if placeholder_count:
        issues.append(
            Issue(
                "error",
                "placeholder",
                f"Replace {placeholder_count} unresolved template placeholder(s).",
            )
        )

    for label, pattern in SECRET_PATTERNS:
        if pattern.search(text):
            issues.append(
                Issue("error", "possible-secret", f"Remove or redact a possible {label}; its value is not displayed.")
            )

    snapshot = sections.get("snapshot", "")
    status = _field(snapshot, "Status")
    if not status:
        issues.append(Issue("error", "missing-status", "Add '**Status:**' to Snapshot."))
    elif status.lower() not in VALID_STATUSES:
        issues.append(
            Issue(
                "error",
                "invalid-status",
                f"Use one status: {', '.join(sorted(VALID_STATUSES))}.",
            )
        )
    else:
        status = status.lower()

    updated = _field(snapshot, "Updated")
    if not updated:
        issues.append(Issue("error", "missing-updated", "Add an ISO-8601 '**Updated:**' value."))
    else:
        try:
            parsed = datetime.fromisoformat(updated.replace("Z", "+00:00"))
            if parsed.tzinfo is None:
                raise ValueError("timezone required")
        except ValueError:
            issues.append(
                Issue("error", "invalid-updated", "Use an ISO-8601 Updated value with a timezone.")
            )

    for label in ("Workspace", "Branch / revision"):
        if not _field(snapshot, label):
            issues.append(Issue("error", "missing-snapshot-field", f"Add '**{label}:**' to Snapshot."))

    goal = sections.get("goal", "")
    goal_summary = re.split(r"^###\s+Success criteria\s*$", goal, maxsplit=1, flags=re.MULTILINE | re.IGNORECASE)[0]
    if goal and len(re.sub(r"\s+", " ", goal_summary).strip()) < 20:
        issues.append(Issue("warning", "vague-goal", "Describe the goal in at least one specific sentence."))

    criteria = re.findall(r"^\s*-\s+\[([ xX])\]\s+(.+)$", goal, re.MULTILINE)
    if goal and not criteria:
        issues.append(Issue("error", "missing-criteria", "Add at least one success-criteria checkbox under Goal."))

    current_state = sections.get("current state", "")
    if current_state and len(re.sub(r"\s+", " ", current_state).strip()) < 25:
        issues.append(Issue("warning", "thin-state", "Describe enough verified current state for a cold reader."))

    for name in ("files and artifacts", "decisions", "verification"):
        section = sections.get(name, "")
        if section and not _has_substantive_table_row(section) and not _explicit_none_or_unknown(section):
            issues.append(
                Issue(
                    "error",
                    f"thin-{name.replace(' ', '-')}",
                    f"Add a substantive table row or an explicit 'None — reason' in {name}.",
                )
            )

    verification = sections.get("verification", "")
    not_run = bool(re.search(r"\b(?:NOT_RUN|Not run)\b", verification, re.IGNORECASE))
    has_pass = bool(re.search(r"\b(?:PASS|PASSED|SUCCESS)\b", verification, re.IGNORECASE))
    if status in {"ready-for-review", "complete"} and not_run:
        issues.append(
            Issue("error", "unverified-finish", f"Status '{status}' cannot rely on a not-run verification row.")
        )
    if status == "complete":
        unchecked = [label for mark, label in criteria if mark == " "]
        if unchecked:
            issues.append(
                Issue("error", "unchecked-criteria", "Check every success criterion before using complete status.")
            )
        if not has_pass:
            issues.append(
                Issue("error", "missing-pass-evidence", "Record at least one PASS/PASSED/SUCCESS result for complete status.")
            )

    blockers = sections.get("blockers, risks, and unknowns", "")
    if re.search(r"\bUnknown\b(?!\s+[—-]\s+\S+)", blockers, re.IGNORECASE):
        issues.append(
            Issue("warning", "unresolved-unknown", "Give every unknown a concrete resolution method.")
        )

    next_actions = sections.get("next actions", "")
    if next_actions and not re.search(r"^\s*(?:\d+\.|-\s+\[[ xX]\])\s+\S+", next_actions, re.MULTILINE):
        issues.append(Issue("error", "missing-next-action", "Add an ordered or checklist next action."))
    if re.search(r"\b(?:continue work|finish (?:it|task)|do the next step)\b", next_actions, re.IGNORECASE):
        issues.append(
            Issue("warning", "vague-next-action", "Name a file, command, artifact, or concrete investigation in the first next action.")
        )

    if len(text.splitlines()) > 300:
        issues.append(Issue("warning", "oversized", "Reduce the handoff below 300 lines or link to durable details."))

    return issues


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Validate a structured AI-agent handoff.")
    parser.add_argument("handoff", type=Path)
    parser.add_argument("--strict", action="store_true", help="Treat warnings as validation failures.")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    try:
        text = args.handoff.read_text(encoding="utf-8")
    except OSError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    issues = validate_text(text)
    for issue in issues:
        print(f"{issue.severity.upper()} [{issue.code}] {issue.message}")

    errors = sum(issue.severity == "error" for issue in issues)
    warnings = sum(issue.severity == "warning" for issue in issues)
    if not issues:
        print(f"OK: {args.handoff} is a valid agent handoff.")
    else:
        print(f"Summary: {errors} error(s), {warnings} warning(s).")
    return 1 if errors or (args.strict and warnings) else 0


if __name__ == "__main__":
    raise SystemExit(main())
