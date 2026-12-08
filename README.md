# documentary-script

An Agent Skill that researches, plans, writes and fact-checks a narrated documentary script for video, in any language and genre: rise-and-fall business or history story, investigation or true crime, science explainer, social or environmental issue, event history, biography, place or nature, video essay. It names no agent and no model: it works with any coding agent that can search the web, read a page, write files and run a shell command, on a model that reasons well.

## What it does

One non-interactive session, about 18 model turns: a brief with a bounded intake (at most 3 questions, each with a default), research into a graded ledger with sources (primary records first), a plan written as the script's frontmatter and beat metadata (genre, drive, discourse structure, declared valence with two or more reversals, payoffs with the beat that reveals each), the voice-over in three chunks, a free local lint, and a handoff for TTS and the expert reviewer. Every factual line carries a `[Fxxx]` tag that must exist in the ledger. The lint is the only gate inside the session; two optional API audits (payoff audit, fact audit) are for the caller to run afterwards.

## Install

```bash
git clone https://github.com/cuongducle/documentary-script-skill.git
cp -r documentary-script-skill/documentary-script <your agent's skills directory>
```

Or install the packaged file `dist/documentary-script.skill` (a zip with the skill folder).

Requirements: Python 3.9+ standard library only for the scripts. Research needs a web search tool and a page reader; without them, put the caller's documents in `research/inbox/`. The optional audits need any chat endpoint that speaks the OpenAI-compatible chat/completions format (`DS_API_BASE`, `DS_API_KEY`, `DS_MODEL`; `DS_EXTRA_BODY` for vendor switches such as enabling reasoning).

## Run

```bash
mkdir my-film && cd my-film
cp <skills directory>/documentary-script/assets/TASK.template.md TASK.md   # fill in topic, genre, audience, language, length, reviewer
# start a non-interactive session of your agent in this directory with the skill loaded and TASK.md as the prompt
python3 <skills directory>/documentary-script/scripts/grade_eval.py . --transcript <transcript.jsonl>   # optional grading
```

## Layout

```
documentary-script/
├── SKILL.md                 one page: intake, workflow, session checklist, commands, resources, terms
├── references/              workflow, formats, genres (8), agents and endpoints, languages, craft (the why), audits
├── assets/                  TASK, brief, notes and script templates
├── scripts/                 lint_script.py, grade_eval.py, tension_curve.py, fact_audit.py
└── evals/                   evals.json (4 scenarios, 15 assertions), trigger_queries.json, method and pass conditions
```

## How it was built

Four runs on one topic (Ponzi, 1920) measured against a 4.6M-view reference documentary, then a comparison with Anthropic's public exemplar skills and five revision rounds: structure and description, evals in the skill-creator format with an automatic grader, a trigger test that raised the description from 14 to 18 of 20 correct, a concision pass, and validation with the reference validator and packager. Run logs are kept outside the skill; `documentary-script/evals/README.md` explains the method and the pass conditions.

## License

MIT. The skill never invents quotes, motives or feelings; what it cannot source it hedges or cuts.
