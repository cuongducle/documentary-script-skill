#!/usr/bin/env python3
"""Fact audit for a documentary script, in the spirit of FActScore (Min et al., EMNLP 2023).

Every VO sentence that carries a source tag is checked by a reasoning judge against the ledger claims
of the same beat: SUPPORTED, EXAGGERATED (stronger than the ledger), NOT COVERED (ledger has nothing for it),
or CONTRADICTED. FActScore is the share of supported sentences. Judges must reason; a judge without
reasoning marks missing facts as present.

usage: fact_audit.py SCRIPT.md --facts research/facts.md [--json OUT] [--concurrency 4] [--repeat 2]
       [--model glm-5.4] [--provider zai|openai|ollama]
Optional audit, run by the caller after the write session (references/audits.md).

Fact ids come from the beat's `facts:` metadata line (ids must exist in the ledger). Sentences whose beat
has no fact ids are reported as UNCHECKED.
"""
import argparse
import concurrent.futures as cf
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import lint_script as L          # noqa: E402  (sentence splitting and parsing)
import tension_curve as T        # noqa: E402  (chat with provider resolution and retries)

SYSTEM = (
    "You audit a documentary narration against its research ledger. You get the LEDGER claims (with confidence notes) "
    "for one beat and one SENTENCE from the narration. Classify the sentence: SUPPORTED if the ledger claims entail it "
    "(paraphrase and rounding fine); EMBELLISHED if the facts are right but the sentence adds imagery, an intensifier, a motive "
    "or a feeling the ledger does not document ('he dreams too much', 'terrified', 'the bank that laughed him out'); "
    "EXAGGERATED if it changes a magnitude or states as certain what the ledger hedges; NOT_COVERED if the ledger says nothing "
    "about its content; CONTRADICTED if the ledger says otherwise. A ledger confidence of C (legend, subject's own story) requires the sentence "
    "to hedge ('by his own account', 'the story goes'); without the hedge, rate EXAGGERATED. Reply with one word."
)


def load_ledger(path):
    """facts.md -> dict id -> row(date, who, claim, source, type, confidence, note), mapped by the table header so a
    missing `who` column or a different column order still parses."""
    rows, header = {}, None
    if not path or not Path(path).exists():
        return rows
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        if not line.startswith("|"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if all(re.fullmatch(r":?-+:?", c) for c in cells if c):
            continue
        if header is None:
            header = [c.lower() for c in cells]
            continue
        r = {h: (cells[i] if i < len(cells) else "") for i, h in enumerate(header)}
        fid = r.get("id", "")
        if not re.fullmatch(r"F\d+", fid):
            continue
        rows[fid] = dict(id=fid, date=r.get("date", ""), who=r.get("who", ""), claim=r.get("claim", ""), source=r.get("source", ""),
                         type=r.get("type", ""), confidence=(r.get("confidence", "") or "").strip()[:1].upper(), note=r.get("note", ""))
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("script")
    ap.add_argument("--facts", required=True)
    ap.add_argument("--json", "--out", dest="json")
    ap.add_argument("--concurrency", type=int, default=4)
    ap.add_argument("--repeat", type=int, default=2, help="judgments per sentence; majority verdict (1 disables)")
    ap.add_argument("--model")
    ap.add_argument("--provider", default="zai", choices=["zai", "openai", "ollama"])
    ap.add_argument("--base-url")
    ap.add_argument("--api-key-env")
    a = ap.parse_args()
    cfg = T.resolve_provider(a)
    if not cfg["key"]:
        raise SystemExit("no API key for the judge (see tension_curve.py header)")

    meta, beats = L.parse(a.script)
    lang = meta.get("language", "en").lower()
    names = {n.strip().lower() for n in meta.get("names", "").split(",") if n.strip()}
    ledger = load_ledger(a.facts)
    if not ledger:
        raise SystemExit(f"no ledger rows found in {a.facts}; expected lines like '| F001 | date | claim | source | type | A | note |'")

    jobs = []
    unchecked = 0
    for b in beats:
        ids = [x for x in re.findall(r"F\d+", b["meta"].get("facts", "")) if x in ledger]
        missing = [x for x in re.findall(r"F\d+", b["meta"].get("facts", "")) if x not in ledger]
        if missing:
            print(f"note: {b['id']} cites ids not in the ledger: {', '.join(missing)}", file=sys.stderr)
        claims = "\n".join(f"{i}: {ledger[i]['claim']} [{ledger[i]['confidence']}; {ledger[i]['note']}]" for i in ids)
        rows_by_source = {}
        for fid, row in ledger.items():
            for sid in re.findall(r"S\d+", row.get("source", "")):
                rows_by_source.setdefault(sid, []).append(fid)
        for ln in b["vo_lines"]:
            if "[" not in ln:
                continue
            tags = re.findall(r"\[([^\]]+)\]", ln)
            f_ids = [x for t in tags for x in re.findall(r"F\d+", t) if x in ledger]
            s_ids = [x for t in tags for x in re.findall(r"S\d+", t)]
            line_ids = f_ids or [fid for sid in s_ids for fid in rows_by_source.get(sid, [])] or ids
            mode = "fact tags" if f_ids else ("source tags (broad)" if s_ids and line_ids else "beat ids")
            missing_f = [x for t in tags for x in re.findall(r"F\d+", t) if x not in ledger]
            if missing_f:
                print(f"note: {b['id']} cites fact ids not in the ledger: {', '.join(missing_f)}", file=sys.stderr)
            claims = "\n".join(f"{i} ({ledger[i]['date']}): {ledger[i]['claim']} [{ledger[i]['confidence']}; {ledger[i]['note']}]" for i in line_ids) if line_ids else "(no ledger rows)"
            for s in L.split_sentences(ln, lang):
                bs = L.bare(s)
                if not bs:
                    continue
                # questions are not claims; short fragments without a number are style, not claims;
                # on lines without fact ids, also skip lines that do not look factual
                if bs.endswith("?") or (len(bs.split()) < 5 and not re.search(r"\d", bs)) or (not f_ids and not L.looks_factual(bs, lang, names)):
                    continue
                if not line_ids:
                    unchecked += 1
                    continue
                jobs.append(dict(beat=b["id"], sentence=bs, claims=claims, mode=mode))

    def classify(v):
        v = v.strip().upper()
        for k in ("SUPPORTED", "EMBELLISHED", "EXAGGERATED", "NOT_COVERED", "CONTRADICTED"):
            if k in v:
                return k
        return None

    def judge(job, _=None):
        votes = []
        for _r in range(max(1, a.repeat)):
            for cap in (1200, 2000):
                v = T.chat(cfg, [dict(role="system", content=SYSTEM), dict(role="user", content=f"LEDGER:\n{job['claims']}\n\nSENTENCE:\n{job['sentence']}\n\nAnswer (one word):")], 0.0, cap, think=True)
                k = classify(v)
                if k:
                    votes.append(k); break
            else:
                votes.append("UNREADABLE")
        if a.repeat <= 1:
            return votes[0]
        best = max(set(votes), key=votes.count)
        if votes.count(best) == 1 and len(votes) > 1:
            return "SPLIT:" + "/".join(votes)
        return best

    results = []
    with cf.ThreadPoolExecutor(max_workers=a.concurrency) as ex:
        for job, verdict in zip(jobs, ex.map(judge, jobs)):
            job["verdict"] = verdict
            results.append(job)
            if verdict != "SUPPORTED":
                print(f"{verdict:12} {job['beat']} [{job['mode']}]  {job['sentence'][:110]}", flush=True)

    for r in results:
        if r["verdict"].startswith("SPLIT:"):
            r["verdict"] = "UNSTABLE"
    counts = {k: sum(1 for r in results if r["verdict"] == k) for k in ("SUPPORTED", "EMBELLISHED", "EXAGGERATED", "NOT_COVERED", "CONTRADICTED", "UNREADABLE", "UNSTABLE")}
    total = len(results)
    score = counts["SUPPORTED"] / total if total else 0
    print(f"\nchecked {total} tagged sentences ({unchecked} in beats without fact ids remain unchecked)")
    print("FActScore-style support rate: {:.0%}  supported {} | embellished {} | exaggerated {} | not covered {} | contradicted {} | unreadable {} | unstable {}".format(score, *[counts[k] for k in ("SUPPORTED", "EMBELLISHED", "EXAGGERATED", "NOT_COVERED", "CONTRADICTED", "UNREADABLE", "UNSTABLE")]))
    print("EMBELLISHED lines are where storytellers get attacked by experts: keep only what a source documents, or frame it as the narrator's reading")
    print(f"judgments per sentence: {max(1, a.repeat)}; UNSTABLE means the judges disagreed, treat as a line to read yourself")
    print("target: 100% supported or deliberately hedged; every CONTRADICTED sentence must be fixed before the expert reads it")
    modes = {}
    for r in results:
        modes[r["mode"]] = modes.get(r["mode"], 0) + 1
    print("evidence used per sentence:", modes, "| tag sentences with fact ids [F012] for exact matching")
    if a.json:
        Path(a.json).parent.mkdir(parents=True, exist_ok=True)
        Path(a.json).write_text(json.dumps(dict(script=a.script, score=round(score, 3), counts=counts, unchecked=unchecked, results=results), ensure_ascii=False, indent=1))
    if counts["CONTRADICTED"]:
        sys.exit(2)


if __name__ == "__main__":
    main()
