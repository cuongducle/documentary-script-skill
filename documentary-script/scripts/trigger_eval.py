#!/usr/bin/env python3
"""Trigger evaluation and description optimization for this skill, with pi in place of `claude -p`.

A stub skill whose SKILL.md carries only the candidate description is placed in a throwaway pi agent directory's
skills/ folder (so it competes with the user's global skills exactly as in real use), pi runs each raw query with
the `read` tool only, and the skill counts as triggered when the model's first action is a read of that stub. The loop mirrors Anthropic's skill-creator: split the query set 60/40 into
train and test, measure the current description, ask the model for an improved description from the failures,
re-measure, and keep the best by test score. Nothing is written to the installed skill unless --apply is given.

usage: trigger_eval.py --eval-set evals/trigger_queries.json [--iterations 3] [--samples 2] [--concurrency 3]
                       [--thinking low] [--apply] [--out evals/trigger_results.json]

Why these defaults: thinking `low` is the conservative test (a description that triggers under little deliberation
triggers under more); 2 samples on train because the full set is re-run every iteration; 3 iterations because
description edits usually converge by then.
"""
import argparse
import concurrent.futures as cf
import json
import os
import re
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from tension_curve import resolve_provider, chat  # noqa: E402

SKILL = "documentary-script"


def current_description():
    s = (HERE.parent / "SKILL.md").read_text(encoding="utf-8")
    m = re.search(r'^description:\s*"?(.*?)"?\s*$', s, re.M)
    return m.group(1).replace('""', '"') if m else ""


def write_stub(agent_dir, description):
    """Advertise the candidate description as a skill in pi's agent-level skills directory. Project-level
    .agents/skills in a scratch directory is NOT discovered by pi (verified), so the stub goes to <agent-dir>/skills."""
    stub = Path(agent_dir) / "skills" / SKILL
    stub.mkdir(parents=True, exist_ok=True)
    indented = "\n  ".join(description.split("\n"))
    (stub / "SKILL.md").write_text(f"---\nname: {SKILL}\ndescription: |\n  {indented}\n---\n\n# {SKILL}\n\nThis skill handles: {description}\n", encoding="utf-8")
    return stub


def zai_key():
    if os.environ.get("ZAI_API_KEY"):
        return os.environ["ZAI_API_KEY"]
    try:
        return subprocess.run(["pi", "auth", "print-api-key", "--provider", "zai"], capture_output=True, text=True, timeout=30).stdout.strip()
    except Exception:
        return ""


def run_query(query, thinking, timeout, agent_dir, workroot, attempts=3):
    """Return (triggered, seconds, listed). Triggered when the model's first action reads the stub's SKILL.md.
    A run that ends before any assistant message (pi exiting on a rate limit, stderr kept) is retried, never
    counted as a decision."""
    env = dict(os.environ)
    env["ZAI_API_KEY"] = zai_key()
    for k in ("PI_SESSION_FILE", "PI_SESSION_ID", "PI_REASONING_LEVEL"):
        env.pop(k, None)
    listed = None
    for attempt in range(attempts):
        proj = Path(tempfile.mkdtemp(prefix="trig_", dir=workroot))
        cmd = ["pi", "--agent-dir", str(agent_dir), "--print", "--no-session", "--no-mcp", "--no-extensions", "--no-prompt-templates", "--no-themes",
               "--tools", "read", "--mode", "json", "--model", os.environ.get("PI_MODEL", "glm-5.4"), "--thinking", thinking, query]
        t0 = time.time()
        try:
            p = subprocess.Popen(cmd, cwd=str(proj), env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, bufsize=1)
        except Exception:
            return None, 0.0, False
        triggered = None
        try:
            for line in p.stdout:
                if time.time() - t0 > timeout:
                    break
                try:
                    d = json.loads(line)
                except Exception:
                    continue
                t, m = d.get("type"), d.get("message") or {}
                if t in ("message_start", "message_end") and m.get("role") == "system" and listed is None:
                    listed = f"<name>{SKILL}</name>" in (m.get("sections") or {}).get("skills", "")
                if t == "tool_execution_start" and f"/{SKILL}/SKILL.md" in json.dumps(d.get("args")):
                    triggered = True
                    break
                if t == "message_end" and m.get("role") == "assistant":
                    kinds = [c.get("type") for c in (m.get("content") or []) if isinstance(c, dict)]
                    if m.get("stopReason") == "error" or not any(k in ("text", "thinking") for k in kinds):
                        break  # pi reports an API error as an assistant message without text; retry
                    if "toolCall" not in kinds:
                        triggered = False
                        break
        finally:
            try:
                p.kill()
            except Exception:
                pass
            err = ""
            try:
                err = p.stderr.read() if p.stderr else ""
            except Exception:
                pass
        if triggered is not None:
            return triggered, round(time.time() - t0, 1), bool(listed)
        if attempt < attempts - 1:
            time.sleep(8 * (attempt + 1))
    return None, 0.0, bool(listed)


def evaluate(queries, description, samples, thinking, timeout, concurrency, workroot, agent_dir):
    write_stub(agent_dir, description)
    jobs = [(q, i) for q in queries for i in range(samples)]
    out = []
    with cf.ThreadPoolExecutor(max_workers=concurrency) as ex:
        futs = {ex.submit(run_query, q["query"], thinking, timeout, agent_dir, workroot): (q, i) for q, i in jobs}
        for f in cf.as_completed(futs):
            q, i = futs[f]
            trig, secs, listed = f.result()
            out.append(dict(query=q["query"][:90], should=q["should_trigger"], got=trig, seconds=secs, listed=listed))
    if out and not any(r["listed"] for r in out if r["listed"] is not None):
        raise SystemExit("the stub skill was not advertised to pi; check that <agent-dir>/skills/<name>/SKILL.md exists")
    per = {}
    for r in out:
        per.setdefault(r["query"], []).append(r)
    tp = fp = tn = fn = err = 0
    for q, rs in per.items():
        should = rs[0]["should"]
        votes = [r["got"] for r in rs if r["got"] is not None]
        got = (sum(votes) >= len(votes) / 2 + 0.5) if votes else None
        if got is None:
            err += 1
        elif should and got:
            tp += 1
        elif should and not got:
            fn += 1
        elif not should and got:
            fp += 1
        else:
            tn += 1
    n = len(per) - err
    return dict(accuracy=round((tp + tn) / n, 2) if n else None, missed_should=fn, false_triggers=fp, errors=err, n=n, triggered=sum(1 for q, rs in per.items() if any(r["got"] for r in rs)), detail=out)


IMPROVE_SYSTEM = ("You write skill descriptions for an agent that chooses among many skills by their name and description. "
                  "The agent under-triggers: it often answers directly instead of loading a skill it should load. Write a description "
                  "that makes it load this skill whenever the task fits, and not otherwise. Rules: say what the skill does and exactly when "
                  "to use it, list concrete trigger phrases a user would type, state what it is not for, be a little pushy, under 1000 characters, "
                  "plain text without XML tags. Reply with the description only.")


def provider():
    import types
    return resolve_provider(types.SimpleNamespace(provider="zai", base_url=None, api_key_env=None, model=os.environ.get("PI_MODEL", "glm-5.4")))


def improve(description, failures):
    lines = "\n".join(f"- {'MISSED' if r['should'] else 'FALSE TRIGGER'}: {r['query']}" for r in failures) or "- no failures on the train set; sharpen the near-miss exclusions anyway"
    user = f"Current description:\n{description}\n\nTrain set results:\n{lines}\n\nWrite the improved description."
    return chat(provider(), [dict(role="system", content=IMPROVE_SYSTEM), dict(role="user", content=user)], 0.7, 1500, think=True).strip().strip('"')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--eval-set", required=True)
    ap.add_argument("--iterations", type=int, default=3)
    ap.add_argument("--samples", type=int, default=2)
    ap.add_argument("--concurrency", type=int, default=3)
    ap.add_argument("--thinking", default="low")
    ap.add_argument("--timeout", type=int, default=120)
    ap.add_argument("--apply", action="store_true", help="write the best description into SKILL.md")
    ap.add_argument("--out", default=str(HERE.parent / "evals" / "trigger_results.json"))
    ap.add_argument("--limit", type=int, default=0, help="use only the first N queries (smoke test)")
    a = ap.parse_args()

    qs = json.loads(Path(a.eval_set).read_text(encoding="utf-8"))
    if a.limit:
        qs = qs[:a.limit]
    pos = [q for q in qs if q["should_trigger"]]
    neg = [q for q in qs if not q["should_trigger"]]
    cut_p, cut_n = max(1, int(len(pos) * 0.6)), max(1, int(len(neg) * 0.6))
    train, test = pos[:cut_p] + neg[:cut_n], pos[cut_p:] + neg[cut_n:]
    workroot = tempfile.mkdtemp(prefix="trigger_eval_")
    agent_dir = Path(workroot) / "agentdir"
    agent_dir.mkdir()

    desc = current_description()
    history = []
    print(f"train {len(train)} queries, test {len(test)}, thinking {a.thinking}, model {os.environ.get('PI_MODEL', 'glm-5.4')}", flush=True)
    base_train = evaluate(train, desc, a.samples, a.thinking, a.timeout, a.concurrency, workroot, agent_dir)
    base_test = evaluate(test, desc, a.samples, a.thinking, a.timeout, a.concurrency, workroot, agent_dir)
    history.append(dict(iteration=0, description=desc, train=base_train, test=base_test))
    print(f"iter 0 baseline: train acc {base_train['accuracy']} (missed {base_train['missed_should']}, false {base_train['false_triggers']}, errors {base_train['errors']}), test acc {base_test['accuracy']} (missed {base_test['missed_should']}, false {base_test['false_triggers']}, errors {base_test['errors']})", flush=True)
    best = dict(iteration=0, description=desc, test_accuracy=base_test["accuracy"] or 0)
    for it in range(1, a.iterations + 1):
        fails = [r for r in base_train["detail"] if r["got"] is not None and r["got"] != r["should"]]
        seen = set()
        uniq = []
        for r in fails:
            if r["query"] not in seen:
                seen.add(r["query"]); uniq.append(r)
        new = improve(desc, uniq)
        if len(new) > 1024:
            new = new[:1000].rsplit(".", 1)[0] + "."
        tr = evaluate(train, new, a.samples, a.thinking, a.timeout, a.concurrency, workroot, agent_dir)
        te = evaluate(test, new, a.samples, a.thinking, a.timeout, a.concurrency, workroot, agent_dir)
        history.append(dict(iteration=it, description=new, train=tr, test=te))
        print(f"iter {it}: train acc {tr['accuracy']} (missed {tr['missed_should']}, false {tr['false_triggers']}, errors {tr['errors']}), test acc {te['accuracy']} (missed {te['missed_should']}, false {te['false_triggers']}, errors {te['errors']})", flush=True)
        if (te["accuracy"] or 0) > best["test_accuracy"]:
            best = dict(iteration=it, description=new, test_accuracy=te["accuracy"])
        desc, base_train = new, tr
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_text(json.dumps(dict(model=os.environ.get("PI_MODEL", "glm-5.4"), thinking=a.thinking, history=history, best=best), ensure_ascii=False, indent=1), encoding="utf-8")
    print("\nBEST (iteration %d, test accuracy %s):\n%s" % (best["iteration"], best["test_accuracy"], best["description"]))
    if a.apply:
        p = HERE.parent / "SKILL.md"
        s = p.read_text(encoding="utf-8")
        s = re.sub(r'^description:.*$', 'description: "' + best["description"].replace('"', "'") + '"', s, count=1, flags=re.M)
        p.write_text(s, encoding="utf-8")
        print("applied to SKILL.md")
    else:
        print("not applied; rerun with --apply to write it into SKILL.md")


if __name__ == "__main__":
    main()
