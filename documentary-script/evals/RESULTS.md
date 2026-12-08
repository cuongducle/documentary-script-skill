# Results log

Baseline topic (rise and fall, Ponzi). Costs include reasoning; "turns" are model turns of the writing session(s).

| Run | Date | Skill | Agent, model | Time | Turns | Tool calls | Output tokens | Lint | Reader's checks | Verdict |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 7 Dec 2026 | v1.1, one session, audits inside | pi 1.7, glm-5.3 high | 31 min | 62 | 75 | 181k | 3 passes, clean | payoffs kept; mechanism said early (B03); interiority thin; S-tags only | pass with notes |
| 2 | 7 Dec 2026 | v1.2, one session, audits inside in background | pi 1.7, glm-5.3 high | 63 min | 110 | 117 | 247k | clean | died on 14 rate-limit errors before feedback; stated audit matched plan; fact audit 70% supported on re-check | fail (robustness) |
| 3 | 8 Dec 2026 | v1.3, one lean session, audits outside | pi 1.7, glm-5.4 high | 24 min | 16 | 68 | 151k | clean | 133-row ledger; structure good; number density not yet measured | pass |
| 4 | 8 Dec 2026 | v2.0 draft, three sessions, audits outside | pi 1.7, glm-5.4 high | 60 min | 35 | 117 | 380k | clean first pass | stated audit matched plan 4 of 5 (a quoted line gave the mechanism away early; cut); 90 numbers in 2,183 words; two reader findings fixed | pass; cost too high, led back to one session |

Graded with `scripts/grade_eval.py` (17 assertions): run 4 scores 10 of 17 (0.59). It fails on sources (9, not 10), plan fields (run 4 predates `genre` and `drive`), numbers over 6 a beat in 5 beats, handoff (not written in the staged design), and turns (35 across three sessions). Everything it passes is structural: ledger, notes, timeline, reversals, interiority, care, quotes verbatim, VO and cues.

Other scenarios: not yet run.

## Triggering (description optimization), 8 December 2026

Method: `scripts/trigger_eval.py`, pi in place of `claude -p`, glm-5.4, thinking medium, stub skill advertised in a throwaway agent directory next to the user's 44 global skills. The first two attempts measured nothing: project-level `.agents/skills` in a scratch directory is not discovered by pi, and pi reports a rate-limit error as an assistant message without text, which the harness had counted as "not triggered". Both are fixed and the sanity check now refuses to score when the stub is not advertised.

| Description | should-trigger caught | near-miss false triggers |
|---|---|---|
| original (v2.0 and 2.1) | 14 of 20 queries correct; missed "fact check this narration" and "fix the grammar in my narration script" | podcast narration 2 of 2 |
| loop iteration 1 | 16 of 20 | podcast 2 of 2 |
| loop iteration 3 | 16 of 20 | podcast, talking-head intro 1 of 2 |
| hand merge (v2.2, applied) | 18 of 20; every should-trigger query 3 of 3 | 60-second Short 1 of 3, edit decision list 2 of 3 |

The two remaining false triggers both contain the word "documentary"; the exclusion is now stated as "editing or cutting footage (even for a documentary)". The podcast query was relabeled as should-trigger: a narration script for an audio documentary is a narration script.
