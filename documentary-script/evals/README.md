# Evaluations for this skill

Format follows Anthropic's skill-creator: `evals.json` holds the prompts with expected outputs and assertions; a run is graded into `grading.json` with `text`, `passed`, `evidence` per expectation and a `pass_rate`; results are compared against a baseline (the same prompt without the skill, or the previous version of the skill) across iterations. Build evaluations before extending the documentation; test on every model the skill will run on; watch how the agent navigates the files.

## Scenarios

| id | name | genre | drive | length | what it tests |
|---|---|---|---|---|---|
| 1 | rise-and-fall-ponzi | rise and fall | character | 14 min | the baseline genre; court records as sources; payoffs and withholding |
| 2 | science-explainer-1918-flu | science explainer | question | 11 min | a subject that is not a person; expectation flips as reversals; number density |
| 3 | investigation-isdal-woman | investigation | event | 12 min | ethics (presumption of innocence, naming), honesty about an unsolved case |
| 4 | issue-insulin-pricing | issue, system | system | 12 min | no single protagonist; data with provenance; rival explanations; a leverage point |

## Running one evaluation

1. New project directory; paste the prompt as `TASK.md` (add the standard rules from `assets/TASK.template.md`); start a session with the skill; note model, agent, time.
2. Grade: `python3 <skill>/scripts/grade_eval.py PROJECT --transcript <transcript.jsonl>`; it writes `PROJECT/audit/grading.json` and prints PASS, FAIL or SKIP per assertion. `turns` is SKIP without a transcript (JSON Lines, one message per line with a role field).
3. Baseline: the same prompt without the skill, graded the same way. Record both, with time, turns and tokens, wherever the owner keeps run logs (outside the skill).
4. Read the VO aloud and add one line of human judgement; the assertions cannot see whether the film moves anyone.

## Intake test

With an underspecified request ("write me a documentary script about insulin prices") the session asks at most 3 questions in one message, each with a default, and asks nothing a default can answer. With a complete task file it asks nothing and writes `brief.md` with its `assumptions:` line.

## Triggering test

`trigger_queries.json` holds should-trigger and should-not-trigger requests, near-misses included, for the description. Method: advertise a stub skill whose only content is the candidate description, next to whatever other skills the agent normally sees; run each raw query in a session that has nothing but a file-read tool; the skill counts as triggered when the model's first action is to read the stub, and as not triggered when it answers without reading anything. A run that ends without a model message is an error and is retried, never counted as a decision. Measure at the thinking level the owner actually uses, with at least two samples per query; scores on 20 queries move by about 0.2 between runs. The harness is agent-specific (it parses one agent's event stream), so it lives outside this skill; `evals/trigger_queries.json` is the portable part.

Result of the first optimization (December 2026): the original description missed "fact check this narration" and "fix the grammar in my narration script"; three loop iterations and a hand merge gave the current description, which triggers on every should-trigger query and still mis-triggers about one time in three on two near-misses that contain the word "documentary" (a 60-second Short, an edit decision list). A narration script for an audio-only documentary counts as in scope.

## Baseline

Without the skill, the same model asked for a documentary script produced an unsourced narration of about 2,000 words in one turn: no ledger, no plan, popular figures instead of records, no stated uncertainties. The skill exists to change exactly those five things; a run that regresses on any of them fails even when the lint passes.
