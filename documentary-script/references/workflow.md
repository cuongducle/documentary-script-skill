# Workflow: one session, few turns, work batched

Contents: Step 0 read and brief, Step 1 research, Step 2 packaging, Step 3 plan, Step 4 voice-over, Step 5 handoff, Step 6 fix, When something goes wrong.

Settings: inherit the caller's model and thinking level. Budget for a 14-minute film: 24 research tool calls, about 18 turns in total, one draft, one lint pass, one fix pass, one confirming lint. Run the lint; do not read the scripts' source. Do not audit your own script inside this session: the audit is a separate short session in a fresh context (`references/audits.md`).

**Batching rule.** One turn, many calls. Issue every independent read, search and write of a step together: four searches in one turn, three pages in one turn, the notes and ledger rows of the last batch in the same turn as the next batch of pages. Never poll, never wait, never re-read a file you wrote. Write each file once, then edit in place. A turn that carries more than three pages thinks for minutes and writes worse rows.

## Step 0: read and brief (1 turn)

Read `SKILL.md`, this file, your row of `references/genres.md` and only your language's row in `references/languages.md`; read `references/format.md` before your first file and `references/packaging.md` at Step 2. Intake as `SKILL.md` says: a complete task file is answered, an incomplete interactive request gets at most 3 questions with defaults. Write `brief.md` (copy `assets/brief.template.md`): question, why_care, audience, language, length, format, visual_budget, constraints, reviewer with a one-line reason, sources, assumptions. Choose the genre and drive now, since they decide what to hunt for while researching.

## Step 1: research (at most 6 turns, 24 tool calls)

Decide what is true, contested and unknown. Do not plan the film yet.

1. First turn: up to 4 searches with the agent's web search tool (long results). Sources that render well through a page reader: govinfo.gov or law.cornell.edu for full court opinions, .gov and .edu pages, museum and archive sites, Google Books, newspaper archives, JSTOR abstracts. Sources that do not: Justia (syllabus only), pulitzer.org (JavaScript), old Time URLs (redirects), login-walled press. Wikipedia and other encyclopedias are a map for names, dates and sources, never the cited source for a load-bearing claim.
2. Next turns: at most 3 pages per turn with the agent's page reader (plain text; museum and Drupal sites return navigation junk first), and in the same turn append the rows of the previous batch. Stop at 24 tool calls even if more could be found.
3. Files, written incrementally in `research/` (formats in `references/format.md`):
   - `sources.md`: id, type, citation, URL or shelf mark, access date, note.
   - `facts.md`, the ledger: one claim per row with date, who, claim in one sentence, source ids, type, confidence, note. A = two independent sources or one official record; B = one solid source, or two retellings that share one origin (name it); C = legend or the subject's own later telling. Conversions: `type: computed` with the formula and the multiplier's source. Ids F900 and up are reserved for rows added while drafting. Copy exact headline or quote wording into the row when a line will quote it.
   - `notes.md`: Quotes (Q1..) in the protagonist's own words at the emotional moments, verbatim, with source; Twist candidates (T1..), true facts a non-expert cannot see coming; Affection details (A1..), documented charm, humor, underdog facts; Story feel, under 300 words.
   - `timeline.md`: one combined chronology, `date | who | event | F-id`, earliest first.
   - `open-questions.md`: `Q1 | question | what the sources say | action` (hedge on screen, ask the reviewer, drop).
4. Done when: 10 sources or more with 2 primary or official among them; every load-bearing claim graded A or B and every C-grade row marked as the subject's own telling; at least 1 twist candidate, 3 quotes in the protagonist's own words, 1 affection detail; every dated event the story needs in the timeline.

Never copy page text into the files. Claims, quotes, notes only.

## Step 2: packaging (1 to 2 turns)

Title, thumbnail and the first thirty seconds are one promise (`references/packaging.md`); decide them before the plan, because beat 1 has to cash the promise. Write `packaging.md` from `assets/packaging.template.md`: the competition scan (two searches: the five biggest videos on the subject and the gap), the audience, five title candidates scored with the checklist, three thumbnail concepts, the promise in one sentence, the emotion target with the viewer's "so what", and the measurement plan after upload. In an interactive session show the two best titles and the best thumbnail and let the user choose; in a non-interactive session choose by score and record the choice under `assumptions:` in `brief.md`.

Done when: a title names the subject and a turn, is 30 to 60 characters with at most two numbers, and every claim in it has a ledger row; the thumbnail is one recognizable subject with a metaphor of the turn; the promise names what beat 1 shows; the emotion target is awe, anger or anxiety, or a reason is given for another.

## Step 3: the plan (2 to 3 turns)

Write the frontmatter and every beat's metadata in `script.md` exactly as in `assets/script.template.md`, then run `lint_script.py script.md --plan --facts research/facts.md` and fix what it lists. The plan is the film; everything after it is execution. The chosen `title:`, `thumbnail:` and `promise:` from `packaging.md` go into the frontmatter; beat 1's reveal is the moment the promise names, and its emotion line starts with the emotion target. One beat in act one carries the viewer's "so what". `references/format.md` has the formats and two worked examples, one for a subject that is a person and one for a subject that is a question.

**Genre and drive** (frontmatter `genre:` and `drive:`): one row of `references/genres.md`. The subject may be a person, a company, a question, an event, a system, a place or an idea.

**Angle** (frontmatter): the subject, want, obstacle, stakes, dramatic question, filled as `references/genres.md` says for that drive. If the outcome is known to the viewer, the question is never "what happened" but "why, and what did it cost". Two competing answers a fair viewer could believe until late. One-sentence controlling idea; the misconception the film overturns.

**Payoffs**: three to five `question = gold answer (Bnn)` items, one fact each (a semicolon means two), covering mechanism, scale, cost, final twist, fate. `(Bnn)` is the beat that reveals it. One twist comes from `notes.md`.

**Discourse structure** per act: curiosity (outcome first, then back), suspense (events in order, the experience of the outcome postponed) or surprise (one genuine turn); the reasons are in `SKILL.md`. Write `structure: cold_open=curiosity, act1=suspense, act2=suspense, act3=surprise`. Never the inverted pyramid.

**Arc**: the subject's fortune, or the viewer's expectation of it, declared per beat as `emotion: <words> (valence +n)`, n from -2 to +2, with at least two real reversals in a 13-beat film: a turn of fortune, a hypothesis that fails, evidence that flips the case. The lint reads the declaration, never the words.

**Beats**, 45 to 120 seconds each, each with `act:`, function, reveal, withhold, open_loop, close_loop (or `none`), tension_mechanism, stakes, emotion with valence, visual_anchor, `interiority: yes|no`, `affection: yes|no`, `facts: [F..]`, `quotes: [Q..]`.
- Cold open is a scene with a human moment at a point of high tension, never dates or context. Minute one carries the stakes; by minute two the protagonist is on screen.
- A new question every 30 to 60 seconds; a 120-second beat needs two, one in each half. Each loop names the specific missing piece.
- Each payoff is revealed at its planned beat and not before: no quoted line may give the mechanism away early. The mechanism waits for the turn at the end of act one; the cost waits for the final act.
- One interiority beat per act (`interiority: yes`): a person the subject touches, from inside, through their own documented words (a Q id) or a documented physical detail. One care beat in act one (`affection: yes`): something that makes the viewer care.
- Two or three honesty moments. A visual anchor per beat. The last beat calls back the cold open image or line.

## Step 4: the voice-over (3 turns to write, 3 to pass the lint)

Write the VO and the `VISUAL:`, `TEXT:`, `AUDIO:` cues in three chunks of four or five beats, each chunk one edit.
- For the ear: average 10 to 18 words a sentence, none over 25 (22 German, 30 Vietnamese tokens, 45 Japanese characters); reading level around grade 5 to 8 for English. Mix short punches with longer builds.
- Concrete nouns, active verbs, one idea a sentence, numbers compared to familiar things. At most 6 numbers in a beat; past that a beat reads as a report, and viewers stop converting figures into images.
- Quotes verbatim from `notes.md` or the ledger row, attributed, with their fact tag. A fact tag anywhere on a VO line covers the whole line; names listed in `names:` need no tag.
- Leave silence for images; write music and sound cues where the emotion turns. No big emotional beat before the context that earns it.
- The controlling idea is said once, in the viewer's words. A second statement is preaching.

Then, in one turn, run the lint and read its report; in the next, fix by beat: every question gap it lists, long sentences, untagged factual lines, number-heavy beats, drift. A WARN you keep goes into `revision-log.md` with its reason. Confirm with one more lint.

```bash
python3 <skill>/scripts/lint_script.py script.md --facts research/facts.md --json audit/lint.json | tee audit/report.txt
python3 <skill>/scripts/lint_script.py script.md --print-vo 2   # first beats, to time with TTS
```

## Step 5: handoff (1 turn)

`handoff.md` under 120 lines: the chosen title, thumbnail and promise; VO only, one paragraph per beat; sources with links; contested claims and the exact hedge used; three questions for the expert reviewer; risks (living persons, companies, archival rights, platform policy); the measurement plan from `packaging.md`. The shot list lives in `script.md`. Append one line per pass to `revision-log.md`. Print a summary of 8 lines: beats, estimated minutes, lint result, accepted WARNs, the three things an expert should check first.

## Step 6: fix, only when the caller has findings (a short follow-up session)

The caller reads `script.md` against `research/facts.md` and writes `audit/FINDINGS.md` (`number | beat | finding | suggested fix`). A follow-up session reads `script.md`, `research/facts.md` and that file, fixes in order of severity (wrong facts, then claims stronger than the ledger, then structure, then ear), lowers claims to what the source says or adds the hedge ("by his own account", "the story goes", "no one knows"), never adds a fact that is not in the ledger, runs the lint, and appends to `revision-log.md`. Done when every numbered finding is closed or declined with a reason. Do not re-audit.

## When something goes wrong

| Symptom | Likely cause | Fix |
|---|---|---|
| The lint lists fact ids not in the ledger | a number or name was written from memory | find the source, add the row (F900 and up), or cut the sentence |
| A payoff is first said before its planned beat | a quoted line or an early beat gave the mechanism away | move the line to the planned beat, or change the plan on purpose and record why |
| A beat carries more than 8 numbers | research gathered more figures than the ear can hold | keep the 6 that carry the story, turn the rest into an image or drop them |
| A stretch over 90 seconds has no question | the beat informs instead of opening a loop | add the specific question the viewer is waiting for, or shorten |
| The research budget ran out before 10 sources | pages that render badly through the reader (Justia, JavaScript sites, old redirects) | switch to the source types listed in Step 1; take what the ledger has and say so in the handoff |
| The session lost its way late in the run | too much in one context: research, plan, draft and self-review together | keep the audit in its own short session (`references/audits.md`); write each file once |
| Quotes in the VO differ from `notes.md` | the quote was paraphrased from memory | copy the exact words; a paraphrase is written without quotation marks |
| The film reads as a lecture | beats inform in chronology and never withhold | choose the discourse structure per act again (`references/genres.md`) and rewrite the withhold lines before the VO |
| The title is an abstraction or names nobody | the script was planned before the packaging | write `packaging.md` (`references/packaging.md`): subject plus turn, then let beat 1 cash the promise |
| Beat 1 does not show what the title implies | the cold open was written for the film, not the promise | rewrite beat 1 as the moment the promise names; keep the scene, move context later |
| The agent cannot run Python | no shell | the caller runs the lint and pastes `audit/report.txt` back into the session |
