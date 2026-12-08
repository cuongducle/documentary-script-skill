# Running under other agents and models

The skill is written for any coding agent that can read files, write files, run a shell command and load a skill file (Agent Skills specification). Nothing in it names an agent or a model. The scripts need Python 3.9+ and nothing else (`python3 --version`; no packages to install).

## Tool needs

| Need | Typical tool names | If the agent lacks it |
|---|---|---|
| Web search | `web_search`, `WebSearch`, `google_web_search`, a search MCP tool | the caller supplies a research pack (documents, URLs, notes) in `research/inbox/`; the session builds the ledger from it and marks `type: provided` |
| Read a page | `WebFetch`, `fetch`, a reader MCP tool | the caller saves pages as text into `research/inbox/`; same as above |
| Write and edit files | `write`, `edit`, `apply_patch`, `str_replace_editor` | any file tool works; keep the formats |
| Run the lint | `bash`, `shell`, `run_command` with Python 3.9+ | the caller runs the lint and pastes `audit/report.txt` back into the session |

## Models with small context windows or weak instruction following

- Read at most 2 pages a turn and write their rows in the same turn.
- Write the script one beat per edit, not three.
- Keep the plan lean: the frontmatter plus metadata lines only, no prose.
- Trust the lint over prose: every rule the lint checks is written into the files; every rule it cannot check is listed in `SKILL.md`.
- For a model that over-writes: the budget is 24 tool calls and about 18 turns; stop at done-when, not at exhaustion.
- For a model that under-researches: the done-when list in `references/workflow.md` is the minimum; the lint's `--plan` refuses a plan whose fact ids are not in the ledger.

## API endpoint for the optional audits

`scripts/tension_curve.py` and `scripts/fact_audit.py` talk to any chat endpoint that speaks the OpenAI-compatible chat/completions format. Configure with environment variables, in this order of precedence: the flags `--base-url`, `--api-key-env`, `--model`; then `DS_API_BASE` (the full chat/completions URL), `DS_API_KEY`, `DS_MODEL`. `DS_EXTRA_BODY` is a JSON object merged into every request body, for vendor-specific switches such as turning reasoning on (`{"thinking": {"type": "enabled"}}`). Pick a reasoning-capable model for judging; without reasoning the judge marks absent facts as present. If no such endpoint exists, skip the audits: they are optional, the lint and the expert are the gates.

## Non-interactive runs

The skill expects a non-interactive session started in an empty project directory with `TASK.md` as the prompt (fill `assets/TASK.template.md`). The caller cannot answer questions during the run, so the task file carries the intake answers and the session records any remaining assumption in `brief.md`. In an interactive session the intake asks at most 3 questions, each with a default.
