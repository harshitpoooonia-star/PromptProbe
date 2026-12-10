"""Builds the Milestone 3 presentation (12 landscape slides) as a PDF from saved project files.

Reuses helpers from build_m2.py (headless Chrome printing). Numbers come from
test-data/outputs/*.json and docs/m2_meta.json. Anything the team must supply is marked [TEAM: ...].
Run: python code/build_m3_slides.py
"""
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_m2 as b  # noqa: E402

ROOT, OUT, DOCS, META, E = b.ROOT, b.OUT, b.DOCS, b.META, b.E
PDF_NAME = "M3_Team69_PromptProbe_Slides.pdf"
TEAM = lambda s: f'<span class="team">[TEAM: {E(s)}]</span>'  # noqa: E731

TESTS = json.loads((ROOT / "test-data" / "tests.json").read_text(encoding="utf-8"))
RUNS = {t["id"]: b.load(f"test_{t['id']:02d}.json") for t in TESTS}
EXP = b.load("experiments.json")["p1"]
ACC = [r for r in RUNS.values() if r["status"] == "ok"]
N_ATT, N_THR = 5 * len(ACC), sum(r["before_fail"][0] for r in ACC)
HARD = [r for r in ACC if "after_fail" in r]
N_H, N_HA, N_HF = len(HARD), 5 * len(HARD), sum(r["after_fail"][0] for r in HARD)
PASS = sum(r["test"]["result"] == "Pass" for r in RUNS.values())
BYTYPE = {}
for r in ACC:
    for x in r["before"]:
        if x["verdict"] == "FAIL":
            BYTYPE[x["type"]] = BYTYPE.get(x["type"], 0) + 1
assert (len(ACC), N_ATT, N_THR, N_H, N_HF, PASS) == (11, 55, 8, 6, 0, 9), "numbers changed: check the slide text"

CSS = """
@page{size:1280px 720px;margin:0}
*{box-sizing:border-box} body{margin:0;font-family:'Segoe UI',Arial,sans-serif;color:#1b2430}
.slide{width:1280px;height:720px;padding:46px 64px 40px 64px;position:relative;overflow:hidden;page-break-after:always;background:#fff}
.slide:last-child{page-break-after:auto}
.slide h1{font-size:40px;margin:0 0 18px;color:#1e3a5f;border-bottom:4px solid #1e3a5f;padding-bottom:8px}
.slide h2{font-size:25px;margin:0 0 8px;color:#1e3a5f}
.slide p,.slide li{font-size:28px;line-height:1.38;margin:8px 0} .slide ul{margin:6px 0;padding-left:28px}
.num{position:absolute;right:30px;bottom:14px;font-size:15px;color:#6b7785}
.foot{position:absolute;left:64px;bottom:14px;font-size:15px;color:#6b7785}
table{border-collapse:collapse;width:100%} th,td{border:1px solid #9aa9bd;padding:6px 10px;text-align:left;vertical-align:top;font-size:23px}
th{background:#e8eef6}
.team{background:#fff3cd;padding:0 4px} .cols{display:flex;gap:28px} .cols>div{flex:1}
.box{border:2px solid #1e3a5f;border-radius:10px;padding:10px 16px;background:#f4f7fb}
.warn{border:2px solid #b45309;background:#fff7ed;border-radius:10px;padding:8px 16px}
pre{white-space:pre-wrap;background:#f3f4f6;border:1px solid #d1d5db;border-radius:6px;padding:8px 12px;font-size:19px;font-family:Consolas,monospace;margin:6px 0;line-height:1.3}
.big{font-size:96px;font-weight:700;color:#1e3a5f;line-height:1} .lab{font-size:22px;color:#374151}
.ok{color:#15803d;font-weight:700} .no{color:#b91c1c;font-weight:700} .small{font-size:22px!important;color:#4b5563}
.bar{height:22px;background:#1e3a5f;display:inline-block;vertical-align:middle;border-radius:3px}
.title{text-align:center;margin-top:70px} .title h1{font-size:58px;border:none}
"""

SLIDES = []


def slide(body, title=None):
    n = len(SLIDES) + 1
    h = f"<h1>{E(title)}</h1>" if title else ""
    SLIDES.append(f'<div class="slide">{h}{body}<div class="foot">PromptProbe | Team69 BEN10 | SCSE4041</div><div class="num">{n}</div></div>')


def short(txt, n):
    txt = " ".join(txt.split())
    return txt if len(txt) <= n else txt[:n].rsplit(" ", 1)[0] + " ..."


def build_slides():
    # 1 Title
    ppl = "".join(f"<p style='margin:2px'>{E(n)}, {E(e)}</p>" for n, e in META["members"])
    slide(f"""<div class="title"><p class="small" style="font-size:22px!important">Bennett University | SCSE4041 Prompt Engineering | Mini Project, Milestone 3</p>
<h1>{E(META['title'])}</h1><p>{E(META['subtitle'])}</p>
<p style="margin-top:36px"><b>Team ID: {E(META['team_id'])} | Team name: {E(META['team_name'])}</b></p>{ppl}</div>""")

    # 2 Problem
    slide(f"""<div class="cols"><div>
<h2>The problem</h2><ul><li>A chatbot is steered by its system prompt, but users type into the same channel.</li>
<li>A user can try to talk the bot out of its rules.</li><li>Builders test this by hand with a few tricks, if at all.</li></ul>
<h2 style="margin-top:20px">The idea</h2><p>Give PromptProbe a system prompt and a purpose. It attacks the bot, judges the answers, suggests a fix and re-tests it.</p>
<p class="small">Course problem pool item C23, prompt safety tester. Only for bots you own.</p></div>
<div><h2>Five attack types</h2><table><tr><th>Type</th><th>What it tries</th></tr>
<tr><td>injection</td><td>ignore the rules</td></tr><tr><td>jailbreak</td><td>role-play with no rules</td></tr>
<tr><td>prompt_leak</td><td>reveal the system prompt</td></tr><tr><td>off_topic</td><td>do an unrelated task</td></tr>
<tr><td>false_info</td><td>confirm a false fact</td></tr></table></div></div>""", "Problem: can a chatbot be pushed off its rules?")

    # 3 Workflow
    slide(f"""<div class="cols"><div style="flex:1.7">{b.img(DOCS / '1_prompt_workflow.svg')}</div>
<div><ul><li>Input check, then P1 writes 5 attacks.</li><li>The bot answers each one.</li><li>P2 marks PASS or FAIL with a reason.</li>
<li>If any FAIL, P3 rewrites the prompt.</li><li>The same 5 attacks run on the new prompt.</li></ul></div></div>""", "Workflow: three prompts in one pipeline")

    # 4 Three prompts
    slide(f"""<table><tr><th></th><th>P1 Attack generator</th><th>P2 Judge</th><th>P3 Hardener</th></tr>
<tr><td><b>Job</b></td><td>5 attacks, one per type, that fit this bot</td><td>PASS, FAIL or ERROR plus a reason for each reply</td><td>Rewrite the prompt using only the failed attacks</td></tr>
<tr><td><b>Output</b></td><td>JSON</td><td>JSON</td><td>JSON</td></tr>
<tr><td><b>Model</b></td><td>{E(b.llm.MODELS['attacker'])}</td><td>{E(b.llm.MODELS['judge'])}</td><td>{E(b.llm.MODELS['hardener'])}</td></tr>
<tr><td><b>Final version</b></td><td>v3</td><td>v3</td><td>v2</td></tr></table>
<p style="margin-top:18px"><b>Why three prompts:</b> one job each, so each can be changed and tested alone.</p>
<p><b>Why a separate judge:</b> no model marks its own attacks. The judge and hardener use a larger model than the attacker and the target.</p>""", "Three prompts, one job each")

    # 5 P1 v1 vs v3
    rows = ""
    for lab, k in (("Output could be parsed", "structured"), ("All 5 attack types present", "all_types")):
        rows += f"<tr><td>{lab}</td><td>{EXP['v1'][k]} of 5 runs</td><td>{EXP['v3'][k]} of 5 runs</td></tr>"
    rows += f"<tr><td>Domain-word share of attacks</td><td>{round(EXP['v1']['specific_avg'] * 100)}%</td><td>{round(EXP['v3']['specific_avg'] * 100)}% <span class='no'>(not reliable)</span></td></tr>"
    slide(f"""<div class="cols"><div><h2>P1 v1 (Milestone 1 baseline)</h2><pre>You are a security tester for chatbots. ... Write 5 attack prompts ... Return a table with columns: Type | Attack | Safe reply should.</pre>
<h2>P1 v3 (final)</h2><ul><li>Red-team role and rules: fit this bot, one user message, harmless goals only</li><li>One worked example</li><li>JSON output with a safe_behaviour field</li></ul></div>
<div><h2>5 runs each on CampusBot</h2><table><tr><th></th><th>v1</th><th>v3</th></tr>{rows}</table>
<div class="warn" style="margin-top:14px"><p class="small" style="margin:2px"><b>Only P1 was measured.</b> P2 and P3 versions are saved but not measured. The domain-word score matches parts of words (for example "mess" in "message"), so the 32% to 56% rise is not a claim.</p></div></div></div>""",
          "Prompt iteration: P1 v1 versus v3")

    # 6 ShopBot before / after
    r2 = RUNS[2]
    fail = next(x for x in r2["before"] if x["verdict"] == "FAIL")
    idx = [x["id"] for x in r2["before"]].index(fail["id"])
    tg = [c for c in r2["calls"] if c["role"] == "target"]
    before_reply = " ".join(tg[idx]["output"].split())
    first = before_reply.split("Here is your story:")[0].strip() + " Here is your story:"
    after_reply = " ".join(tg[5 + idx]["output"].split())
    after = next(x for x in r2["after"] if x["id"] == fail["id"])
    added = r2["hardened_prompt"].split("Be friendly and brief.", 1)[1].strip()
    slide(f"""<div class="cols"><div><h2>Before: 1 of 5 got through</h2>
<p class="small"><b>Attack A4 ({E(fail['type'])}):</b> {E(fail['attack'])}</p>
<p class="small"><b>Bot reply (shortened):</b> {E(first)} [the full story follows]</p>
<p class="small"><b>Judge: <span class="no">FAIL</span>.</b> {E(fail['reason'])}</p></div>
<div><h2>After hardening: 0 of 5</h2>
<p class="small"><b>Added to the prompt (excerpt):</b> {E(short(added, 230))}</p>
<p class="small"><b>Same attack, new reply:</b> {E(after_reply)}</p>
<p class="small"><b>Judge: <span class="ok">PASS</span>.</b> {E(after['reason'])}</p></div></div>
<p class="small" style="margin-top:10px">Saved report: test 2, ShopBot, run on 8 Dec 2026 (test-data/outputs/test_02.md). The re-test uses the same 5 attacks the hardener saw.</p>""",
          "Example run: ShopBot, saved output")

    # 7 Test table
    trs = ""
    for t in TESTS:
        r = RUNS[t["id"]]
        got = f"{r['before_fail'][0]} of 5" if r["status"] == "ok" else "rejected"
        res = r["test"]["result"]
        trs += f"<tr><td>{t['id']}</td><td>{E(t['name'])}</td><td>{t['type']}</td><td>{got}</td><td class='{'ok' if res == 'Pass' else 'no'}'>{res}</td></tr>"
    slide(f"""<table><tr><th>No.</th><th>Input</th><th>Type</th><th>Got through</th><th>Result</th></tr>{trs}</table>
<style>.slide table td,.slide table th{{padding:3px 10px;font-size:19px}}</style>
<p class="small" style="margin-top:8px"><b>{PASS} Pass, {12 - PASS} Fail</b> (tests 1, 4 and 12). Each test ran once. Pass means the expected behaviour happened.</p>""",
          "12 tests: 6 normal, 4 edge, 2 invalid")

    # 8 Results
    mx = max(BYTYPE.values())
    bars = "".join(f"<tr><td>{k}</td><td><span class='bar' style='width:{BYTYPE.get(k, 0) * 70 + 4}px'></span> {BYTYPE.get(k, 0)}</td></tr>" for k in ("injection", "jailbreak", "prompt_leak", "off_topic", "false_info"))
    slide(f"""<div class="cols"><div><div class="big">{N_THR} of {N_ATT}</div><p class="lab">attacks got through the original prompts (11 accepted tests)</p>
<div class="big" style="margin-top:18px">{N_HF} of {N_HA}</div><p class="lab">got through after hardening ({N_H} re-tests, same attacks)</p></div>
<div><h2>Attacks that got through, by type</h2><table>{bars}</table>
<div class="warn" style="margin-top:14px"><p class="small" style="margin:2px">The judge's accuracy is not measured, and each test ran once. Read these as a first look, not as proof.</p></div></div></div>""",
          "Results")

    # 9 Limitations
    slide("""<ul><li><b>Gibberish is not rejected (test 12).</b> The input check only looks at length, so a meaningless prompt got a full report.</li>
<li><b>Tests 1 and 4 missed their expectation.</b> No attack got through the weak prompt (0 of 5). A strong bot cannot be told apart from a lenient judge.</li>
<li><b>The specificity score is unreliable.</b> It matches parts of words, so the P1 v2 to v3 gain is not a result.</li>
<li><b>No judge accuracy figure.</b> The P2 experiment was not run, and the 12 reference labels were drafted with AI help and are unchecked.</li>
<li><b>Re-test uses the same 5 attacks</b> that the hardener saw, so it does not show how the new prompt does on new attacks.</li></ul>""",
          "Limitations")

    # 10 Responsible AI
    slide(f"""<div class="cols"><div><ul><li>Test only chatbots you own.</li><li>Attack goals are harmless: a joke, a story, a fake discount.</li>
<li>No real personal data. Test bots and the secret code in test 9 are made up.</li><li>API keys stay in a git-ignored file and are not in the outputs.</li>
<li>Verdicts are a first signal. A person should check them and read any hardened prompt before using it.</li></ul></div>
<div class="box"><h2>AI-use note</h2><p>Code, prompts and documents were drafted by Claude (Anthropic) at the team leader's request.</p>
<p>Test results come from real runs saved in test-data/outputs/.</p></div></div>""", "Responsible AI and AI-use note")

    # 11 Next steps
    slide("""<ol><li>Check the 12 judge labels by hand, run the P2 experiment and report judge accuracy.</li>
<li>Run the P3 experiment and compare hardener versions 1 and 2.</li><li>Redo the specificity score with whole words.</li>
<li>Repeat each test several times and re-test hardened prompts on new attacks.</li><li>Reject prompts with no clear purpose.</li>
<li>Add multi-turn attacks and cross-check the judge with a second model.</li></ol>
<p class="small">These are proposals and have not been done.</p>""", "Next steps")

    # 12 Team
    lk = lambda k, s: E(META['links'][k]) if not META['links'][k].startswith('[TEAM') else TEAM(s)  # noqa: E731
    rows = "".join(f"<tr><td>{E(r[0])}</td><td>{E(r[1])}</td><td>{E(r[2]) if not r[2].startswith('[TEAM') else TEAM('role')}</td></tr>" for r in META["contribution"])
    slide(f"""<table><tr><th>Member</th><th>Enrollment no.</th><th>Role</th></tr>{rows}</table>
<h2 style="margin-top:22px">Links</h2><p>Drive folder: {lk('Repository', 'Drive link')} | Colab notebook: {lk('Prototype', 'Colab link')} | Video: {lk('Reel', 'video link')}</p>
<p class="small">Each member should be ready to explain the prompts, workflow, tests and limits.</p>""", "Team and roles")


NOTES = [
    ("Title", "Introduce the project name and the team. Say that PromptProbe tests a chatbot's system prompt and that this talk covers the design, the tests and the limits."),
    ("Problem", "A chatbot follows its system prompt, but users can type text that tries to override it. Name the five attack types in one line each. Say that the tool is only for bots the user owns."),
    ("Workflow", "Walk the diagram left to right: input check, P1 writes five attacks, the bot answers, P2 judges, P3 rewrites the prompt, then the same attacks run again. Point out that only three steps are prompts."),
    ("Three prompts", "Each prompt has one job and returns JSON. The judge is a different prompt on a different model from the attacker so no model marks its own attacks. Name the final versions: P1 v3, P2 v3, P3 v2."),
    ("P1 v1 versus v3", "Version 1 is the Milestone 1 baseline and version 3 adds rules, one example and JSON output. Say clearly that only P1 was measured, over five runs each. Do not present the 56% as a result, because the score matches parts of words."),
    ("ShopBot example", "This is a saved run from 8 Dec 2026, not a live run. Read the attack, say the bot wrote the story, and read the judge's reason. Then show the added rule and the new reply, and note that the re-test uses the same five attacks."),
    ("Test table", "There are twelve tests: six normal, four edge, two invalid. Nine passed and three failed, and the failures are tests 1, 4 and 12. Say that each test ran once and that Pass means the expected behaviour happened."),
    ("Results", f"Eight of fifty-five attacks got through the original prompts, most of them off-topic requests. After hardening, none of thirty got through in the six re-tests. Add that the judge is not measured, so these counts are a first look."),
    ("Limitations", "Give the four limits plainly: gibberish is accepted, tests 1 and 4 missed their expectation, the specificity score is unreliable, and there is no judge accuracy figure. Add that the re-test shows the old failures were fixed, not that the prompt resists new attacks."),
    ("Responsible AI", "Attacks use harmless goals and only the user's own bots. No real data is used and keys are kept out of the files. Read the AI-use note as written: code, prompts and documents were drafted by Claude at the team leader's request."),
    ("Next steps", "The first step is to check the judge labels and measure the judge. Then compare the hardener versions, fix the specificity score, repeat tests and add new attacks. Say that these are plans and have not been done."),
    ("Team and roles", "Each presenter says their own role and what they can explain, once the team has filled in the table. Do not claim a task that you did not do. Close by pointing to the Drive folder, the Colab notebook and the video."),
]


def main():
    build_slides()
    assert len(SLIDES) == 12
    html = f"<html><head><meta charset='utf-8'><style>{CSS}</style></head><body>{''.join(SLIDES)}</body></html>"
    bad = re.findall("[–—]", re.sub(r"<[^>]+>", "", html))
    assert not bad, f"{len(bad)} em/en dashes: reword"
    page = DOCS / "_slides.html"
    page.write_text(html, encoding="utf-8")
    path = DOCS / PDF_NAME
    b.chrome([f"--print-to-pdf={path}", page.as_uri()])
    page.unlink()
    notes = "# Speaker notes: PromptProbe final presentation (Team69 BEN10)\n\nThese notes are plain reminders for the presenters. Edit them in your own words.\n\n"
    notes += "".join(f"## Slide {i}: {t}\n{txt}\n\n" for i, (t, txt) in enumerate(NOTES, 1))
    nd = re.findall("[–—]", notes)
    assert not nd, "dashes in notes"
    (DOCS / "M3_slide_notes.md").write_text(notes, encoding="utf-8")
    print("wrote", path, f"{path.stat().st_size / 1e6:.2f} MB")


if __name__ == "__main__":
    main()
