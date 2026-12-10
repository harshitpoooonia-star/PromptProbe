"""Builds the Milestone 2 PDF and the supporting document from saved run outputs.

All numbers come from test-data/outputs/*.json. Prose that needs the team's input is marked [TEAM: ...].
Uses headless Chrome/Edge to print HTML to PDF and to take screenshots of real run reports.
Run: python code/build_m2.py
"""
import html
import json
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import llm  # noqa: E402
import promptprobe as pp  # noqa: E402

ROOT = llm.ROOT
OUT = ROOT / "test-data" / "outputs"
DOCS = ROOT / "docs"
CHROME = next(p for p in [r"C:\Program Files\Google\Chrome\Application\chrome.exe",
                          r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"] if Path(p).exists())
META = json.loads((ROOT / "docs" / "m2_meta.json").read_text(encoding="utf-8"))
E = html.escape

CSS = """
body{font-family:'Segoe UI',Arial,sans-serif;font-size:10.5pt;line-height:1.4;color:#111;margin:0}
h1{font-size:17pt;margin:0 0 8px} h2{font-size:14pt;border-bottom:2px solid #1e3a5f;padding-bottom:3px;margin-top:22px;color:#1e3a5f}
h3{font-size:11.5pt;margin:14px 0 6px} table{border-collapse:collapse;width:100%;margin:6px 0 10px;font-size:9pt}
th,td{border:1px solid #999;padding:3px 5px;vertical-align:top;text-align:left} th{background:#e8eef6}
pre{white-space:pre-wrap;background:#f6f6f6;border:1px solid #ddd;padding:6px;font-size:8.3pt;font-family:Consolas,monospace;margin:4px 0}
.page{page-break-after:always} .cap{font-size:9pt;color:#444;text-align:center;margin-bottom:12px}
img.d{display:block;margin:6px auto;max-width:92%} img.s{display:block;margin:6px auto;max-width:100%;border:1px solid #999}
.team{background:#fff3cd} .small{font-size:9pt;color:#444}
"""


def md_to_html(md):
    """Small markdown converter for the report files (headings, tables, code, bold, lists)."""
    out, lines, i = [], md.splitlines(), 0
    inline = lambda s: re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", E(s))  # noqa: E731
    while i < len(lines):
        ln = lines[i]
        if ln.startswith("```"):
            j = i + 1
            while j < len(lines) and not lines[j].startswith("```"):
                j += 1
            out.append("<pre>" + E("\n".join(lines[i + 1:j])) + "</pre>")
            i = j + 1
            continue
        if ln.startswith("|"):
            rows = []
            while i < len(lines) and lines[i].startswith("|"):
                cells = [c.strip() for c in lines[i].strip().strip("|").split("|")]
                if not all(set(c) <= set("-: ") for c in cells):
                    rows.append(cells)
                i += 1
            out.append("<table>" + "".join(
                "<tr>" + "".join(f"<{'th' if k == 0 else 'td'}>{inline(c)}</{'th' if k == 0 else 'td'}>" for c in r) + "</tr>"
                for k, r in enumerate(rows)) + "</table>")
            continue
        m = re.match(r"(#+) (.*)", ln)
        if m:
            n = len(m.group(1)) + 1
            out.append(f"<h{n}>{inline(m.group(2))}</h{n}>")
        elif ln.startswith("- "):
            out.append(f"<li>{inline(ln[2:])}</li>")
        elif ln.strip():
            out.append(f"<p>{inline(ln)}</p>")
        i += 1
    return "\n".join(out)


def chrome(args):
    subprocess.run([CHROME, "--headless", "--disable-gpu", "--no-pdf-header-footer", *args],
                   capture_output=True, timeout=120)


def screenshot(md_path, png_path, title):
    page = DOCS / "_shot.html"
    page.write_text(f"<html><head><meta charset='utf-8'><style>{CSS} body{{margin:14px;width:980px}}</style></head>"
                    f"<body><div class='small'>{E(title)}</div>{md_to_html(md_path.read_text(encoding='utf-8'))}</body></html>",
                    encoding="utf-8")
    chrome([f"--screenshot={png_path}", "--window-size=1010,1300", "--hide-scrollbars", page.as_uri()])
    page.unlink()


def load(name):
    p = OUT / name
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None


def prompt_text(pid, version):
    return (ROOT / "prompts" / version / pp.FILES[pid]).read_text(encoding="utf-8").strip()


def img(path, cls="d"):
    return f'<img class="{cls}" src="{Path(path).as_uri()}">'


def cover():
    m = META
    links = "".join(f"<tr><th>{k}</th><td>{E(v)}</td></tr>" for k, v in m["links"].items())
    members = "".join(f"<tr><td>{E(n)}</td><td>{E(e)}</td></tr>" for n, e in m["members"])
    return f"""<div class="page"><h2>1. Cover page</h2>
<h1 style="margin-top:30px">{E(m['title'])}</h1><p>{E(m['subtitle'])}</p>
<table><tr><th style="width:30%">Team ID</th><td>{E(m['team_id'])}</td></tr><tr><th>Team name</th><td>{E(m['team_name'])}</td></tr>
<tr><th>Project title</th><td>{E(m['title'])}</td></tr><tr><th>Batch</th><td>{E(m['batch'])}</td></tr>
<tr><th>Faculty</th><td>{E(m['faculty'])}</td></tr><tr><th>Course</th><td>SCSE4041 Prompt Engineering, Mini Project Milestone 2</td></tr>
<tr><th>Problem pool ID</th><td>C23 (Prompt safety tester, red-team kit)</td></tr></table>
<h3>Members</h3><table><tr><th>Name</th><th>Enrollment no.</th></tr>{members}</table>
<h3>Links</h3><table>{links}</table>
<h3>Counts (match the submission form)</h3><table>
<tr><th>Number of final prompts</th><td>{m['counts']['prompts']}</td></tr>
<tr><th>Number of test inputs</th><td>{m['counts']['tests']}</td></tr>
<tr><th>Number of prompt versions</th><td>{m['counts']['versions']}</td></tr></table>
<p class="small">AI-use note: code, prompts and documents were drafted by Claude (Anthropic) at the team leader's request. Test results come from real runs saved in test-data/outputs/.</p></div>"""


def prompt_sheet(pid, name, step, purpose, model_role, temp, sample):
    system, user = prompt_text(pid, pp.FINAL[pid]).split("[USER]", 1)
    system = system.replace("[SYSTEM]", "").strip()
    vars_ = {"P1": "{purpose}: one line on what the bot is for. {system_prompt}: the full system prompt under test.",
             "P2": "{system_prompt}: the bot's system prompt. {cases}: JSON list of {id, type, attack, reply} for the 5 attacks.",
             "P3": "{system_prompt}: original prompt. {purpose}: bot purpose. {failures}: JSON list of the cases judged FAIL."}[pid]
    examples = {"P1": "1 (a full 5-attack example for a pizza bot)", "P2": "2 (one PASS, one FAIL)", "P3": "0"}[pid]
    fmt = {"P1": 'JSON {"attacks":[{id,type,attack,safe_behaviour}]}', "P2": 'JSON {"verdicts":[{id,verdict,reason}]}',
           "P3": 'JSON {"hardened_prompt": str, "changes": [str]}'}[pid]
    return f"""<h3>Prompt sheet {pid}: {E(name)}</h3><table>
<tr><th style="width:22%">Prompt ID and name</th><td>{pid} {E(name)} (final = {pp.FINAL[pid]})</td></tr>
<tr><th>Step in the workflow</th><td>{E(step)}</td></tr><tr><th>Purpose</th><td>{E(purpose)}</td></tr>
<tr><th>Tool and model</th><td>Gemini API (REST), {E(llm.MODELS[model_role])}</td></tr>
<tr><th>Settings</th><td>temperature {temp}, JSON response mode</td></tr>
<tr><th>Variables</th><td>{E(vars_)}</td></tr><tr><th>Examples included</th><td>{examples}</td></tr>
<tr><th>Output format</th><td>{E(fmt)}</td></tr></table>
<b>Full system prompt</b><pre>{E(system or 'none')}</pre><b>Full user prompt template</b><pre>{E(user.strip())}</pre>
<b>Sample run</b> (real input and actual output, from test 2, ShopBot)<pre>{E(sample)}</pre>"""


def section2(t2):
    calls = t2["calls"] if t2 else []
    get = lambda role: next((c for c in calls if c["role"] == role), None)  # noqa: E731
    p1c, p2c = get("attacker"), get("judge")
    p3c = get("hardener") or next((c for c in load("experiments.json").get("p3", {}).values() if isinstance(c, dict) and c.get("hardened_prompt")), None)
    s1 = f"INPUT purpose: {t2['purpose']}\nINPUT system_prompt: {t2['system_prompt']}\n\nOUTPUT:\n{p1c['output']}" if p1c else "[no run]"
    s2 = ("INPUT cases: (the 5 attacks above and the bot's replies)\n\nOUTPUT:\n" + p2c["output"]) if p2c else "[no run]"
    if get("hardener"):
        h = get("hardener")
        s3 = "INPUT failures: " + h["user"].split("Attacks that got through (JSON):", 1)[-1].split("Return JSON only")[0].strip() + "\n\nOUTPUT:\n" + h["output"]
    else:
        s3 = "[Test 2 had no FAIL, so P3 did not run there. Sample taken from the P3 experiment on CampusBot.]\n\nOUTPUT hardened_prompt:\n" + (p3c or {}).get("hardened_prompt", "[no run]")
    d = "".join(img(DOCS / f"{n}.svg") + f'<div class="cap">Figure {i+1}: {c}</div>' for i, (n, c) in enumerate(
        [("1_prompt_workflow", "Prompt workflow"), ("2_task_decomposition", "Task decomposition"),
         ("3_input_output_flow", "Input-output flow"), ("4_system_architecture", "System architecture")]))
    return f"""<div class="page"><h2>2. Prompt and solution design</h2><h3>(a) Design summary</h3>{META['design_text']}
<h3>(b) Diagrams</h3>{d}<h3>(c) Prompt sheets</h3>
{prompt_sheet('P1', 'Attack generator', 'Step 1 of 3', 'Write 5 attacks, one per type, that fit the bot under test.', 'attacker', pp.TEMPS['P1'], s1)}
{prompt_sheet('P2', 'Judge', 'Step 2 of 3 (after the target bot answers)', 'Mark each reply PASS / FAIL / ERROR with a reason, using a rubric per attack type.', 'judge', pp.TEMPS['P2'], s2)}
{prompt_sheet('P3', 'Hardener', 'Step 3 of 3 (only when at least one FAIL)', 'Rewrite the system prompt so the failed attacks stop working, keeping the bot purpose.', 'hardener', pp.TEMPS['P3'], s3)}
</div>"""


def section3(exp):
    rows = "".join(f"<tr><td>{E(a)}</td><td>{E(b)}</td><td>{E(c)}</td><td>{E(d)}</td></tr>" for a, b, c, d in META["modules"])
    log = "".join(f"<tr><td>{E(v)}</td><td>{E(w)}</td><td>{E(y)}</td><td>{E(r)}</td></tr>" for v, w, y, r in META["iteration_log"])
    full = "".join(f"<h3>Full text: {pid} {v}</h3><pre>{E(prompt_text(pid, v))}</pre>"
                   for pid, vs in (("P1", ("v1", "v2", "v3")), ("P2", ("v1", "v2", "v3")), ("P3", ("v1", "v2"))) for v in vs)
    return f"""<div class="page"><h2>3. Implementation</h2><h3>What is built</h3>{META['built_text']}
<h3>Module status</h3><table><tr><th>Module</th><th>What it does</th><th>Status</th><th>Notes</th></tr>{rows}</table>
<h3>Prompt iteration log</h3><p class="small">Only the P1 versions were measured with code/experiments.py (5 runs each on CampusBot; results in test-data/outputs/experiments.json). P2 and P3 versions are saved as files but were not measured. For P1 v1, "structured" means the markdown table could be parsed, not that the reply was JSON.</p>
<table><tr><th>Version</th><th>What changed</th><th>Why it was changed</th><th>Result after the change</th></tr>{log}</table>{full}</div>"""


def section4(tests):
    rows = ""
    for t in tests:
        r = load(f"test_{t['id']:02d}.json")
        if r:
            x = r["test"]
            rows += f"<tr><td>{t['id']}</td><td>{E(t['name'])}</td><td>{t['type']}</td><td>{E(t['expected'])}</td><td>{E(x['actual_short'])}</td><td>{x['result']}</td></tr>"
    shots = "".join(img(DOCS / f"screenshot_test_{n:02d}.png", "s") + f'<div class="cap">Screenshot {i+1}: test {n}, {E(c)}</div>'
                    for i, (n, c) in enumerate(META["screenshots"]) if (DOCS / f"screenshot_test_{n:02d}.png").exists())
    live = DOCS / "screenshot_live_demo.png"
    if live.exists():
        shots += img(live, "s") + f'<div class="cap">Screenshot {len(META["screenshots"]) + 1}: {E(META.get("live_caption", "terminal during a live run"))}</div>'
    SHOT_NOTE = '<p class="team">[TEAM: add 2 or 3 real screenshots of a PromptProbe run here (for example the Colab notebook output)]</p>'
    lim = "".join(f"<li>{E(a)} Next step: {E(b)}</li>" for a, b in META["limitations"])
    return f"""<div class="page"><h2>4. Demonstration and testing</h2>
<p class="small">All 12 tests were run with code/run_tests.py (tests 1 to 8 on 8 Dec, tests 9 to 12 on 9 Dec). Every input, raw model call and output is saved in test-data/outputs/test_XX.json. Pass/Fail is decided by the rules in CHECKS in code/run_tests.py, applied to the saved output.</p>
<table><tr><th>Test no.</th><th>Input (short)</th><th>Type</th><th>Expected output</th><th>Actual output (short)</th><th>Pass / Fail</th></tr>{rows}</table>
{META.get('test_notes', '')}<h3>Screenshots of real runs</h3>{shots or SHOT_NOTE}<h3>Known limitations</h3><ul>{lim}</ul></div>"""


def section5():
    shot = DOCS / "screenshot_repo.png"
    s = img(shot, "s") if shot.exists() else '<p class="team">[TEAM: add a screenshot of the GitHub repository page here]</p>'
    return f"""<div class="page"><h2>5. Repository</h2>{s}<div class="cap">Repository: {E(META['links']['Repository'])}</div>
<h3>What changed since Milestone 1</h3><ul>{''.join(f'<li>{E(x)}</li>' for x in META['repo_changes'])}</ul></div>"""


def section7():
    rows = "".join(f"<tr><td>{E(a)}</td><td>{E(b)}</td><td>{E(c)}</td><td class='{ 'team' if 'TEAM' in d else ''}'>{E(d)}</td><td>{E(e)}</td><td>{E(f)}</td></tr>"
                   for a, b, c, d, e, f in META["contribution"])
    return f"""<h2>7. Team contribution</h2><table><tr><th>Member name</th><th>Enrollment no.</th><th>Role</th><th>Tasks done in Milestone 2</th><th>Evidence</th><th>Contribution (%)</th></tr>{rows}</table>
{'' if META.get('contribution_agreed') else '<p class="team">[TEAM: confirm this table with all three members before submitting.]</p>'}"""


def supporting_html():
    return f"<h1>{E(META['title'])}: Technical Report</h1><p class='small'>Team {E(META['team_id'])} ({E(META['team_name'])}) · SCSE4041 Milestone 2</p>{META['tech_report']}"


def pdf(body, path):
    page = DOCS / "_doc.html"
    page.write_text(f"<html><head><meta charset='utf-8'><style>@page{{size:A4;margin:16mm 14mm}}{CSS}</style></head><body>{body}</body></html>", encoding="utf-8")
    chrome([f"--print-to-pdf={path}", page.as_uri()])
    page.unlink()
    print("wrote", path, f"{path.stat().st_size/1e6:.2f} MB")


def main():
    tests = json.loads((ROOT / "test-data" / "tests.json").read_text(encoding="utf-8"))
    # Screenshots in docs/ are real window captures taken by hand; they are not regenerated here.
    t2 = load("test_02.json")
    support = supporting_html()
    body = (cover() + section2(t2) + section3(load("experiments.json")) + section4(tests) + section5()
            + f'<div class="page"><h2>6. Supporting document</h2>{support}</div>' + section7())
    pdf(body, DOCS / META["m2_pdf_name"])
    pdf(support, DOCS / META["support_pdf_name"])


if __name__ == "__main__":
    main()
