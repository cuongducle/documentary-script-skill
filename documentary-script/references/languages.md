# Language notes

Numbers are starting points, scaled from cross-language syllable rates (Japanese about 7.8, Spanish 7.8, English 6.2, German 6.0, Vietnamese 5.2, Mandarin 5.2 syllables per second at conversational speed; Pellegrino, Coupé and Marsico 2011) and slowed for narration. Measure the real rate with TTS on the first two beats and put it in `wpm:` (tokens per minute; a token is a space-separated word for Latin scripts, a character for Japanese and Chinese).

| Language | Narration rate | Sentence ceiling | Watch for |
|---|---|---|---|
| English | 140 to 160 wpm (fast channels reach 200) | 25 words, aim under 15 | grade 5 to 8 reading level; contractions; numbers compared to familiar things |
| German | 120 to 140 wpm | 22 words | subordinate clauses pile up; split them. Finance topics: no wording that reads as investment advice (Anlageberatung). Living persons: strict personality rights. Archival: no fair use, only the narrow quotation right of § 51 UrhG, so prefer public domain, licensed or self-made visuals |
| Vietnamese | 180 to 220 tokens per minute | 30 tokens | too many Sino-Vietnamese abstractions in a row; keep the subject explicit so TTS stress lands right |
| Japanese | 300 to 350 characters per minute | 45 characters | です・ます narration; avoid the "AI illustration" look that Japanese viewers flag; policy scrutiny is high for synthetic channels |
| Chinese | 240 to 280 characters per minute | 40 characters | 拉片 (frame-by-frame breakdown) culture: viewers notice structural borrowing; keep the turn (转) visible |

## Structure travels, wording does not

The workflow stages and the gates are language independent. What changes:

- Question cadence: some languages soften questions into statements ("what is striking is..."). For the lint, keep at least one true question per 90 seconds so the parser sees the loop.
- Honesty markers: add the language's hedges to the `LANG` table in `scripts/lint_script.py` if the lint reports zero while the script clearly hedges.
- Names and dates: the "factual sentence" heuristic looks for digits and capitalized names; it is weaker in scripts without capitalization, so tag every sentence that carries a fact.

## Translation pass

When the film is written in one language and voiced in another, run the lint on the voiced language with its own `wpm`. Do not translate sentence by sentence: re-split sentences to the target ceiling, and re-check tags, because translated numbers and names lose their tags most easily.
