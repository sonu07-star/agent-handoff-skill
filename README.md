# Agent Handoff Skill

A portable Agent Skill that helps AI agents pause, transfer, validate, and resume work without relying on hidden chat history.

`agent-handoff` creates evidence-based continuation packets with verified state, changed artifacts, decisions, checks, blockers, and an exact next action. Its validator catches unresolved placeholders, missing sections, vague continuation steps, likely secrets, and unsupported completion claims.

## Install

Using the open [`skills` CLI](https://github.com/vercel-labs/skills):

```bash
npx skills add sonu07-star/agent-handoff-skill --skill agent-handoff
```

To install manually, copy [`skills/agent-handoff`](skills/agent-handoff) into a skills directory recognized by your agent. The format follows the open [Agent Skills specification](https://agentskills.io/specification).

## Use

Invoke the skill naturally or by name:

```text
Use $agent-handoff to prepare this unfinished task for another agent.
```

Other useful prompts:

- `Validate HANDOFF.md against the current repository state.`
- `Resume this task from HANDOFF.md and flag any drift before changing files.`
- `I am near the context limit. Create a handoff with the exact next action.`
- `Document why this task is blocked so another agent can continue later.`

## Included tools

The skill works without scripts, but includes two dependency-free Python utilities for repeatability:

```bash
python skills/agent-handoff/scripts/create_handoff.py \
  --goal "Finish the authentication fix with passing tests" \
  --next-action "Run the focused authentication test"

python skills/agent-handoff/scripts/validate_handoff.py HANDOFF.md --strict
```

The generator never overwrites an existing handoff unless `--force` is provided. The validator does not modify files and does not print suspected secret values.

## Repository layout

```text
skills/agent-handoff/
├── SKILL.md
├── agents/openai.yaml
├── references/handoff-format.md
└── scripts/
    ├── create_handoff.py
    └── validate_handoff.py
```

## Compatibility

The instructions are tool-agnostic and use the standard `SKILL.md` directory format. The optional utilities require Python 3.10 or newer and use only the standard library.

## Contributing

Issues and pull requests are welcome. Keep the core workflow portable, do not add dependencies without a clear reliability benefit, and run the tests before submitting changes:

```bash
python -m unittest discover -s tests -v
```

## License

[MIT](LICENSE)
