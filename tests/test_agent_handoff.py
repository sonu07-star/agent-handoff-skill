from __future__ import annotations

import importlib.util
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills" / "agent-handoff"


def load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"cannot load {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


creator = load_module("create_handoff", SKILL / "scripts" / "create_handoff.py")
validator = load_module("validate_handoff", SKILL / "scripts" / "validate_handoff.py")


VALID_HANDOFF = """# Agent Handoff

## Snapshot

- **Status:** in-progress
- **Updated:** 2026-07-15T19:00:00Z
- **Workspace:** `/workspace/example`
- **Branch / revision:** `main @ a1b2c3d`
- **Audience:** Next AI agent

## Goal

Repair authentication timeout handling and preserve the existing public API.

### Success criteria

- [ ] The focused timeout test passes on Python 3.12.

## Scope and constraints

- **In scope:** Authentication timeout handling and focused tests.
- **Out of scope:** Changing the public API.
- **Constraints:** Preserve unrelated working-tree changes.

## Current state

The timeout test fails because the retry loop performs one extra request. The repository is on main at a1b2c3d.

## Completed work

- Reproduced the failure with the focused unit test and traced it to retry.py.

## Files and artifacts

| Path or URL | State | Why it matters |
| --- | --- | --- |
| `src/retry.py` | modified | Contains the proposed loop-bound fix. |

## Decisions

None — no material design decision has been made yet.

## Verification

| Check | Result | Evidence |
| --- | --- | --- |
| `python -m unittest tests.test_retry` | FAIL | One assertion expects two calls but receives three. |

## Blockers, risks, and unknowns

- None — the focused investigation can continue locally.

## Next actions

1. Inspect the loop bound in `src/retry.py` against `tests/test_retry.py`.
2. Run `python -m unittest tests.test_retry` after the edit.

## Resume instructions

1. Verify main still points to a1b2c3d and preserve unrelated changes.
2. Review the diff in `src/retry.py`.
3. Start with the first next action above.
"""


class AgentHandoffTests(unittest.TestCase):
    def test_valid_handoff_has_no_issues(self):
        self.assertEqual([], validator.validate_text(VALID_HANDOFF))

    def test_missing_section_is_an_error(self):
        text = VALID_HANDOFF.replace("## Resume instructions", "## Notes")
        codes = {issue.code for issue in validator.validate_text(text)}
        self.assertIn("missing-section", codes)

    def test_possible_secret_is_redacted_from_message(self):
        secret = "ghp_abcdefghijklmnopqrstuvwxyz123456"
        issues = validator.validate_text(VALID_HANDOFF + f"\nToken: {secret}\n")
        matches = [issue for issue in issues if issue.code == "possible-secret"]
        self.assertTrue(matches)
        self.assertNotIn(secret, " ".join(issue.message for issue in matches))

    def test_complete_requires_checked_criteria_and_pass_evidence(self):
        text = VALID_HANDOFF.replace("in-progress", "complete", 1)
        codes = {issue.code for issue in validator.validate_text(text)}
        self.assertIn("unchecked-criteria", codes)
        self.assertIn("missing-pass-evidence", codes)

    def test_generator_creates_required_sections_and_refuses_overwrite(self):
        with tempfile.TemporaryDirectory() as directory:
            workspace = Path(directory)
            content = creator.build_handoff(
                goal="Transfer this implementation to the next agent.",
                next_action="Inspect the current repository status.",
                workspace=workspace,
                updated="2026-07-15T19:00:00Z",
            )
            output = workspace / "HANDOFF.md"
            creator.write_handoff(output, content)
            self.assertIn("## Verification", output.read_text(encoding="utf-8"))
            with self.assertRaises(FileExistsError):
                creator.write_handoff(output, content)

    def test_skill_frontmatter_is_minimal_and_matches_directory(self):
        text = (SKILL / "SKILL.md").read_text(encoding="utf-8")
        self.assertTrue(text.startswith("---\n"))
        frontmatter = text.split("---", 2)[1]
        keys = [line.split(":", 1)[0].strip() for line in frontmatter.splitlines() if ":" in line]
        self.assertEqual(["name", "description"], keys)
        self.assertIn("name: agent-handoff", frontmatter)


if __name__ == "__main__":
    unittest.main()
