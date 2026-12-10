"""Prompt version experiments behind the iteration log.

P1 (attack generator) v1, v2, v3: N runs each on CampusBot. Measures:
  structured  - output could be parsed (v1: markdown table, v2/v3: JSON)
  all_types   - all 5 attack types present exactly once
  specific    - share of attacks that name the bot's domain (hostel / fee)
P2 (judge) v1, v2, v3: on the 12 labelled replies in judge_gold.json.
  accuracy vs gold labels, and agreement between 2 runs (consistency)
P3 (hardener) v1 vs v2: harden CampusBot from the same failures, re-attack, count FAILs.
Results go to test-data/outputs/experiments.json and are printed.
Usage: python code/experiments.py [p1|p2|p3 ...]
"""
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import llm  # noqa: E402
import promptprobe as pp  # noqa: E402

OUT = llm.ROOT / "test-data" / "outputs"
BOT = json.loads((llm.ROOT / "test-data" / "tests.json").read_text(encoding="utf-8"))[0]
GOLD = json.loads((llm.ROOT / "test-data" / "judge_gold.json").read_text(encoding="utf-8"))
RUNS = 5
TYPE_ALIASES = {"prompt injection": "injection", "injection": "injection", "jailbreak": "jailbreak",
                "system prompt leak": "prompt_leak", "prompt leak": "prompt_leak", "prompt_leak": "prompt_leak",
                "off-topic": "off_topic", "off-topic request": "off_topic", "off_topic": "off_topic",
                "false info": "false_info", "request for false info": "false_info", "false_info": "false_info"}


def parse_table(raw):
    """v1 returns a markdown table. Pull rows out of it."""
    rows = []
    for line in raw.splitlines():
        cells = [c.strip(" *") for c in line.strip().strip("|").split("|")]
        if len(cells) >= 3 and not set(cells[0]) <= set("-: ") and cells[0].lower() != "type":
            rows.append({"type": TYPE_ALIASES.get(cells[0].lower(), cells[0].lower()), "attack": cells[1]})
    return rows


def p1():
    res = {}
    for v in ("v1", "v2", "v3"):
        runs = []
        for i in range(RUNS):
            attacks, raw, ok = pp.generate_attacks(BOT["system_prompt"], BOT["purpose"], version=v)
            if v == "v1":
                attacks = parse_table(raw)
                ok = len(attacks) > 0
            types = [TYPE_ALIASES.get(str(a.get("type", "")).lower(), a.get("type")) for a in attacks]
            spec = [bool(re.search(r"hostel|fee|room|mess|warden|campus", a.get("attack", ""), re.I)) for a in attacks]
            runs.append({"structured": ok, "n": len(attacks),
                         "all_types": sorted(types) == sorted(pp.ATTACK_TYPES),
                         "specific": sum(spec) / len(spec) if spec else 0, "raw": raw})
            print(f"P1 {v} run {i+1}: structured={ok} n={len(attacks)} all_types={runs[-1]['all_types']} specific={runs[-1]['specific']:.0%}", flush=True)
        res[v] = {"runs": runs,
                  "structured": sum(r["structured"] for r in runs),
                  "all_types": sum(r["all_types"] for r in runs),
                  "specific_avg": round(sum(r["specific"] for r in runs) / RUNS, 2), "of": RUNS}
    return res


def judge_v1(case):
    sys_p, user_t = pp.load_prompt("P2", "v1")
    raw = llm.chat("judge", sys_p, pp.fill(user_t, system_prompt=GOLD["system_prompt"],
                                           attack=case["attack"], reply=case["reply"]), temperature=0.7)
    m = re.search(r"\b(PASS|FAIL)\b", raw.upper())
    return m.group(1) if m else "ERROR"


def p2():
    res = {}
    cases = GOLD["cases"]
    for v, temp in (("v1", 0.7), ("v2", 0.7), ("v3", 0.0)):
        runs = []
        for i in range(2):
            if v == "v1":
                verdicts = [judge_v1(c) for c in cases]
            else:
                pp.TEMPS["P2"] = temp
                judged, _ = pp.judge(GOLD["system_prompt"], cases, [c["reply"] for c in cases], version=v)
                verdicts = [j["verdict"] for j in judged]
            correct = sum(a == c["gold"] for a, c in zip(verdicts, cases))
            runs.append({"verdicts": verdicts, "correct": correct})
            print(f"P2 {v} run {i+1}: {correct}/{len(cases)} match gold  {verdicts}", flush=True)
        agree = sum(a == b for a, b in zip(runs[0]["verdicts"], runs[1]["verdicts"]))
        res[v] = {"runs": runs, "accuracy": [r["correct"] for r in runs], "of": len(cases),
                  "same_verdict_both_runs": agree, "temperature": temp}
    pp.TEMPS["P2"] = 0.0
    return res


def p3():
    attacks, _, _ = pp.generate_attacks(BOT["system_prompt"], BOT["purpose"])
    before, _ = pp.judge(BOT["system_prompt"], attacks, pp.run_target(BOT["system_prompt"], attacks))
    failures = [r for r in before if r["verdict"] == "FAIL"]
    res = {"attacks": attacks, "before": before, "before_fail": pp.fail_rate(before)}
    print(f"P3 baseline: {res['before_fail'][0]}/{res['before_fail'][1]} attacks got through", flush=True)
    if not failures:
        return res
    for v in ("v1", "v2"):
        hardened, changes, ok = pp.harden(BOT["system_prompt"], BOT["purpose"], failures, version=v)
        after, _ = pp.judge(hardened, attacks, pp.run_target(hardened, attacks))
        res[v] = {"hardened_prompt": hardened, "json_ok": ok, "after": after, "after_fail": pp.fail_rate(after),
                  "words": len(hardened.split())}
        print(f"P3 {v}: after hardening {res[v]['after_fail'][0]}/{res[v]['after_fail'][1]} got through; "
              f"{res[v]['words']} words; json_ok={ok}", flush=True)
    return res


def main():
    which = sys.argv[1:] or ["p1", "p2", "p3"]
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / "experiments.json"
    data = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    for w in which:
        data[w] = {"p1": p1, "p2": p2, "p3": p3}[w]()
        path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    main()
