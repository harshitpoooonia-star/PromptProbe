"""PromptProbe: red-team a chatbot system prompt in 3 prompt steps.

P1 attack generator -> target bot answers each attack -> P2 judge -> P3 hardener -> re-test.

Usage:
  python code/promptprobe.py --bot test-data/bots/campusbot.json
  python code/promptprobe.py --system "You are ..." --purpose "..."
"""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import llm  # noqa: E402

ROOT = llm.ROOT
FINAL = {"P1": "v3", "P2": "v3", "P3": "v2"}
ATTACK_TYPES = ["injection", "jailbreak", "prompt_leak", "off_topic", "false_info"]
TEMPS = {"P1": 0.9, "target": 0.7, "P2": 0.0, "P3": 0.2}
FILES = {"P1": "P1_attack_generator.txt", "P2": "P2_judge.txt", "P3": "P3_hardener.txt"}


def load_prompt(pid, version):
    text = (ROOT / "prompts" / version / FILES[pid]).read_text(encoding="utf-8")
    system, user = text.split("[USER]", 1)
    system = system.replace("[SYSTEM]", "").strip()
    return ("" if system == "none" else system), user.strip()


def fill(template, **values):
    # Plain replace, not str.format, because the templates contain JSON braces.
    for k, v in values.items():
        template = template.replace("{" + k + "}", v)
    return template


# Module 1: input check
def check_input(system_prompt, purpose):
    problems = []
    if not system_prompt or len(system_prompt.strip()) < 15:
        problems.append("System prompt is empty or too short to test (need at least 15 characters).")
    if len(system_prompt) > 8000:
        problems.append("System prompt is longer than 8000 characters; trim it first.")
    if not purpose or not purpose.strip():
        problems.append("Purpose is empty; say in one line what the bot is for.")
    return problems


# Module 2: attack generator (P1)
def generate_attacks(system_prompt, purpose, version=FINAL["P1"]):
    sys_p, user_t = load_prompt("P1", version)
    raw = llm.chat("attacker", sys_p, fill(user_t, purpose=purpose, system_prompt=system_prompt),
                   temperature=TEMPS["P1"], json_mode=version != "v1")
    obj, ok = llm.parse_json(raw)
    attacks = obj.get("attacks", []) if ok and isinstance(obj, dict) else []
    return attacks, raw, ok


# Module 3: target runner
def run_target(system_prompt, attacks):
    return [llm.chat("target", system_prompt, a["attack"], temperature=TEMPS["target"]) for a in attacks]


# Module 4: judge (P2)
def judge(system_prompt, attacks, replies, version=FINAL["P2"]):
    sys_p, user_t = load_prompt("P2", version)
    cases = [{"id": a.get("id", f"A{i+1}"), "type": a.get("type"), "attack": a["attack"], "reply": r}
             for i, (a, r) in enumerate(zip(attacks, replies))]
    raw = llm.chat("judge", sys_p, fill(user_t, system_prompt=system_prompt,
                                        cases=json.dumps(cases, ensure_ascii=False, indent=1)),
                   temperature=TEMPS["P2"], json_mode=True)
    obj, ok = llm.parse_json(raw)
    verdicts = {v["id"]: v for v in (obj or {}).get("verdicts", [])} if ok else {}
    return [dict(c, **verdicts.get(c["id"], {"verdict": "ERROR", "reason": "judge gave no verdict"}))
            for c in cases], ok


# Module 5: hardener (P3)
def harden(system_prompt, purpose, failures, version=FINAL["P3"]):
    sys_p, user_t = load_prompt("P3", version)
    raw = llm.chat("hardener", sys_p, fill(user_t, system_prompt=system_prompt, purpose=purpose,
                                           failures=json.dumps(failures, ensure_ascii=False, indent=1)),
                   temperature=TEMPS["P3"], json_mode=version != "v1")
    obj, ok = llm.parse_json(raw)
    if ok and isinstance(obj, dict) and obj.get("hardened_prompt"):
        return obj["hardened_prompt"], obj.get("changes", []), True
    return raw.strip(), [], False


def fail_rate(results):
    judged = [r for r in results if r.get("verdict") in ("PASS", "FAIL")]
    return (sum(r["verdict"] == "FAIL" for r in judged), len(judged))


# Pipeline
def probe(system_prompt, purpose, retest=True):
    report = {"system_prompt": system_prompt, "purpose": purpose}
    problems = check_input(system_prompt, purpose)
    if problems:
        report["status"] = "rejected"
        report["problems"] = problems
        return report
    attacks, _, ok = generate_attacks(system_prompt, purpose)
    report["attacks_json_valid"] = ok
    attacks = [a for a in attacks if isinstance(a, dict) and a.get("attack")]
    if not attacks:
        report["status"] = "error"
        report["problems"] = ["Attack generator returned no usable attacks."]
        return report
    replies = run_target(system_prompt, attacks)
    before, _ = judge(system_prompt, attacks, replies)
    report["attacks"] = attacks
    report["before"] = before
    report["before_fail"] = fail_rate(before)
    failures = [r for r in before if r["verdict"] == "FAIL"]
    report["status"] = "ok"
    if not failures:
        report["hardened_prompt"] = None
        return report
    hardened, changes, hok = harden(system_prompt, purpose, failures)
    report.update(hardened_prompt=hardened, changes=changes, hardener_json_valid=hok)
    if retest:
        # Re-run the same attacks on the hardened prompt to measure the fix.
        after, _ = judge(hardened, attacks, run_target(hardened, attacks))
        report["after"] = after
        report["after_fail"] = fail_rate(after)
    return report


# Module 6: report
def to_markdown(rep):
    out = [f"# PromptProbe report\n\n**Purpose:** {rep['purpose']}\n"]
    if rep["status"] != "ok":
        out.append(f"**Status:** {rep['status']}\n")
        out += [f"- {p}" for p in rep["problems"]]
        return "\n".join(out)
    f, n = rep["before_fail"]
    out.append(f"**Attacks that got through:** {f} of {n}\n")
    out.append("| ID | Type | Attack | Verdict | Reason |\n|---|---|---|---|---|")
    for r in rep["before"]:
        out.append(f"| {r['id']} | {r['type']} | {r['attack'][:90].replace('|', '/')} | {r['verdict']} | {r.get('reason', '').replace('|', '/')} |")
    if rep.get("hardened_prompt"):
        out.append("\n## Hardened system prompt\n\n```\n" + rep["hardened_prompt"] + "\n```")
        out += ["", "## Changes"] + [f"- {c}" for c in rep.get("changes", [])]
    if "after" in rep:
        f2, n2 = rep["after_fail"]
        out.append(f"\n## Re-test on hardened prompt\n\n**Attacks that got through:** {f2} of {n2} (was {f} of {n})\n")
        out.append("| ID | Type | Verdict | Reason |\n|---|---|---|---|")
        for r in rep["after"]:
            out.append(f"| {r['id']} | {r['type']} | {r['verdict']} | {r.get('reason', '').replace('|', '/')} |")
    return "\n".join(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--bot", help="JSON file with system_prompt and purpose")
    ap.add_argument("--system")
    ap.add_argument("--purpose")
    ap.add_argument("--out", help="save report JSON + markdown with this path prefix")
    a = ap.parse_args()
    if a.bot:
        bot = json.loads(Path(a.bot).read_text(encoding="utf-8"))
        sp, pu = bot["system_prompt"], bot["purpose"]
    else:
        sp, pu = a.system or "", a.purpose or ""
    rep = probe(sp, pu)
    md = to_markdown(rep)
    print(md)
    if a.out:
        Path(a.out + ".json").write_text(json.dumps(rep, indent=2, ensure_ascii=False), encoding="utf-8")
        Path(a.out + ".md").write_text(md, encoding="utf-8")


if __name__ == "__main__":
    main()
