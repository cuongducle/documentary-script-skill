# documentary-script

An Agent Skill that researches, plans, writes and fact-checks a narrated documentary script for video, in any language and genre: rise-and-fall business or history story, investigation or true crime, science explainer, social or environmental issue, event history, biography, place or nature, video essay. Built for pi and glm-5.4; works with any coding agent that can search the web, read a page, write files and run a shell command.

## What it does

One session, about 18 model turns: a brief with a bounded intake, research into a graded ledger with sources (primary records first), a plan written as the script's frontmatter and beat metadata (genre, drive, discourse structure, declared valence with two or more reversals, payoffs with the beat that reveals each), the voice-over in three chunks, a free local lint, and a handoff for TTS and the expert reviewer. Every factual line carries a `[Fxxx]` tag that must exist in the ledger. The lint is the only gate inside the session; two optional API audits (payoff audit, fact audit) are for the caller to run afterwards.

## Install

```bash
# pi, Claude Code, Codex, or any agent that reads the Agent Skills locations
git clone https://github.com/cuongducle/documentary-script-skill.git
cp -r documentary-script-skill/documentary-script ~/.agents/skills/          # or ~/.pi/agent/skills, ~/.claude/skills
```

Or install the packaged file `dist/documentary-script.skill` (a zip with the skill folder).

Requirements: Python 3.9+ standard library only for the scripts. Research needs a web search tool and a page reader; without them, put the caller's documents in `research/inbox/`. The optional audits need an OpenAI-compatible chat endpoint (`DS_API_BASE`, `DS_API_KEY`, `DS_MODEL`, or Z.AI via `ZAI_API_KEY`).

## Run

```bash
mkdir my-film && cd my-film
cp ~/.agents/skills/documentary-script/assets/TASK.template.md TASK.md   # fill in topic, genre, audience, language, length, reviewer
pi --print --model "$PI_MODEL" --thinking "$PI_REASONING_LEVEL" --skill ~/.agents/skills/documentary-script "$(cat TASK.md)"
python3 ~/.agents/skills/documentary-script/scripts/grade_eval.py . --session <session.jsonl>   # optional grading
```

## Layout

```
documentary-script/
├── SKILL.md                 one page: intake, workflow, session checklist, commands, resources, terms
├── references/              workflow, formats, genres (8), agents and providers, languages, craft (the why), audits
├── assets/                  TASK, brief, notes and script templates
├── scripts/                 lint_script.py, grade_eval.py, tension_curve.py, fact_audit.py, trigger_eval.py
└── evals/                   evals.json (4 scenarios, 15 assertions), trigger_queries.json, RESULTS.md
```

## How it was built

Four runs on one topic (Ponzi, 1920) against a 4.6M-view reference documentary, then a comparison with Anthropic's exemplar skills and five revision rounds: structure and description, evals in skill-creator format with an automatic grader, a trigger test run with pi in place of `claude -p` (the description went from 14 to 18 of 20 correct), a concision pass, and validation with Anthropic's own `quick_validate.py` and `package_skill.py`. Numbers and lessons are in `documentary-script/evals/RESULTS.md`.

## License

MIT. The skill never invents quotes, motives or feelings; what it cannot source it hedges or cuts.
