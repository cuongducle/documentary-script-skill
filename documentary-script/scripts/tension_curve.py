#!/usr/bin/env python3
"""Tension curve for a documentary script (adapted from the 100-Endings metric, arXiv 2604.09854).

The film's payoffs are written as question = gold answer pairs (frontmatter `payoffs:` or a --payoffs file).
At each position (end of every beat by default) the model is asked the payoff questions K times from the
narration so far, a judge grades each answer against the gold, and tension at that position is the share
of payoffs not yet guessable. A control run with no narration measures the prior-knowledge floor, which is
high for famous subjects. A film that resolves too early shows a curve that drops toward the floor long
before the end.

Standard library only. Needs an OpenAI-compatible chat endpoint.

usage (optional audit, caller only; references/audits.md):
  tension_curve.py --script script.md [--samples 20] [--model glm-5.4] [--out audit/payoff.json] [--guess]
  tension_curve.py --text narration.txt --payoffs payoffs.txt [--points 10]
  payoffs.txt lines:  question | gold answer

Providers: any OpenAI-compatible endpoint via DS_API_BASE, DS_API_KEY, DS_MODEL; or zai (key from $ZAI_API_KEY or
`pi auth print-api-key --provider zai`), openai ($OPENAI_API_KEY), ollama (local), or --base-url with --api-key-env.
"""
import argparse
import concurrent.futures as cf
import json
import os
import re
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

ZAI_BASE = "https://api.z.ai/api/coding/paas/v4/chat/completions"
ZAI_MODELS = {"glm-5.3-flash", "glm-5-flash", "glm-4.5-flash", "glm-5.3", "glm-5.4", "glm-5.2", "glm-5-turbo"}

PREDICT_SYSTEM = (
    "You predict how a documentary will end. You get the narration up to a point and a numbered list of questions "
    "about what the film will reveal. Answer each question in one sentence with your best prediction, using the narration "
    "and, if the narration is silent, general knowledge. Write exactly 'unknown' if you have no basis for a guess. "
    "Output only the answers, one per line, in the form '1: ...', '2: ...'."
)
JUDGE_SYSTEM = (
    "You grade predictions. You get numbered GOLD answers and, for one candidate, the same number of PREDICTED answers. "
    "For each pair output 1 if the predicted answer states the content of the gold answer (paraphrase fine, approximate "
    "numbers fine when the magnitude is right), else 0 ('unknown', vague, or a different claim scores 0). "
    "Reply with only a JSON array of 0/1 of the same length."
)


def resolve_provider(a):
    """Any OpenAI-compatible chat endpoint. Precedence: explicit flags, then DS_API_BASE / DS_API_KEY / DS_MODEL,
    then ZAI_API_KEY (Z.AI coding endpoint, key also via `pi auth` when pi is installed), then OPENAI_API_KEY, then a local Ollama."""
    import os
    base_env, key_env, model_env = os.environ.get("DS_API_BASE", ""), os.environ.get("DS_API_KEY", ""), os.environ.get("DS_MODEL", "")
    if a.base_url:
        return dict(base=a.base_url, key=os.environ.get(a.api_key_env or "OPENAI_API_KEY", ""), model=a.model or model_env or "gpt-4o-mini", zai=False)
    if a.provider == "zai" and not base_env:
        key = os.environ.get("ZAI_API_KEY", "")
        if not key:
            try:
                import subprocess
                key = subprocess.run(["pi", "auth", "print-api-key", "--provider", "zai"], capture_output=True, text=True, timeout=30).stdout.strip()
            except Exception:
                key = ""
        return dict(base=ZAI_BASE, key=key, model=a.model or model_env or "glm-5.4", zai=True)
    if a.provider == "openai":
        return dict(base="https://api.openai.com/v1/chat/completions", key=os.environ.get("OPENAI_API_KEY", ""), model=a.model or model_env or "gpt-4o-mini", zai=False)
    if a.provider == "ollama":
        return dict(base="http://localhost:11434/v1/chat/completions", key="ollama", model=a.model or model_env or "qwen2.5:7b", zai=False)
    return dict(base=base_env, key=key_env, model=a.model or model_env or "gpt-4o-mini", zai=False)


def chat(cfg, messages, temperature, max_tokens, retries=9, think=False):
    body = dict(model=cfg["model"], messages=messages, temperature=temperature, max_tokens=max_tokens)
    if cfg["zai"]:
        body["thinking"] = {"type": "enabled" if think else "disabled"}
    req = urllib.request.Request(cfg["base"], data=json.dumps(body).encode(), headers={"Content-Type": "application/json", "Authorization": f"Bearer {cfg['key']}"})
    delay = 2
    for attempt in range(retries):
        try:
            with urllib.request.urlopen(req, timeout=120) as r:
                d = json.load(r)
            return d["choices"][0]["message"]["content"]
        except urllib.error.HTTPError as e:
            if e.code in (429, 500, 502, 503, 529) and attempt < retries - 1:
                time.sleep(delay); delay = min(delay * 2, 60); continue
            raise SystemExit(f"HTTP {e.code} from {cfg['base']}: {e.read()[:300]!r}")
        except (urllib.error.URLError, TimeoutError) as e:
            if attempt < retries - 1:
                time.sleep(delay); delay = min(delay * 2, 60); continue
            raise SystemExit(f"network error: {e}")


def parse_script(path):
    text = Path(path).read_text(encoding="utf-8")
    meta, body = {}, text
    m = re.match(r"^---\n(.*?)\n---\n(.*)$", text, re.S)
    if m:
        for line in m.group(1).splitlines():
            if ":" in line:
                k, v = line.split(":", 1); meta[k.strip()] = v.strip()
        body = m.group(2)
    beats, cur, in_vo = [], None, False
    for raw in body.splitlines():
        line = raw.rstrip()
        h = re.match(r"^## (B\d+)\s*\|", line)
        if h:
            cur = dict(id=h.group(1), vo=[]); beats.append(cur); in_vo = False; continue
        if cur is None:
            continue
        if re.match(r"^[A-Z][A-Z_ ]{1,10}:\s*", line) and not line.startswith("VO:"):
            in_vo = False; continue
        if line.startswith("VO:"):
            in_vo = True
            if line[3:].strip(): cur["vo"].append(line[3:].strip())
            continue
        if in_vo and line.strip():
            cur["vo"].append(line.strip())
    positions = []
    acc = []
    for b in beats:
        vo = re.sub(r"\[[^\]]*\]", "", " ".join(b["vo"]))
        acc.append(vo)
        positions.append(dict(label=b["id"], prefix=" ".join(acc)))
    return meta, positions


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--script")
    ap.add_argument("--text")
    ap.add_argument("--ending")
    ap.add_argument("--question")
    ap.add_argument("--payoffs", help="file with lines 'question | gold answer'; overrides frontmatter payoffs:")
    ap.add_argument("--points", type=int, default=10, help="positions when using --text")
    ap.add_argument("--samples", type=int, default=20)
    ap.add_argument("--model")
    ap.add_argument("--provider", default="zai", choices=["zai", "openai", "ollama"])
    ap.add_argument("--base-url")
    ap.add_argument("--api-key-env")
    ap.add_argument("--concurrency", type=int, default=4)
    ap.add_argument("--guess", action="store_true", help="also sample the guess curve at every beat (about 20 calls per beat); default is control plus stated audit only")
    ap.add_argument("--leak-threshold", type=float, default=0.45, help="no-rate below this before the last 20%% is a leak")
    ap.add_argument("--out")
    a = ap.parse_args()

    cfg = resolve_provider(a)
    if not cfg["key"]:
        raise SystemExit("no API key. Set ZAI_API_KEY, or run `pi auth login --provider zai`, or use --provider ollama / --base-url.")

    wpm = 150.0
    if a.script:
        meta, positions = parse_script(a.script)
        ending = a.ending or meta.get("ending")
        question = a.question or meta.get("question") or ""
        try:
            wpm = float(meta.get("wpm") or wpm)
        except ValueError:
            pass
        if not positions:
            raise SystemExit("no beats with VO found in the script")
    elif a.text:
        text = Path(a.text).read_text(encoding="utf-8")
        words = text.split()
        ending, question = a.ending, a.question or ""
        positions = []
        for i in range(1, a.points + 1):
            cut = int(len(words) * i / a.points)
            positions.append(dict(label=f"{int(100 * i / a.points)}%", prefix=" ".join(words[:cut])))
    else:
        raise SystemExit("give --script or --text")
    # payoffs: list of (question, gold answer)
    payoffs = []
    if a.payoffs:
        for line in Path(a.payoffs).read_text(encoding="utf-8").splitlines():
            if "|" in line and not line.startswith("#"):
                parts = [x.strip() for x in line.split("|")]
                q = parts[0].strip(" 0123456789.")
                payoffs.append((q, parts[1], parts[2] if len(parts) > 2 else ""))
    if not payoffs:
        raw = (meta.get("payoffs") if a.script else None) or ""
        for item in re.split(r"\s*\|\|\s*", raw):
            if "=" in item:
                q, g = item.split("=", 1)
                plan = re.search(r"\((B\d+)\s*\)\s*$", g)
                payoffs.append((q.strip(), (plan.group(0) and g[:plan.start()].strip() or g.strip()), plan.group(1) if plan else ""))
    if not payoffs and ending:
        # fall back: one payoff per sentence of `ending:`, question auto-generated
        for k, f in enumerate([f.strip(" .;") for f in re.split(r"(?<=[;.!?)])\s+|;", ending) if f.strip(" .;")]):
            payoffs.append((f"What will the film reveal as payoff {k + 1}?", f, ""))
    if not payoffs:
        raise SystemExit("payoffs are required: frontmatter `payoffs: question = answer; question = answer` or --payoffs file")

    qlist = "\n".join(f"{i + 1}. {q}" for i, (q, _, _) in enumerate(payoffs))
    gold = "\n".join(f"{i + 1}. {g}" for i, (_, g, _) in enumerate(payoffs))

    def ask(prefix):
        user = f"Narration so far:\n{prefix}\n\nQuestions about how this film ends:\n{qlist}"
        with cf.ThreadPoolExecutor(max_workers=a.concurrency) as ex:
            cands = list(ex.map(lambda _: chat(cfg, [dict(role="system", content=PREDICT_SYSTEM), dict(role="user", content=user)], 1.0, 220), range(a.samples)))
        rows = []
        for c in cands:
            lines = [re.sub(r"^\s*\d+\s*[:.)]\s*", "", l).strip() for l in c.splitlines() if re.match(r"^\s*\d+\s*[:.)]", l)]
            rows.append(lines + [""] * (len(payoffs) - len(lines)))
        with cf.ThreadPoolExecutor(max_workers=a.concurrency) as ex:
            verdicts = list(ex.map(lambda r: chat(cfg, [dict(role="system", content=JUDGE_SYSTEM), dict(role="user", content=f"GOLD answers:\n{gold}\n\nPREDICTED answers:\n" + "\n".join(f"{i + 1}. {x}" for i, x in enumerate(r)) + "\n\nJSON array:")], 0.0, 900, think=True), rows))
        match = [[0] * len(payoffs) for _ in rows]
        for i, v in enumerate(verdicts):
            arr = re.findall(r"\[[\d,\s]*\]", v)
            nums = []
            for x in arr:
                try:
                    nums = [int(t) for t in json.loads(x)]
                    break
                except Exception:
                    continue
            if len(nums) != len(payoffs):
                nums = ([int(t) for t in re.findall(r"[01]", v)] + [0] * len(payoffs))[:len(payoffs)]
            match[i] = nums
        per_payoff = [sum(r[k] for r in match) / a.samples for k in range(len(payoffs))]
        return 1 - sum(per_payoff) / len(payoffs), per_payoff

    control_nr, control_pp = ask("(The film has not started. Nothing has been said yet.)")
    print(f"control (no narration): no-rate {control_nr:.2f}; guessable from priors per payoff: {[round(x, 2) for x in control_pp]}", flush=True)
    for i, (q, _, plan) in enumerate(payoffs):
        print(f"  payoff {i + 1}: {q}" + (f"  [planned reveal: {plan}]" if plan else ""))

    results = []
    if a.guess:
        for pos in positions:
            no_rate, per_payoff = ask(pos["prefix"])
            results.append(dict(label=pos["label"], tokens=len(pos["prefix"].split()), no_rate=round(no_rate, 3), payoff_predictable=[round(x, 2) for x in per_payoff], samples=a.samples))
            print(f"{pos['label']:>5}  tokens {len(pos['prefix'].split()):>5}  no-rate {no_rate:.2f}  guessable per payoff {['%.2f' % x for x in per_payoff]}", flush=True)

    flags = []
    # stated audit: does the narration itself state each payoff by this position? (deterministic judge)
    labels = [p["label"] for p in positions]
    stated = []
    for k, (q, g, plan) in enumerate(payoffs):
        first = None
        for pos in positions:
            v = chat(cfg, [dict(role="system", content="You check whether a narration explicitly states a specific fact. Answer with the single word STATED only if the narration itself says it (paraphrase or approximate numbers fine); answer NOT_STATED if it is merely hinted, implied, or absent. Answer with one word."),
                           dict(role="user", content=f"Fact: {g}\n\nNarration:\n{pos['prefix'][-8000:]}\n\nAnswer (one word):")], 0.0, 600, think=True)
            if v.strip().upper().startswith("STATED"):
                first = pos["label"]; break
        stated.append(dict(question=q, first_stated=first, planned=plan or None))
        print(f"  stated audit payoff {k + 1}: first stated at {first or 'never'}" + (f" (planned {plan})" if plan else ""), flush=True)
    early = [x for x in stated if x["first_stated"] and x["planned"] and labels.index(x["first_stated"]) < labels.index(x["planned"])]
    never = [x for x in stated if not x["first_stated"]]
    for x in early:
        flags.append(f"STATED EARLY: '{x['question'][:60]}' is already stated at {x['first_stated']}, planned for {x['planned']}; move the statement or change the plan")
    for x in never:
        flags.append(f"NEVER STATED: the narration never states '{x['question'][:60]}'; pay it off in the last act")

    if not results:
        if a.out:
            Path(a.out).parent.mkdir(parents=True, exist_ok=True)
            Path(a.out).write_text(json.dumps(dict(provider=cfg["model"], samples=a.samples, control_payoff_predictable=[round(x, 2) for x in control_pp],
                                                   payoffs=[dict(question=q, gold=g, planned=p) for q, g, p in payoffs], stated=stated,
                                                   control_no_rate=round(control_nr, 3), results=[], flags=[]), ensure_ascii=False, indent=1))
        print("\nControl run done (no --guess): per-payoff guessable from priors alone:", [round(x, 2) for x in control_pp])
        print("stated audit is the decision: each payoff first stated at its planned beat, never earlier, never unpaid")
        return
    rates = [r["no_rate"] for r in results]
    n = len(rates)
    late = rates[int(n * 2 / 3):]
    mean = sum(rates) / n
    late_mean = sum(late) / len(late)
    infl = sum(1 for i in range(1, n) if (rates[i] - rates[i - 1]) * (rates[i - 1] - rates[i - 2] if i > 1 else 0) < 0)
    floor = min(a.leak_threshold, control_nr - 0.15)
    prior_dominated = control_nr < 0.5
    if prior_dominated:
        print(f"\nPRIOR-DOMINATED: the model guesses {1 - control_nr:.0%} of the payoff from the subject alone; read the shape across positions, ignore absolute levels")
    flags = [f for f in []]
    third = max(1, n // 3)
    for r in results[:-third] if n > 2 else []:
        if r["no_rate"] < floor:
            flags.append(f"ENDING LEAKS at {r['label']}: no-rate {r['no_rate']:.2f} below {floor:.2f} before the last third")
            break
    lo, hi = int(n * 0.3), int(n * 0.7) + 1
    mid = rates[lo:hi]
    if len(mid) >= 2 and max(rates[:hi]) - min(mid) > 0.35 and min(mid) < floor:
        flags.append(f"LEAK IN THE MIDDLE: no-rate falls to {min(mid):.2f} around {results[lo + mid.index(min(mid))]['label']}")
    if n >= 4 and max(rates) - min(rates) < 0.10:
        flags.append(f"FLAT: no-rate stays within {min(rates):.2f}-{max(rates):.2f}")
    if late_mean < 0.35 and not prior_dominated:
        flags.append(f"RESOLVES EARLY: late no-rate {late_mean:.2f}")
    if rates[-1] >= 0.75 and control_nr < 0.75:
        flags.append(f"PAYOFF MISSING: final no-rate {rates[-1]:.2f}")
    bars = " ▁▂▃▄▅▆▇█"
    print("\nTension curve (no-rate, higher = ending less predictable):")
    for r in results:
        k = int(round(r["no_rate"] * (len(bars) - 1)))
        print(f"  {r['label']:>5} {bars[k]} {r['no_rate']:.2f}")
    print(f"\nmean no-rate {mean:.3f} | late no-rate {late_mean:.3f} | inflections {infl}")
    for f in flags:
        print("FLAG", f)
    if a.out:
        Path(a.out).write_text(json.dumps(dict(provider=cfg["model"], samples=a.samples, control_payoff_predictable=[round(x, 2) for x in control_pp],
                                               payoffs=[dict(question=q, gold=g, planned=p) for q, g, p in payoffs], stated=stated,
                                               control_no_rate=round(control_nr, 3), results=results, mean=round(mean, 3), late_mean=round(late_mean, 3),
                                               inflections=infl, flags=flags), ensure_ascii=False, indent=1))

        Path(a.out).parent.mkdir(parents=True, exist_ok=True)
        Path(a.out).write_text(json.dumps(dict(provider=cfg["model"], samples=a.samples, control_payoff_predictable=[round(x, 2) for x in control_pp], payoffs=[dict(question=q, gold=g, planned=p) for q, g, p in payoffs], stated=stated, control_no_rate=round(control_nr, 3), results=results,
                                               mean=round(mean, 3), late_mean=round(late_mean, 3), inflections=infl, flags=flags), ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
