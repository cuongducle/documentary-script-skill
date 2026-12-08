# Project files and formats

Contents: brief.md, research/sources.md, research/facts.md, research/notes.md, research/timeline.md, research/open-questions.md, packaging.md, script.md (plan and film), audit/, revision-log.md.

One directory per film. Ids are stable across files: `S01..` sources, `F001..` facts (F900 and up for rows added while drafting), `Q1..` quotes, `T1..` twist candidates, `A1..` affection details, `B01..` beats.

## `brief.md`

Copy `assets/brief.template.md`. Fields: question (what the film answers), why_care (within one minute), audience (what they already believe), language, length_minutes, format (16:9 or 9:16, faceless or host), visual_budget (what can be made or licensed), constraints (legal, platform, brand), reviewer (a named person or role, with a one-line reason), references (films or articles the user admires, optional).

## `research/sources.md`

```
| id | type | citation | url or shelf mark | accessed | note |
| S01 | primary | Cunningham v. Brown, 265 U.S. 1 (1924) | https://... | 2026-12-08 | receivership figures |
```

`type` is primary (court record, letter, contemporaneous press, ledger), secondary (book, article built on records), tertiary (encyclopedia, recap).

## `research/facts.md` (the ledger)

```
| id | date | who | claim | source | type | confidence | note |
| F001 | 1920-07-26 | Ponzi | stopped taking new investments at noon and offered an audit | S01, S04 | primary + secondary | A | S01 gives the time; S04 the date |
```

One checkable claim per row; `who` is the person or entity the claim is about (the timeline is grouped by it); `confidence` A = two independent sources or one official record, B = one solid source or two retellings with one shared origin (name it), C = legend or the subject's own telling; `note` holds disagreement and whether a hedge is needed on screen. Conversions: `type: computed`, formula and multiplier source in the note.

## `research/notes.md`

Copy `assets/notes.template.md`. Four sections: Quotes (`Q1 | who | verbatim text | source`), Twist candidates (`T1 | the fact | source`), Affection details (`A1 | the detail | source`), Story feel (under 300 words).

## `research/timeline.md`

`date | who | event | F-id`, earliest first, one combined chronology.

## `research/open-questions.md`

`Q1 | question | what the sources say | action` with action = hedge on screen, ask the reviewer, or drop.

## `packaging.md`

Copy `assets/packaging.template.md`. Six parts: the competition scan (five biggest videos, their angle, the gap), the audience, five title candidates scored with the checklist in `references/packaging.md`, three thumbnail concepts (subject, metaphor, text, palette), the promise in one sentence with the beat that cashes it, the emotion target with the viewer's "so what", and the measurement plan after upload. The chosen title, thumbnail and promise go into the script's frontmatter.

## `script.md`

The plan and the film in one file. Skeleton in `assets/script.template.md`. Two frontmatter examples, one for a subject that is a person and one for a subject that is a question; the beat metadata is the same for every genre.

```
---
title: Ponzi: The Financial Idiot Who Scammed the World
thumbnail: Ponzi's 1920 mug shot, small and smiling, under a black banner reading "SCAMMED THE WORLD"; gold and black
promise: by the end of the first minute you will have watched a crowd beg a smiling man to take its money and asked where the money comes from
genre: rise and fall
drive: character
language: en
target_minutes: 14
wpm: 150
names: Ponzi, Rose, Boston, School Street
protagonist: Charles Ponzi
want: to be somebody
obstacle: the arithmetic
stakes: the savings of the people in line on School Street
competing_answers: a con man from the first note; a dreamer who half-believed his own machine
question: why did thousands of careful people hand their savings to a man with no business behind him, and who paid?
controlling_idea: every dollar of proof they were shown was real, and every dollar of it came from the next person in line
misconception: I would never fall for it
structure: cold_open=curiosity, act1=suspense, act2=suspense, act3=surprise
arc: rise to July 26, crash in August, one last good afternoon, the long descent to a ward in Rio
reversals: B06, B09
payoffs: how was he paying the fifty percent? = with later investors' money (B05) || how big did it get? = about a million dollars a week by July (B06) || what did the crash cost? = under thirty cents on the dollar (B11) || what happened to those who got out in time? = the Supreme Court made them give it back (B11) || what happened to him? = prison, deportation, a Rio charity ward in 1949 (B12)
---
```

```
---
title: Why the Young Died
genre: science explainer
drive: question
language: en
target_minutes: 11
wpm: 150
names: 1918, influenza, Philadelphia, Camp Devens
protagonist: the question of why the 1918 influenza killed healthy twenty-year-olds
want: the mechanism
obstacle: a virus leaves no trace in the records of 1918; the answer had to wait for preserved tissue and modern genetics
stakes: the same immune response sits in every reader
competing_answers: the virus was uniquely vicious; the victim's own immune system was
question: what killed the young adults of 1918, the virus or the body's answer to it?
controlling_idea: the stronger the immune system, the worse the storm
misconception: a pandemic kills the old and the weak
structure: cold_open=curiosity, act1=suspense, act2=suspense, act3=surprise
arc: from mystery to the first failed explanation, to the 2005 genetic proof, to the lesson for the next one
reversals: B04, B08
payoffs: what did the records show about who died? = healthy adults aged 20 to 40, not the old (B02) || what was the first explanation and why did it fail? = a bacterial infection that antibiotics would later not explain (B04) || what did the 1918 genome prove and when? = an avian-like virus recovered from preserved tissue in 2005 (B08) || what actually killed them? = an overreaction of a young immune system, a cytokine storm (B09)
---
```

A beat:

```
## B01 | The window | 0:00-0:55
act: 1
function: drop the viewer into the day the crowd came to take everything back
reveal: one man paid out over a million dollars in a day, in cash, in public
withhold: that there is no business behind the door
open_loop: where is the money coming from?
close_loop: none
tension_mechanism: curiosity, the outcome shown before the events that led to it
stakes: the savings in the crowd's fists
emotion: awe shading into unease (valence +1)
visual_anchor: the queue four abreast from City Hall, fists full of bills, the straw hat at the door
interiority: no
affection: no
facts: [F045, F048]
quotes: []
VO:
Work shirts. Bank books. Fists full of cash, four abreast from City Hall down School Street. [F045]
...
VISUAL: ...
TEXT: Boston. July 26, 1920.
AUDIO: ...
```

Parser rules: beat headers `## Bnn | title | start-end`; metadata lines are `lowercase_key: value` between the header and `VO:`; the VO block runs until a production cue (`VISUAL:`, `TEXT:`, `AUDIO:`, `NOTE:`) or the next header; a tag anywhere on a VO line covers the line; `(valence +n)` in the emotion line is what the lint reads for reversals.

## `audit/`

`report.txt` and `lint.json` from the lint; `FINDINGS.md` written by the caller (`number | beat | finding | suggested fix`); (`references/audits.md`).

## `revision-log.md`

One line per pass or finding: date, trigger, beats touched, what changed or why nothing changed.
