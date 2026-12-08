#!/usr/bin/env python3
"""Lint a documentary script (format: references/format.md). Local, deterministic, free.

usage: lint_script.py SCRIPT.md [--plan] [--facts research/facts.md] [--json OUT] [--wpm N]
                                [--max-sentence N] [--question-gap SECONDS] [--print-vo N] [--strict]

--plan     check only the plan (frontmatter, beat metadata, declared reversals, payoffs) before any VO exists
--facts    check that every [Fxxx] cited in the script exists in the ledger
--print-vo print VO only for the first N beats (for TTS timing)

Rules the parser applies: a tag anywhere on a VO line covers every sentence on that line; sentences are not
split inside quotations. Emotional reversals are judged from the valence the writer declares per beat
(`emotion: ... (valence +1)`), never from a word lexicon, so nobody edits words to please a lexicon.
"""
import argparse
import json
import re
import statistics
import sys
from pathlib import Path

ABBREV = {"mr", "mrs", "ms", "dr", "prof", "st", "vs", "no", "fig", "approx", "jr", "sr", "u.s", "u.k", "i.e", "e.g", "a.m", "p.m"}
LANG = {
    "en": dict(wpm=150, max_words=25, grade=True, connectors=["and then", "then,", "after that", "meanwhile", "also,", "in addition", "moreover", "furthermore"],
               honesty=["we don't know", "no one knows", "nobody knows", "not known", "unknown", "disputed", "disagree", "still argue", "probably", "likely", "may have", "might have", "by his own account", "by her own account", "the story goes", "legend", "cannot confirm", "unclear"],
               attribution=["according to", "wrote", "reported", "records show", "records,", "testified", "told the", "witnesses", "writes"]),
    "de": dict(wpm=130, max_words=22, grade=False, connectors=["und dann", "danach", "außerdem", "weiterhin", "zudem", "später"],
               honesty=["man weiß nicht", "niemand weiß", "unbekannt", "umstritten", "wahrscheinlich", "vermutlich", "der sage nach", "angeblich", "nicht belegt"],
               attribution=["laut", "berichtet", "schrieb", "akten", "bezeugt", "zeitungen"]),
    "vi": dict(wpm=220, max_words=30, grade=False, connectors=["và rồi", "rồi", "sau đó", "ngoài ra", "hơn nữa", "đồng thời"],
               honesty=["không ai biết", "chưa rõ", "không rõ", "còn tranh cãi", "theo truyền thuyết", "tương truyền", "có lẽ", "có thể", "theo lời", "chưa xác định"],
               attribution=["theo lời", "ghi chép", "theo sử sách", "báo chí", "tố cáo", "khai tử", "nhật ký", "thư của"]),
    "ja": dict(wpm=330, max_words=45, grade=False, connectors=["そして", "その後", "また", "さらに"], honesty=["わかっていない", "不明", "諸説", "といわれる", "とされる", "伝わる"], attribution=["によると", "記録", "報告"]),
    "zh": dict(wpm=260, max_words=40, grade=False, connectors=["然后", "接着", "随后", "此外", "而且"], honesty=["不得而知", "未知", "有争议", "据说", "相传", "可能"], attribution=["据", "记载", "报道"]),
}
STRUCTURES = ("curiosity", "suspense", "surprise")
STOP_EN = set("a an the and or but if of to in on at for with from by as is are was were be been it its this that these those he she they his her their there here what which who when where why how not no yes you we i our your my me him them us so then than because while into over after before about up out one two also just even only more most some any all".split())


def is_cjk(lang):
    return lang in ("ja", "zh")


def bare(s):
    return re.sub(r"\[[^\]]*\]", "", s).strip()


def count_tokens(text, lang):
    text = re.sub(r"\[[^\]]*\]", "", text)
    if is_cjk(lang):
        return len(re.findall(r"[\u3040-\u30ff\u3400-\u9fff]", text))
    return len([t for t in re.split(r"\s+", text) if t])


def split_sentences(text, lang):
    marks = LANG.get(lang, {}).get("sentence_marks", ".!?")
    if is_cjk(lang):
        parts = re.split(r"(?<=[。！？])", text)
        return [re.sub(r"\s+", " ", p).strip() for p in parts if p.strip()]
    out, buf, quote = [], [], None
    i, n = 0, len(text)
    while i < n:
        ch = text[i]
        if quote:
            if ch == quote:
                quote = None
            buf.append(ch); i += 1; continue
        if ch in "“\"‘'«":
            quote = {"“": "”", "\"": "\"", "‘": "’", "'": "'", "«": "»"}[ch]
            buf.append(ch); i += 1; continue
        if ch in marks:
            j = i + 1
            while j < n and text[j] in marks:
                j += 1
            word = re.search(r"([A-Za-z]*)$", "".join(buf))
            w = (word.group(1) if word else "").lower()
            prev_digit = i > 0 and text[i - 1].isdigit()
            next_digit = j < n and text[j].isdigit()
            if w in ABBREV or (len(w) == 1 and w.isalpha()) or (prev_digit and next_digit):
                buf.append(text[i:j]); i = j; continue
            k = j
            mt = re.match(r"\s*(?:\[[^\]]*\]\s*)*", text[j:])
            if mt:
                k = j + mt.end()
            out.append(re.sub(r"\s+", " ", "".join(buf) + text[i:k]).strip())
            buf = []
            i = k
            continue
        buf.append(ch); i += 1
    tail = re.sub(r"\s+", " ", "".join(buf)).strip()
    if tail:
        out.append(tail)
    return [s for s in out if s and re.search(r"\w", s)]


def syllables(word):
    w = re.sub(r"[^a-z]", "", word.lower())
    if not w:
        return 0
    n = len(re.findall(r"[aeiouy]+", w))
    if w.endswith("e") and not w.endswith(("le", "ee")) and n > 1:
        n -= 1
    return max(1, n)


def flesch_kincaid(sentences):
    words = [w for s in sentences for w in re.findall(r"[A-Za-z']+", s)]
    if not words or not sentences:
        return None
    syl = sum(syllables(w) for w in words)
    return round(0.39 * (len(words) / len(sentences)) + 11.8 * (syl / len(words)) - 15.59, 1)


def content_words(text, lang):
    if is_cjk(lang):
        return set(re.findall(r"[\u3040-\u30ff\u3400-\u9fff]{2,}", text))
    return {w[:5] for w in re.findall(r"[a-zà-ỹäöüß]{4,}", text.lower()) if w not in STOP_EN}


def looks_factual(bs, lang, names=()):
    body_txt = bs[1:] if bs else bs
    proper = [w for w in re.findall(r"\b[A-ZÜÖÄ][a-züöäß]+", body_txt) if w.lower() not in names]
    return bool(re.search(r"\d|[$€£¥]|\b(1[5-9]|20)\d\d\b", bs)) or (not is_cjk(lang) and len(set(proper)) >= 2)


# ---------- numbers against the ledger (deterministic, FActScore-style: every figure a line states must be in the rows it cites) ----------

SCALE = {"thousand": 1e3, "million": 1e6, "billion": 1e9, "percent": 1.0, "%": 1.0, "per cent": 1.0}
NUM_RE = re.compile(r"(\$|€|£)?\s?(\d[\d,]*(?:\.\d+)?)\s?(thousand|million|billion|percent|%|per cent)?", re.I)


def parse_ledger(path):
    """facts.md -> dict id -> row, mapped by the table header so column order or a missing `who` column still parses."""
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
        if re.fullmatch(r"F\d+", r.get("id", "")):
            rows[r["id"]] = r
    return rows


def numbers_in(text, with_dates=False):
    """Numeric values in a text, scaled by trailing words: returns list of (raw, value). A ledger date like 1920-07-26
    also yields its year, month and day so that a line may say 'July 26' or '1920'."""
    out = []
    for m in NUM_RE.finditer(text):
        raw = m.group(2)
        try:
            v = float(raw.replace(",", ""))
        except ValueError:
            continue
        scale = SCALE.get((m.group(3) or "").lower(), 1.0)
        out.append((m.group(0).strip().strip(","), v * scale))
    if with_dates:
        for d in re.finditer(r"\b(1[5-9]\d\d|20\d\d)(?:-(\d{2}))?(?:-(\d{2}))?", text):
            out.append((d.group(0), float(d.group(1))))
            if d.group(2):
                out.append((d.group(0), float(d.group(2))))
            if d.group(3):
                out.append((d.group(0), float(d.group(3))))
    return out


def covered(v, pool):
    """A figure counts as covered when a ledger figure equals it, or lies within rounding distance (5 percent, 10 percent
    when the line says 'about'), because scripts round ('about $1.7 million' for 1,765,000) and ledgers do not."""
    return any(abs(v - p) <= (0.10 if v and abs(v - p) <= 0.10 * p else 0.05) * max(abs(p), 1.0) for p in pool)


def parse(path):
    text = Path(path).read_text(encoding="utf-8")
    meta, body = {}, text
    m = re.match(r"^---\n(.*?)\n---\n(.*)$", text, re.S)
    if m:
        for line in m.group(1).splitlines():
            if ":" in line:
                k, v = line.split(":", 1)
                meta[k.strip()] = v.strip()
        body = m.group(2)
    beats, cur, in_vo = [], None, False
    for raw in body.splitlines():
        line = raw.rstrip()
        h = re.match(r"^## (B\d+)\s*\|\s*([^|]*?)(?:\|\s*([\d:]+)\s*-\s*([\d:]+))?\s*$", line)
        if h:
            cur = dict(id=h.group(1), title=h.group(2).strip(), start=h.group(3), end=h.group(4), meta={}, vo_lines=[], cues={})
            beats.append(cur); in_vo = False; continue
        if cur is None:
            continue
        if re.match(r"^[A-Z][A-Z_ ]{1,10}:\s*", line) and not line.startswith("VO:"):
            in_vo = False
            k, v = line.split(":", 1)
            cur["cues"][k.strip()] = v.strip()
            continue
        if line.startswith("VO:"):
            in_vo = True
            if line[3:].strip():
                cur["vo_lines"].append(line[3:].strip())
            continue
        mk = re.match(r"^([a-z_]{3,24}):\s*(.*)$", line)
        if mk and not in_vo:
            cur["meta"][mk.group(1)] = mk.group(2).strip(); continue
        if in_vo and line.strip():
            cur["vo_lines"].append(line.strip())
    return meta, beats


def secs_of(x):
    p = [int(v) for v in x.split(":")]
    return p[0] * 60 + p[1] if len(p) == 2 else p[0] * 3600 + p[1] * 60 + p[2]


def fmt(s):
    s = int(round(s)); return f"{s // 60}:{s % 60:02d}"


def declared_valence(b):
    m = re.search(r"\(valence\s*([+-]?\d)\)", b["meta"].get("emotion", ""))
    return int(m.group(1)) if m else None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("script")
    ap.add_argument("--plan", action="store_true", help="check only the plan (no VO yet)")
    ap.add_argument("--facts")
    ap.add_argument("--json")
    ap.add_argument("--wpm", type=float)
    ap.add_argument("--max-sentence", type=int)
    ap.add_argument("--question-gap", type=float, default=90.0)
    ap.add_argument("--print-vo", type=int, default=0, metavar="N")
    ap.add_argument("--strict", action="store_true", help="exit code 3 on any WARN")
    a = ap.parse_args()

    meta, beats = parse(a.script)
    if a.print_vo:
        for b in beats[:a.print_vo]:
            print(f"[{b['id']}] " + " ".join(bare(l) for l in b["vo_lines"]))
        return

    lang = meta.get("language", "en").lower()
    prof = dict(LANG.get(lang, LANG["en"]))
    wpm = a.wpm or float(meta.get("wpm") or prof["wpm"])
    max_words = a.max_sentence or prof["max_words"]
    target_min = float(meta.get("target_minutes") or 0)
    names = {n.strip().lower() for n in meta.get("names", "").split(",") if n.strip()}
    ledger = parse_ledger(a.facts) if (a.facts and Path(a.facts).exists()) else {}
    fact_ids = set(ledger) if ledger else None

    lines, issues = [], []
    def say(level, msg):
        lines.append(f"{level:4} {msg}")
        if level in ("WARN", "FAIL"):
            issues.append(dict(level=level, message=msg))

    if not beats:
        say("FAIL", "no beats found; expected '## B01 | title | 0:00-0:50' headers")
        print("\n".join(lines)); sys.exit(1)
    metrics = dict(script=a.script, language=lang, wpm=wpm, beats=[], totals={}, plan={})
    say("INFO", f"{len(beats)} beats | language {lang} | {wpm:.0f} tokens/min | target {target_min or 'n/a'} min")

    # ---------- plan checks (always) ----------
    plan = metrics["plan"]
    for k in ("genre", "drive", "names", "question", "payoffs", "structure", "arc", "reversals", "protagonist", "want", "obstacle", "stakes", "competing_answers"):
        if not meta.get(k):
            say("WARN", f"frontmatter misses `{k}`" + (" (needed before drafting)" if a.plan else ""))
    ids = [b["id"] for b in beats]
    if ids != [f"B{i + 1:02d}" for i in range(len(beats))]:
        say("WARN", f"beat ids should run B01.. in order, got {ids}")
    payoffs = [x for x in re.split(r"\s*\|\|\s*", meta.get("payoffs", "")) if "=" in x]
    plan["payoffs"] = len(payoffs)
    if meta.get("payoffs") and len(payoffs) < 3:
        say("WARN", f"only {len(payoffs)} payoffs; aim for mechanism, scale, cost, final twist, fate")
    for item in payoffs:
        q, gold = item.split("=", 1)
        if ";" in gold:
            say("WARN", f"compound payoff '{q.strip()[:50]}': one fact per payoff, split it")
        m = re.search(r"\((B\d+)\)\s*$", gold)
        if not m:
            say("WARN", f"payoff '{q.strip()[:40]}' has no planned beat (Bnn)")
        elif m.group(1) not in ids:
            say("WARN", f"payoff '{q.strip()[:40]}' planned at unknown beat {m.group(1)}")
    # packaging: the title names the subject and a turn; thumbnail and promise exist before drafting
    title = meta.get("title", "")
    if title:
        names_l = [n.strip().lower() for n in meta.get("names", "").split(",") if n.strip()]
        if names_l and not any(n in title.lower() for n in names_l):
            say("WARN", "title names no subject from `names:`; name the brand, person, place or thing people recognize")
        if len(title) > 70:
            say("WARN", f"title is {len(title)} characters; keep 30 to 60 so the key words are not cut")
        n_title = len(re.findall(r"\d[\d,\.]*", title))
        if n_title > 2:
            say("WARN", f"title carries {n_title} numbers; at most 2, the title says what and withholds how")
        if not re.search(r"secret|untold|truth|dark|disturbing|insane|crazy|illegal|collaps|robbed|scammed|fraud|betray|first |most |ever|world|how |why |what ", title, re.I):
            say("INFO", "title has no curiosity, contrast or question word; a plain label gets fewer clicks")
    for k in ("thumbnail", "promise"):
        if not meta.get(k):
            say("WARN", f"frontmatter misses `{k}` (chosen in packaging.md)")
    st = meta.get("structure", "")
    if st:
        for act in ("cold_open", "act1", "act2", "act3"):
            m = re.search(act + r"\s*[=:]\s*(\w+)", st)
            if not m or m.group(1) not in STRUCTURES:
                say("WARN", f"structure needs `{act}=curiosity|suspense|surprise`")
        if "inverted" in st:
            say("WARN", "inverted pyramid is not allowed")
    revs_declared = re.findall(r"B\d+", meta.get("reversals", ""))
    vals = [declared_valence(b) for b in beats]
    plan["valence"] = vals
    if any(v is None for v in vals):
        if not a.plan:
            say("WARN", "every beat declares its valence in the emotion line, e.g. `emotion: dread (valence -2)`")
    else:
        flips = []
        for i in range(1, len(vals)):
            if vals[i] * vals[i - 1] < 0 or abs(vals[i] - vals[i - 1]) >= 2:
                flips.append(ids[i])
        plan["reversal_beats"] = flips
        if len(beats) >= 8 and len(flips) < 2:
            say("WARN", f"declared valence shows {len(flips)} reversal(s) ({flips}); stories with more and larger turns are rated higher (Knight et al. 2024)")
        elif flips:
            say("PASS", f"declared reversals: {len(flips)} at {', '.join(flips)}" + (f" (frontmatter says {revs_declared})" if revs_declared and revs_declared != flips else ""))
        print("Valence arc (declared): " + " ".join(f"{v:+d}" for v in vals))
    for act in (1, 2, 3):
        if not any(b["meta"].get("act", "").strip() == str(act) for b in beats):
            say("WARN", f"no beat declares `act: {act}`")
    for act in (1, 2, 3):
        if not any(b["meta"].get("act", "").strip() == str(act) and b["meta"].get("interiority", "").lower().startswith("y") for b in beats):
            say("WARN", f"act {act} has no interiority beat (`interiority: yes`, a person the subject touches, from inside, in their own words)")
    if not any(b["meta"].get("act", "").strip() == "1" and b["meta"].get("affection", "").lower().startswith("y") for b in beats):
        say("WARN", "act 1 has no care beat (`affection: yes`, something that makes the viewer care about the subject)")

    per_beat, all_sents = [], []
    global_tokens, q_positions = 0, []
    t_est = 0.0
    for i, b in enumerate(beats):
        sents = []
        for ln in b["vo_lines"]:
            for s in split_sentences(ln, lang):
                sents.append((s, "[" in ln))
        vo = " ".join(b["vo_lines"])
        n_tok = count_tokens(vo, lang)
        secs = n_tok / wpm * 60 if wpm else 0
        lens = [count_tokens(s, lang) for s, _ in sents]
        bm = dict(id=b["id"], title=b["title"], tokens=n_tok, seconds=round(secs), sentences=len(sents),
                  questions=sum(1 for s, _ in sents if bare(s).endswith(("?", "？"))), tags=len(re.findall(r"\[(?:F|S)\d+", vo)), q_at=[])
        missing = [k for k in ("act", "function", "reveal", "withhold", "open_loop", "tension_mechanism", "stakes", "emotion", "visual_anchor") if k not in b["meta"]]
        if missing:
            say("WARN", f"{b['id']} metadata missing: {', '.join(missing)}")
        bad = [x for x in re.findall(r"F\d+", vo + " " + b["meta"].get("facts", "")) if fact_ids is not None and x not in fact_ids]
        if bad:
            say("WARN", f"{b['id']} cites fact ids not in the ledger: {', '.join(sorted(set(bad)))}")
        if a.plan:
            per_beat.append(bm); continue
        if not sents:
            say("WARN", f"{b['id']} has no VO")
        if not any(k in b["cues"] for k in ("VISUAL", "GRAPHIC", "ARCHIVE")):
            say("WARN", f"{b['id']} has no VISUAL cue")
        if not any(t for _, t in sents) and n_tok:
            say("WARN", f"{b['id']} VO has no [Fxxx] tags")
        if ledger and not a.plan:
            pool_all = [v for r in ledger.values() for _, v in numbers_in(r.get("claim", "") + " " + r.get("note", ""), with_dates=True)]
            for ln in b["vo_lines"]:
                ids = re.findall(r"F\d+", ln)
                pool = [v for fid in ids if fid in ledger for _, v in numbers_in(ledger[fid].get("claim", "") + " " + ledger[fid].get("note", "") + " " + ledger[fid].get("date", ""), with_dates=True)] or pool_all
                for raw, v in numbers_in(bare(ln)):
                    if v < 1000 and float(v).is_integer() and 1500 <= v <= 2100:
                        ok = any(abs(v - p) < 0.5 for p in pool)  # a year: exact
                    else:
                        ok = covered(v, pool)
                    if not ok and not covered(v, pool_all):
                        say("WARN", f"{b['id']} figure not in the rows it cites: {raw!r} (tag the row that holds it, or fix the number)")
                    elif not ok:
                        say("INFO", f"{b['id']} figure {raw!r} is in the ledger but not in the rows this line cites; add that row's id to the line")
        untagged = [bare(s) for s, tg in sents if not tg and looks_factual(bare(s), lang, names)]
        if untagged:
            say("WARN", f"{b['id']} {len(untagged)} factual-looking sentence(s) on untagged lines, e.g.: {untagged[0][:80]}")
        for (s, _), l in zip(sents, lens):
            if l > max_words:
                say("WARN", f"{b['id']} long sentence ({l} > {max_words}): {bare(s)[:80]}")
        n_num = len(re.findall(r"\$?\d[\d,\.]*", re.sub(r"\[[^\]]*\]", "", vo)))
        bm["numbers"] = n_num
        if n_num > 8:
            say("WARN", f"{b['id']} carries {n_num} numbers; at most 6 a beat, turn the rest into images or cut them")
        opens = [re.findall(r"^[\wÀ-ỹ]+", bare(s)) for s, _ in sents]
        opens = [o[0].lower() for o in opens if o]
        if opens:
            top = statistics.mode(opens); share = opens.count(top) / len(opens)
            if share > 0.12 and top in ("but", "and", "so", "now", "then", "und", "aber", "và", "rồi", "そして"):
                say("WARN", f"{b['id']} {share:.0%} of sentences start with '{top}'")
        if i == 0 and sents and re.search(r"\b(1[5-9]\d\d|20\d\d)\b", bare(sents[0][0])):
            say("WARN", f"{b['id']} cold open starts with a year; open on a scene instead")
        pos = 0
        for (s, _), l in zip(sents, lens):
            pos += l
            if bare(s).endswith(("?", "？")):
                q_positions.append((global_tokens + pos, b["id"]))
                bm["q_at"].append(fmt(pos / wpm * 60))
        if b["start"] and b["end"]:
            bm["header_seconds"] = secs_of(b["end"]) - secs_of(b["start"])
            if abs(bm["header_seconds"] - secs) > 20:
                say("INFO", f"{b['id']} header says {bm['header_seconds']}s, VO estimates {secs:.0f}s")
        global_tokens += n_tok
        t_est += secs
        all_sents.extend(bare(s) for s, _ in sents)
        bm["avg_tokens"] = round(statistics.mean(lens), 1) if lens else 0
        per_beat.append(bm)

    metrics["beats"] = per_beat
    if a.plan:
        print("\n".join(lines))
        print("\nPlan summary: " + json.dumps(plan))
        if a.json:
            Path(a.json).parent.mkdir(parents=True, exist_ok=True)
            Path(a.json).write_text(json.dumps(dict(metrics=metrics, issues=issues, report=lines), ensure_ascii=False, indent=1))
        sys.exit(1 if any(x["level"] == "FAIL" for x in issues) else (3 if a.strict and issues else 0))

    # ---------- VO checks ----------
    total_tokens = sum(b["tokens"] for b in per_beat)
    est_min = t_est / 60
    pts = [(0, beats[0]["id"])] + q_positions + [(global_tokens, beats[-1]["id"])]
    gaps = []
    for (p0, b0), (p1, b1) in zip(pts, pts[1:]):
        g = (p1 - p0) / wpm * 60 if wpm else 0
        if g > a.question_gap and b1 != beats[-1]["id"]:
            gaps.append((round(g), b0, b1))
    metrics["totals"] = dict(tokens=total_tokens, estimated_minutes=round(est_min, 1), sentences=len(all_sents), question_gaps=gaps)
    for g, b0, b1 in gaps:
        say("WARN", f"about {g}s without a question from {b0} to {b1} (limit {a.question_gap:.0f}s)")
    if not gaps:
        say("PASS", f"no stretch over {a.question_gap:.0f}s without a question (the final stretch is exempt)")
    if target_min:
        drift = (est_min - target_min) / target_min
        (say("WARN", f"length drift: estimated {est_min:.1f} min vs target {target_min:.0f} min ({drift:+.0%})") if abs(drift) > 0.10
         else say("PASS", f"length {est_min:.1f} min vs target {target_min:.0f} min"))
    if prof.get("grade") and all_sents:
        g = flesch_kincaid(all_sents)
        metrics["totals"]["flesch_kincaid_grade"] = g
        (say("PASS", f"reading grade {g}") if g and 4.5 <= g <= 9 else say("WARN", f"reading grade {g} (aim 5 to 8)"))
    if not is_cjk(lang) and len(all_sents) >= 8:
        lens = [count_tokens(s, lang) for s in all_sents]
        sd = statistics.pstdev(lens)
        metrics["totals"]["sentence_length_sd"] = round(sd, 1)
        (say("PASS", f"rhythm: sentence length mean {statistics.mean(lens):.1f}, sd {sd:.1f}") if sd >= 4
         else say("WARN", f"monotonous rhythm: sentence length sd {sd:.1f}; mix short punches with longer builds"))
    low = " ".join(all_sents).lower()
    honesty = [m for m in prof.get("honesty", []) if m in low]
    attrib = [m for m in prof.get("attribution", []) if m in low]
    metrics["totals"]["honesty_markers"] = honesty
    (say("PASS", f"honesty: {len(honesty)} distinct markers ({', '.join(honesty[:4])})") if len(honesty) >= 2 else say("WARN", f"only {len(honesty)} distinct honesty marker(s); add 2 to 3 admitted uncertainties"))
    if not attrib:
        say("WARN", "no attribution phrases ('according to', 'records show'); let sources speak")
    conn = {c: low.count(c) for c in prof.get("connectors", []) if low.count(c)}
    per100 = sum(conn.values()) / max(1, len(all_sents)) * 100
    (say("PASS", f"connective chains {per100:.1f} per 100 sentences") if per100 <= 15 else say("WARN", f"{per100:.1f} chain connectives per 100 sentences ({conn}); replace 'then' with cause"))
    promise = meta.get("promise", "")
    if promise:
        hit = content_words(beats[0]["vo_lines"] and " ".join(beats[0]["vo_lines"]), lang) & content_words(promise, lang)
        (say("PASS", f"beat 1 cashes the promise: shares {len(hit)} content words ({', '.join(sorted(hit)[:4])})") if len(hit) >= 2
         else say("WARN", "beat 1 does not cash the promise: fewer than 2 content words shared with `promise:`; open on the moment the title implies"))
    shared = sorted(content_words(" ".join(beats[0]["vo_lines"]), lang) & content_words(" ".join(beats[-1]["vo_lines"]), lang))
    (say("PASS", f"callback shares {len(shared)} content words with the cold open ({', '.join(shared[:5])})") if shared else say("WARN", "no callback: last beat shares no content word with the cold open"))

    print("\n".join(lines))
    print("\nPer beat (est. seconds, tokens, questions at):")
    for b in per_beat:
        print(f"  {b['id']} {b['seconds']:>4}s {b['tokens']:>4}t q@{','.join(b['q_at']) or '-'} avg={b['avg_tokens']} | {b['title']}")
    if a.json:
        Path(a.json).parent.mkdir(parents=True, exist_ok=True)
        Path(a.json).write_text(json.dumps(dict(metrics=metrics, issues=issues, report=lines), ensure_ascii=False, indent=1))
    if any(x["level"] == "FAIL" for x in issues):
        sys.exit(1)
    if a.strict and issues:
        sys.exit(3)


if __name__ == "__main__":
    main()
