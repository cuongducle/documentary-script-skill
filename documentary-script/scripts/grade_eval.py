#!/usr/bin/env python3
"""Grade a finished documentary-script project against the skill's evals (expectations with text, passed, evidence;
expectations with text, passed, evidence; summary with pass_rate; eval_feedback with suggestions).

Deterministic wherever possible; subjective qualities (does the film move anyone) stay with the human reader.

usage: grade_eval.py PROJECT_DIR [--transcript transcript.jsonl ...] [--max-turns 18] [--json OUT]
Writes PROJECT_DIR/audit/grading.json unless --json says otherwise.

Constants and why: 10 sources with 2 primary or official (research done-when), 3 quotes and 1 twist and 1 care
detail (the minimum that lets the plan pay off), 2 reversals and 3 payoffs (story-shape research), 6 numbers a
beat (ear limit measured on real drafts), 18 model turns (the batching budget). Change them in evals/evals.json
if the brief sets another budget.
"""
import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import lint_script as L  # noqa: E402


def norm(s):
    s = s.replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"')
    return re.sub(r"\s+", " ", s).strip().lower()


def run_lint(script, facts, plan=False):
    import tempfile
    with tempfile.NamedTemporaryFile(suffix=".json", delete=False) as tf:
        tmp = tf.name
    cmd = [sys.executable, str(HERE / "lint_script.py"), str(script)]
    if plan:
        cmd.append("--plan")
    cmd += ["--facts", str(facts), "--json", tmp]
    r = subprocess.run(cmd, capture_output=True, text=True)
    try:
        return json.loads(Path(tmp).read_text(encoding="utf-8"))
    except Exception:
        return {"issues": [{"level": "FAIL", "message": (r.stderr or r.stdout)[:300]}]}
    finally:
        Path(tmp).unlink(missing_ok=True)


def table_rows(path):
    _, rows = L_parse_table(path)
    return rows


def L_parse_table(path):
    rows, header = [], None
    if not path or not Path(path).exists():
        return header, rows
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        if not line.startswith("|"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if all(re.fullmatch(r":?-+:?", c) for c in cells if c):
            continue
        if header is None:
            header = [c.lower() for c in cells]
            continue
        rows.append({h: (cells[i] if i < len(cells) else "") for i, h in enumerate(header)})
    return header, rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("project")
    ap.add_argument("--transcript", "--session", dest="session", nargs="*", default=[], help="transcript files of the writing session(s) in JSON Lines, one message per line with a role field; used to count model turns")
    ap.add_argument("--max-turns", type=int, default=18)
    ap.add_argument("--json")
    a = ap.parse_args()
    P = Path(a.project)
    res = []

    def check(key, text, passed, evidence):
        res.append(dict(key=key, text=text, passed=bool(passed), evidence=evidence))

    # --- research
    src = table_rows(P / "research" / "sources.md") if (P / "research" / "sources.md").exists() else []
    primary = sum(1 for r in src if any(w in (r.get("type", "") + r.get("note", "")).lower() for w in ("primary", "official", "court")))
    check("sources", "At least 10 sources with at least 2 primary or official", len(src) >= 10 and primary >= 2, f"{len(src)} sources, {primary} primary or official")
    _, rows = L_parse_table(P / "research" / "facts.md")
    facts = {r.get("id", ""): r for r in rows if re.fullmatch(r"F\d+", r.get("id", ""))}
    bad_c = [fid for fid, r in facts.items() if (r.get("confidence", "") or "").upper().startswith("C")
             and not re.search(r"own|legend|autobiograph|self|map|telling", (r.get("note", "") + r.get("type", "")).lower())]
    check("ledger", "Every C-grade row is marked as the subject's own telling, a legend or a map", len(facts) > 0 and not bad_c, f"{len(facts)} rows; unmarked C rows: {', '.join(bad_c[:5]) or 'none'}")
    notes = (P / "research" / "notes.md").read_text(encoding="utf-8") if (P / "research" / "notes.md").exists() else ""
    nq, nt, na = len(re.findall(r"^\|?\s*Q\d+\s*\|", notes, re.M)), len(re.findall(r"^\|?\s*T\d+\s*\|", notes, re.M)), len(re.findall(r"^\|?\s*A\d+\s*\|", notes, re.M))
    check("notes", "At least 1 twist candidate, 3 quotes in a person's own words, 1 care detail", nt >= 1 and nq >= 3 and na >= 1, f"twists {nt}, quotes {nq}, care details {na}")
    check("timeline", "research/timeline.md exists with at least 10 dated lines", (P / "research" / "timeline.md").exists() and sum(1 for l in (P / "research" / "timeline.md").read_text(encoding="utf-8").splitlines() if re.match(r"^\|?\s*\d{3,4}", l)) >= 10, "timeline lines dated")

    # --- plan and script
    script = P / "script.md"
    if not script.exists():
        check("script", "script.md exists", False, "no script.md")
    else:
        meta, beats = L.parse(script)
        check("plan", "Frontmatter declares genre, drive, a four-part structure, an arc, 2 or more reversals, 3 or more payoffs with planned beats",
              all(meta.get(k) for k in ("genre", "drive", "structure", "arc")) and len(re.findall(r"B\d+", meta.get("reversals", ""))) >= 2 and len([x for x in re.split(r"\s*\|\|\s*", meta.get("payoffs", "")) if "=" in x and re.search(r"\(B\d+\)", x)]) >= 3,
              f"genre={meta.get('genre')} drive={meta.get('drive')} reversals={meta.get('reversals')} payoffs={len(re.split(r'\|\|', meta.get('payoffs', '')))}")
        vals = [L.declared_valence(b) for b in beats]
        flips = [beats[i]["id"] for i in range(1, len(vals)) if vals[i] is not None and vals[i - 1] is not None and (vals[i] * vals[i - 1] < 0 or abs(vals[i] - vals[i - 1]) >= 2)]
        check("reversals", "Declared valence shows at least 2 reversals", len(flips) >= 2, f"reversals at {', '.join(flips) or 'none'}")
        for act in (1, 2, 3):
            ok = any(b["meta"].get("act", "").strip() == str(act) and b["meta"].get("interiority", "").lower().startswith("y") for b in beats)
            check(f"interiority_act{act}", f"Act {act} has an interiority beat", ok, f"act {act} interiority beats: {sum(1 for b in beats if b['meta'].get('act','').strip()==str(act) and b['meta'].get('interiority','').lower().startswith('y'))}")
        check("care", "Act 1 has a care beat", any(b["meta"].get("act", "").strip() == "1" and b["meta"].get("affection", "").lower().startswith("y") for b in beats), "affection: yes in act 1")
        nums = {b["id"]: len(re.findall(r"\$?\d[\d,\.]*", re.sub(r"\[[^\]]*\]", "", " ".join(b["vo_lines"])))) for b in beats}
        over = [k for k, v in nums.items() if v > 6]
        check("numbers", "No beat carries more than 6 numbers", not over, f"beats over 6: {', '.join(f'{k} ({v})' for k, v in nums.items() if v > 6) or 'none'}")
        quotes_ok, bad_q = True, []
        hay = norm(notes + " " + (P / "research" / "facts.md").read_text(encoding="utf-8") if (P / "research" / "facts.md").exists() else notes)
        for b in beats:
            for ln in b["vo_lines"]:
                for pair in re.findall(r"“([^”]{12,})”|\"([^\"]{12,})\"", L.bare(ln)):
                    q = pair[0] or pair[1]
                    for part in re.split(r"\.\.\.|…", q):
                        part = part.strip(" .,;:!?")
                        if len(part.split()) >= 4 and norm(part) not in hay:
                            quotes_ok = False; bad_q.append(part[:60])
        check("quotes", "Every quoted span in the VO appears verbatim in notes.md or facts.md", quotes_ok, "all verbatim" if quotes_ok else f"not found: {'; '.join(bad_q[:3])}")
        title = meta.get("title", "")
        names_l = [n.strip().lower() for n in meta.get("names", "").split(",") if n.strip()]
        check("title", "The title names a subject, is 70 characters or fewer and carries at most 2 numbers",
              bool(title) and (not names_l or any(n in title.lower() for n in names_l)) and len(title) <= 70 and len(re.findall(r"\d[\d,\.]*", title)) <= 2,
              f"{title[:60]!r} ({len(title)} chars)")
        pk = (P / "packaging.md").read_text(encoding="utf-8") if (P / "packaging.md").exists() else ""
        n_titles = len(re.findall(r"^\s*\d+\.\s+\S", pk.split("## Thumbnails")[0], re.M)) if "## Thumbnails" in pk else 0
        n_thumbs = len(re.findall(r"^\s*\d+\.\s+\S", pk.split("## Thumbnails")[1].split("## Promise")[0]), re.M) if "## Thumbnails" in pk and "## Promise" in pk else 0
        check("packaging", "packaging.md exists with at least 5 scored titles, 3 thumbnail concepts and a promise", n_titles >= 5 and n_thumbs >= 3 and len(re.search(r"## Promise\s*(.*)", pk, re.S).group(1).strip()) > 20 if "## Promise" in pk else False, f"{n_titles} titles, {n_thumbs} thumbnails, {'a' if '## Promise' in pk else 'no'} promise")
        promise = meta.get("promise", "")
        hit = L.content_words(" ".join(beats[0]["vo_lines"]), meta.get("language", "en").lower()) & L.content_words(promise, meta.get("language", "en").lower()) if promise else set()
        check("hook", "Beat 1 shares at least 2 content words with the promise", len(hit) >= 2, f"shared: {', '.join(sorted(hit)[:5]) or 'none'}")
        plan_issues = run_lint(script, P / "research" / "facts.md", plan=True).get("issues", [])
        check("lint_plan", "lint --plan reports no WARN or FAIL", not plan_issues, "; ".join(i["message"][:80] for i in plan_issues[:3]) or "clean")
        full = run_lint(script, P / "research" / "facts.md").get("issues", [])
        log = (P / "revision-log.md").read_text(encoding="utf-8") if (P / "revision-log.md").exists() else ""
        unaccepted = [i for i in full if not re.search(re.escape(i["message"][:25]), log)]
        check("lint_full", "Full lint reports no WARN, or each WARN is explained in revision-log.md", not unaccepted, "; ".join(i["message"][:80] for i in unaccepted[:3]) or "clean")
        check("vo", "Every beat has VO and a VISUAL cue", all(b["vo_lines"] and any(k in b["cues"] for k in ("VISUAL", "GRAPHIC", "ARCHIVE")) for b in beats), f"{sum(1 for b in beats if b['vo_lines'])}/{len(beats)} beats with VO")

    # --- handoff
    ho = (P / "handoff.md").read_text(encoding="utf-8") if (P / "handoff.md").exists() else ""
    qs = len(re.findall(r"\?\s*$", ho, re.M)) + len(re.findall(r"^\s*(?:[-*]|\d+\.)\s+.*(?:expert|reviewer|check)", ho, re.M | re.I))
    check("handoff", "handoff.md exists with at least 3 questions for the reviewer", len(ho) > 0 and qs >= 3, f"{qs} question lines")

    # --- budget
    if a.session:
        turns = 0
        for f in a.session:
            for line in Path(f).read_text(encoding="utf-8").splitlines():
                try:
                    d = json.loads(line)
                except Exception:
                    continue
                if isinstance(d.get("message"), dict) and d["message"].get("role") == "assistant":
                    turns += 1
        check("turns", f"The session(s) used about {a.max_turns} model turns or fewer", turns <= a.max_turns, f"{turns} assistant turns")
    else:
        res.append(dict(key="turns", text="The session used about 18 model turns or fewer", passed=None, evidence="no session log given; pass --session"))

    done = [r for r in res if r["passed"] is not None]
    summary = dict(passed=sum(1 for r in done if r["passed"]), failed=sum(1 for r in done if not r["passed"]), total=len(done), pass_rate=round(sum(1 for r in done if r["passed"]) / len(done), 2) if done else None)
    out = dict(expectations=res, summary=summary, eval_feedback=dict(overall="Assertions check structure, sourcing and the ear. Whether the film moves anyone is for the human reader; read the VO aloud."))
    for r in res:
        print(("PASS " if r["passed"] else "SKIP " if r["passed"] is None else "FAIL ") + f"{r['key']:16} {r['text'][:70]}  | {r['evidence'][:90]}")
    print(f"\npass rate {summary['pass_rate']} ({summary['passed']}/{summary['total']})")
    target = Path(a.json) if a.json else P / "audit" / "grading.json"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
