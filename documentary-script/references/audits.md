# Audit session (optional, after the script is written)

Two audits exist for comparing versions, checking a plan in doubt, or reviewing a script before the expert sees it. They are not part of the default pipeline: across the test runs they changed the script in a handful of places, and an audit that runs inside the writing session competes with it for the model's attention and the caller's rate limit. The lint is the default gate; the expert is the default judge.

An audit is a short session of the same agent in a fresh context, not a script calling a model API. The caller starts it in the project directory with this file as the brief; it reads only `script.md`, `research/facts.md` and `research/notes.md`, writes `audit/FINDINGS.md`, and stops. Budget: about 10 turns, no research, no edits to the script.

```bash
python3 <skill>/scripts/lint_script.py script.md --facts research/facts.md --json audit/lint.json | tee audit/report.txt   # the caller runs this first
```

## Why a fresh session

A model judging a script it just wrote defends its own choices. A fresh context has only the files, so it reads the lines the way an expert will.

## Audit 1: payoffs against the plan

The frontmatter's `payoffs:` names each fact the film reveals and the beat that reveals it. For each payoff, in order:

1. Read the VO beat by beat from the cold open. At each beat ask: does the narration said so far state this payoff, in plain words or in a quoted line? Write down the first beat where it does.
2. Compare with the planned beat. Stated earlier is a finding (a quoted line or an eager beat gave it away; move it or cut it). Never stated is a finding (pay it off in the last act). Stated at the planned beat passes.
3. Then judge whether the beat that reveals it earns the reveal: a payoff lands after the viewer has been made to want it, not on a schedule.

Known outcome stories (famous cases, known endings) are judged by this test only. Do not try to measure whether a viewer could guess the ending; with a known story everyone can, and the film's job is the experience of the mechanism.

## Audit 2: claims against the ledger

Every VO line that carries a fact tag is checked against the ledger rows it cites.

1. Run the lint first; it already checks that every number in a line is in the rows the line cites, that every quote is verbatim, and that every tag exists. Read its report; those findings go into `FINDINGS.md` as they are.
2. For each remaining tagged line, classify it: SUPPORTED (the rows entail it), EMBELLISHED (the facts are right but the line adds an image, an intensifier, a motive or a feeling the rows do not document), EXAGGERATED (a bigger number, certainty where the ledger hedges, a C-grade claim without "by his own account" or "the story goes"), NOT_COVERED (the cited rows say nothing about it), CONTRADICTED (the rows say otherwise). Read the sentence against the row's claim, date, confidence and note; open `research/notes.md` when the line quotes someone.
3. Then read the whole VO once as the expert reviewer would and add what no row-by-row pass can see: a thesis the sources do not support, a side of the story that is missing, a claim about a living person that needs right of reply.

Most lines pass. EMBELLISHED is where storytellers get attacked by experts; keep only what a source documents, or frame it as the narrator's reading ("he writes later that..."). Read questions, fragments and rhetorical lines as rhetoric, not as claims.

## Writing `audit/FINDINGS.md`

One numbered line per item: `number | beat | finding | suggested fix`. Facts first (wrong numbers, dates, attributions), then claims stronger than the ledger, then structure (a payoff stated early, a dead stretch), then the ear. Close with the lines you considered and declined, so the fix session does not reopen them.

Then start the fix step at the end of `references/workflow.md` only if there is a numbered finding. Do not loop the audit until it is clean: a reasoning judge moves some verdicts between readings, and a loop that chases a clean read overfits the judge. Fix every CONTRADICTED and EXAGGERATED line, decide each EMBELLISHED line by hand, accept the rest as read.
