# Optional audits (caller only)

Two API audits exist for comparing versions, checking a plan in doubt, or researching what distinguishes a good script. They are not part of the default pipeline: across three test runs they changed the script in one place (an ending that had not been stated), cost 10 to 25 minutes each, and share the session's API quota, which killed a session with 14 rate-limit errors. The lint is the default gate; the expert is the default judge.

Run them only after the write session has ended, one at a time, in the foreground, from the project directory. Both talk to any chat endpoint that speaks the OpenAI-compatible chat/completions format, configured with `DS_API_BASE`, `DS_API_KEY` and `DS_MODEL` (or `--base-url`, `--api-key-env`, `--model`; `references/agents.md`). Use a model that reasons: judges without reasoning mark absent facts as present. `--concurrency 4` keeps most rate limits happy; each audit makes about 100 to 150 calls.

```bash
python3 <skill>/scripts/tension_curve.py --script script.md --samples 20 --out audit/payoff.json
python3 <skill>/scripts/fact_audit.py script.md --facts research/facts.md --json audit/facts.json
```

## Payoff audit (`tension_curve.py`)

Reads `payoffs:` from the frontmatter. Reports three things per beat: where the narration first **states** each payoff (must match the planned beat, never earlier, never unpaid); how far each payoff is **guessable** from the narration so far; and a **control** run with no narration, the prior-knowledge floor. For famous subjects the control is low and only the stated audit means anything. Add `--guess` to force the guess curve. Read the stated audit first.

## Fact audit (`fact_audit.py`)

Every VO line with a fact tag is judged against the ledger rows it cites (date, claim, confidence, note), twice, majority verdict: SUPPORTED, EMBELLISHED (facts right, imagery or motive added; the failure mode experts attack), EXAGGERATED (magnitude or certainty beyond the ledger), NOT_COVERED, CONTRADICTED, UNSTABLE (judges disagreed). Exits with code 2 on CONTRADICTED. Questions and short fragments are skipped.

## Turning audit output into findings

Write `audit/FINDINGS.md` yourself: one numbered line per item you want fixed, `number | beat | finding | suggested fix`, facts first, then structure, then ear, plus the lines you reviewed and declined. Never loop an audit to 100 percent: a reasoning judge moves 5 to 10 percent of its verdicts between runs, so a loop that chases a clean run overfits the judge. Most NOT_COVERED and EMBELLISHED lines are rhetoric sitting on a tagged line; check EXAGGERATED and CONTRADICTED against the source yourself before they become findings.
