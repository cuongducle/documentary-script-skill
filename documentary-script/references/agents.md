# Running under other agents and models

The skill is written for any coding agent that can read files, write files, run a shell command and load a skill file (Agent Skills specification). Nothing in it needs a particular model. The scripts need Python 3.9+ and nothing else (`python3 --version`; no packages to install). The optional API audits need an OpenAI-compatible endpoint, see below.

## Tool mapping

| Need | Typical tool names | If the agent lacks it |
|---|---|---|
| Web search | `web_search`, `z_ai_search`, `WebSearch`, `google_web_search` | the caller supplies a research pack (documents, URLs, notes) in `research/inbox/`; the session builds the ledger from it and marks `type: provided` |
| Read a page | `WebFetch`, `z_ai_reader`, `reader`, `fetch` | the caller saves pages as text into `research/inbox/`; same as above |
| Write and edit files | `write`, `edit`, `apply_patch`, `str_replace_editor` | any file tool works; keep the formats |
| Run the lint | `bash`, `shell`, `run_command` with Python 3.9+ | the caller runs the lint and pastes `audit/report.txt` back into the session |

## Models with small context windows or weak instruction following

- Read at most 2 pages a turn and write their rows in the same turn.
- Write the script one beat per edit, not three.
- Keep the plan lean: the frontmatter plus metadata lines only, no prose.
- Trust the lint over prose: every rule the lint checks is written into the files; every rule it cannot check is listed in `SKILL.md`.
- For a model that over-writes: the budget is 24 tool calls and about 18 turns; stop at done-when, not at exhaustion.
- For a model that under-researches: the done-when list in `references/workflow.md` is the minimum; the lint's `--plan` refuses a plan whose fact ids are not in the ledger.

## API audits under another provider

`scripts/tension_curve.py` and `scripts/fact_audit.py` talk to any OpenAI-compatible chat endpoint. Configure with environment variables, in this order of precedence: `DS_API_BASE`, `DS_API_KEY`, `DS_MODEL`; then `ZAI_API_KEY` (Z.AI coding endpoint); then `pi auth print-api-key --provider zai` when pi is installed; or pass `--base-url`, `--api-key-env`, `--model`, `--provider openai|ollama`. Pick a reasoning-capable model for judging; without reasoning the judge marks absent facts as present. If no such endpoint exists, skip the audits: they are optional, the lint and the expert are the gates.

## Runner notes

- pi: `pi --print --model "$PI_MODEL" --thinking "$PI_REASONING_LEVEL" --skill <this skill> "$(cat TASK.md)"` starts a non-interactive session that inherits the caller's model and thinking level. pi forces the thinking level to the user setting, so `--thinking medium` may not lower it.
- Claude Code, Codex CLI, OpenCode, Cursor, Gemini CLI: start a session in the project directory with the skill installed in the agent's skills directory and paste `assets/TASK.template.md` filled in. Budgets are in tool calls and turns, not tokens, so they transfer.
