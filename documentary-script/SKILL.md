---
name: documentary-script
description: "Writes and fact-checks non-fiction narration scripts for long-form video (roughly 5 to 30 minutes), in any language: YouTube documentaries, video essays, faceless-channel episodes, explainers, true-crime or history narrations, 'the story of' a company or person, or an article, paper or topic turned into a script. Not for fiction or screenplays, Shorts under 3 minutes, editing or cutting footage (even for a documentary), storyboards, camera or gear questions, or talking-head vlogs. Use it whenever the output is a non-fiction spoken narration over video, even if the user says only 'script', 'narration' or 'voiceover' without the word documentary; also to fact-check, critique, revise or lightly edit an existing narration script, even for 'check my narration for errors' or 'fix the grammar in my script'. Trigger phrases: 'documentary script', 'video essay', 'narration script', 'voiceover for a video', 'YouTube script about X', 'rise and fall of', 'turn this article/paper into a video'."
license: Complete terms in LICENSE.txt
metadata:
  version: "2.5.0"
  requirements: "Python 3.9+ standard library for the scripts; any coding agent that can search the web, read a page, write files and run a shell command"
---

# Documentary script

Write a film, not an article. A script is a production document: for every moment it fixes what the viewer sees, hears and wonders, and it may only assert what the research ledger proves. Reply to the user in their language; keep file names, keys and ids in English.

## Intake

Five items decide the film: the subject, the audience, the language, the length, and the sources (web search, or documents the caller provides in `research/inbox/`). A task file that states them counts as the answers: ask nothing, and record any remaining assumption in `brief.md` under `assumptions:`. In an interactive session where they are missing, ask in one message, at most 3 questions, each with a proposed default; a default answers language, length and audience, so ask only about the subject and the angle. If the subject itself is missing, stop and ask. If the subject turns out to have no reliable public sources, say so instead of padding the ledger.

## Workflow

Read `references/workflow.md` now and follow its five steps in order. Budget for a 14-minute film: 24 research tool calls, about 18 turns, one draft, one lint pass, one fix pass. One turn, many calls: every independent read, search and write of a step goes out together; never poll, never wait, never read a script's source, write each file once and edit in place.

| Step | Freedom | What the step decides | Done when |
|---|---|---|---|
| 0 Brief | high | the question, audience, language, length, reviewer | `brief.md` written |
| 1 Research | high | what is true, contested, unknown | done-when list in the workflow: sources, graded ledger, quotes, twist, care detail, timeline |
| 2 Packaging | high, scored by checklist | the title, the thumbnail, the promise of the first minute, the emotion target | `packaging.md` written; title names the subject and a turn; beat 1 will cash the promise |
| 3 Plan | medium: template plus lint | genre, subject, structure, arc, payoffs, beats | `lint_script.py --plan` clean |
| 4 Voice-over | medium: template plus heuristics | the words on screen and in the ear | full lint clean, or WARNs accepted in `revision-log.md` |
| 5 Handoff | medium | VO for TTS, sources, contested claims, expert questions | `handoff.md` and `revision-log.md` written |

## Session checklist

Copy this into your first response and tick it as you go. A tick means the check passed, not that the step was attempted; if a check fails, go back to its step before moving on.

- [ ] Intake closed: no open question, or at most 3 asked with defaults; brief written with its `assumptions:` line; genre and drive chosen
- [ ] Ledger: every load-bearing claim graded A or B; every C-grade row marked as legend or own telling
- [ ] Notes: at least 1 twist candidate, 3 quotes in a person's own words, 1 care detail, the story feel
- [ ] Packaging: 5 titles scored, the chosen one names the subject and a turn and is backed by the ledger; 3 thumbnail concepts; the promise in one sentence; the emotion target
- [ ] Plan: `lint_script.py script.md --plan --facts research/facts.md` reports no WARN
- [ ] Voice-over: full lint reports no WARN, or each accepted WARN is explained in `revision-log.md`
- [ ] Payoffs: each one is first said at its planned beat; a line that gives one away early is moved or cut
- [ ] Beat 1 cashes the promise: it shows the moment the title implies, and the lint finds at least two of its words in beat 1
- [ ] Numbers: no beat carries more than 6
- [ ] Handoff and revision log written; summary printed

## Commands

Script paths below are relative to this skill's directory. The scripts need Python 3.9+ and its standard library only; run them, do not read them.

```bash
python3 <skill>/scripts/lint_script.py script.md --plan --facts research/facts.md              # after the plan, before any VO
python3 <skill>/scripts/lint_script.py script.md --facts research/facts.md --json audit/lint.json | tee audit/report.txt
python3 <skill>/scripts/lint_script.py script.md --print-vo 2                                   # first beats, to time with TTS
```

The lint is the only gate inside the session. After it ends, the caller reads `script.md` against `research/facts.md`, writes `audit/FINDINGS.md` if something is wrong, and starts the short fix step at the end of the workflow. Two optional API audits for the caller are described in `references/audits.md`; they never run inside a session.

## Resources

Read each file only at the moment it is needed.

| File | Read it |
|---|---|
| `references/workflow.md` | now; it holds every rule of the five steps and the done-when lists |
| `assets/TASK.template.md` | when the caller writes the task; `assets/brief.template.md`, `assets/notes.template.md`, `assets/packaging.template.md`, `assets/script.template.md` | when you create those files |
| `references/genres.md` | at intake, your genre's row only; it decides what to hunt for while researching |
| `references/packaging.md` | at Step 2, before writing a title; it holds the evidence, the title and thumbnail checklists and the measurement plan |
| `references/format.md` | at Step 1 before the first ledger row, and at Step 3 before the plan |
| `references/languages.md` | at Step 3, your language's row only |
| `references/craft.md` | only when a gate fails and the fix is not obvious, or two versions of a beat compete |
| `references/agents.md` | only when the agent lacks a tool, has a small context window, or runs without a shell |
| `references/audits.md` | caller only: the brief for a short audit session in a fresh context after the script is written |
| `evals/README.md`, `evals/evals.json`, `evals/trigger_queries.json` | when changing this skill: the scenarios, the assertions, the baseline and the pass conditions |
| `scripts/grade_eval.py` | run it on a finished project to grade it against the assertions (`python3 <skill>/scripts/grade_eval.py PROJECT --transcript <transcript.jsonl>`); the caller's job, not the session's |

## Terms

One word per thing. **Subject**: what the film is about, a person, company, question, event, system, place or idea. **Ledger**: `research/facts.md`, one claim per row with sources and a grade. **Packaging**: the title, the thumbnail and the first thirty seconds as one promise. **Payoff**: a specific fact the film reveals at a planned beat. **Withhold**: what a beat must not say yet. **Loop**: the named missing piece a viewer waits for. **Reversal**: a turn of fortune or expectation, declared per beat as valence. **Interiority beat**: a person the subject touches, from inside, in their own words. **Care beat**: something that makes the viewer care about the subject. **Done-when**: the list that ends a step.

## Rules the lint cannot check

- **Packaging before plan** (YouTube Help; Le Quéré et al. 2025; Berger and Milkman 2012): the title names the subject and a turn and says what while withholding how; the thumbnail is one recognizable subject carrying the turn; beat 1 cashes the promise; the emotion target is awe, anger or anxiety, with the viewer's "so what" in act one. Clicks that the film does not keep are paid for in the first thirty seconds.
- **Order of telling creates the feeling, not the outcome** (Brewer and Lichtenstein 1982; Hoeken and van Vliet 2000; Knobloch et al. 2004): curiosity shows an outcome first and goes back; suspense tells events in order and postpones experiencing the outcome, which works even when the ending is known; surprise is one genuine turn. Never the inverted pyramid.
- **At least two reversals** in a 13-beat film (Reagan et al. 2016; Knight et al. 2024). The lint reads the declaration; only the writer knows whether the beat earns it.
- **Payoffs** are declared with the beat that reveals each. The lint checks their form; whether the script keeps its word is for the reader.
- **One interiority beat per act, one care beat in act one** (de Graaf et al. 2012; Kaspar 2016). **Every loop names its missing piece** (Loewenstein 1994). **Concrete words** over abstract ones (Walker and Hulme 1999).

## Dependencies

Python 3.9+ with the standard library only (`python3 --version`; nothing to install). A web search tool and a page reader for research; if the agent has none, the caller provides documents in `research/inbox/`. Optional: any text-to-speech, to confirm the narration rate.

## Runner

The session runs on whatever agent and model the caller uses. Start it as a non-interactive session in an empty project directory with `TASK.md` as the prompt, on a model that reasons well; the exact command belongs to the agent's own documentation. `references/agents.md` covers agents without a tool, with a small context window, or without a shell.
