"""Milestone 2 PDF and supporting document in the same visual format as the Milestone 3 report
(visual-explainer kit, Paper register, A4, finding headings, kit diagrams and charts, isometric figure).

Content is Milestone 2 only: three prompts (P1, P2, P3), 12 tests, 8 versions. No P0 purpose check
(that is the Milestone 3 change). All numbers come from the saved runs in test-data/outputs/ and
the text in docs/m2_meta.json.

Pipeline: write docs/ve/*.src.html -> visual-explainer kit/render.mjs inlines the kit -> headless Chrome prints PDF.
Run (Windows, from the repo folder): python code/build_m2_ve.py
Writes docs/redesign/M2_Team69_PromptProbe.pdf and docs/redesign/BEN10_TechnicalReport.pdf
"""
import html
import json
import re
import subprocess
import sys
from pathlib import Path

E = html.escape
ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"
OUT = DOCS / "ve"
REDESIGN = DOCS / "redesign"
META = json.loads((DOCS / "m2_meta.json").read_text(encoding="utf-8"))
TESTS = json.loads((ROOT / "test-data" / "tests.json").read_text(encoding="utf-8"))
VE = Path(r"C:\Users\harsh\AppData\Local\Claude-Data\claude_pzs8sxrjxfjjc\rpm\5c98c1ff\025fc9c4"
          r"\plugin_01QCEYqRrVde92m6C3seQmGv\skills\visual-explainer")
CHROME = next(p for p in [r"C:\Program Files\Google\Chrome\Application\chrome.exe",
                          r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"] if Path(p).exists())
RUN_TAG = f"PromptProbe · {META['team_id']} {META['team_name']} · SCSE4041 Milestone 2"
FINAL = {"P1": "v3", "P2": "v3", "P3": "v2"}
FILES = {"P1": "P1_attack_generator.txt", "P2": "P2_judge.txt", "P3": "P3_hardener.txt"}
# Models and temperatures of the recorded runs (same as the technical report table in m2_meta.json)
MODELS = {"P1": ("gemini-3.1-flash-lite", "0.9"), "BOT": ("gemini-3.5-flash-lite", "0.7"),
          "P2": ("gemini-3.5-flash", "0.0"), "P3": ("gemini-3.5-flash", "0.2")}


def load(name):
    p = ROOT / "test-data" / "outputs" / name
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None


def prompt_text(pid, version):
    return (ROOT / "prompts" / version / FILES[pid]).read_text(encoding="utf-8").strip()


def ph(s):
    """Placeholders that the team still has to fill are shown in a yellow box, never hidden."""
    s = str(s)
    return f'<span class="ph">{E(s)}</span>' if "[TEAM" in s else E(s)


# ---------------- data from the saved runs ----------------
RUNS = {}
for t in TESTS:
    d = load(f"test_{t['id']:02d}.json")
    if d:
        RUNS[t["id"]] = d
ACCEPTED = [i for i, d in RUNS.items() if d.get("status") == "ok"]
N_ATT = sum(RUNS[i]["before_fail"][1] for i in ACCEPTED)
N_THROUGH = sum(RUNS[i]["before_fail"][0] for i in ACCEPTED)
HARD = [i for i in ACCEPTED if RUNS[i].get("after_fail")]
N_AFTER_ATT = sum(RUNS[i]["after_fail"][1] for i in HARD)
N_AFTER = sum(RUNS[i]["after_fail"][0] for i in HARD)
PASSES = sum(1 for i in RUNS if RUNS[i]["test"]["result"] == "Pass")
FAILED = [i for i in RUNS if RUNS[i]["test"]["result"] != "Pass"]
assert (len(RUNS), PASSES, N_ATT, N_THROUGH, len(HARD), N_AFTER) == (12, 9, 55, 8, 6, 0), \
    (len(RUNS), PASSES, N_ATT, N_THROUGH, len(HARD), N_AFTER)

EXP = (load("experiments.json") or {}).get("p1", {})
P1_ROWS = {}
for v, d in EXP.items():
    runs = d["runs"]
    P1_ROWS[v] = {"n": len(runs), "ok": sum(1 for r in runs if r["structured"]), "types": [bool(r["all_types"]) for r in runs],
                  "spec": round(100 * sum(r["specific"] for r in runs) / len(runs))}
assert [(P1_ROWS[v]["ok"], sum(P1_ROWS[v]["types"]), P1_ROWS[v]["spec"]) for v in ("v1", "v2", "v3")] == [(5, 4, 32), (5, 5, 36), (5, 5, 56)]


# ---------------- figures (hand-drawn SVG with the kit's parts) ----------------
def node(x, y, w, h, title, subs=(), key=False, main=15, sub=12):
    lines = [f'<text x="{x + w / 2}" y="{y + 24}" style="font-size:{main}px">{E(title)}</text>']
    for k, s in enumerate(subs):
        lines.append(f'<text class="sub" x="{x + w / 2}" y="{y + 44 + k * 16}" style="font-size:{sub}px">{E(s)}</text>')
    return f'<g class="ve-n{" is-key" if key else ""}"><rect class="sh" x="{x}" y="{y}" width="{w}" height="{h}" rx="8"/>{"".join(lines)}</g>'


def edge(d, label=None, lx=0, ly=0, cls="", size=12):
    s = f'<path class="ve-e {cls}" d="{d}"/>'
    if label:
        s += f'<text class="ve-el" x="{lx}" y="{ly}" style="font-size:{size}px">{E(label)}</text>'
    return s


def svg(W, H, body, label):
    return f'<svg class="ve-svg" viewBox="0 0 {W} {H}" aria-label="{E(label)}">{body}</svg>'


def short_model(m):
    return re.sub(r"^gemini-\d\.\d-", "", m)


def fig_workflow():
    BW, BH = 140, 62
    cols = [8, 220, 432, 632]
    y1, y2 = 92, 214
    b = []
    my, my2 = y1 + BH / 2, y2 + BH / 2
    mid = lambda a, c: (cols[a] + BW + cols[c]) / 2  # noqa: E731
    b.append(edge(f"M{cols[0] + BW} {my} H{cols[1] - 6}"))
    b.append(edge(f"M{cols[1] + BW} {my} H{cols[2] - 6}", "valid", mid(1, 2), my - 9, "is-hot"))
    b.append(edge(f"M{cols[2] + BW} {my} H{cols[3] - 6}", "attacks", mid(2, 3), my - 9))
    bx = cols[3] + BW / 2
    b.append(edge(f"M{bx} {y1 + BH} V{y2 - 6}", "5 replies", bx + 44, (y1 + BH + y2) / 2 + 4))
    b.append(edge(f"M{cols[3]} {my2} H{cols[2] + BW + 6}", "FAIL", mid(2, 3), my2 - 9))
    b.append(edge(f"M{cols[2]} {my2} H{cols[1] + BW + 6}", "rewrite", mid(1, 2), my2 - 9))
    b.append(edge(f"M{cols[1]} {my2} H{cols[0] + BW + 6}", "count", mid(0, 1), my2 - 9))
    cx = cols[1] + BW / 2
    b.append(f'<path class="ve-e is-async" d="M{cx} {y1} V48"/>')
    b.append(f'<rect class="ve-bnd" x="{cx - 135}" y="8" width="270" height="34" rx="6"/>'
             f'<text class="ve-tag risk" x="{cx}" y="30" text-anchor="middle" style="font-size:12px">too short or empty: stop, no model call</text>')
    b.append(node(cols[0], y1, BW, BH, "Input", ["prompt + purpose"]))
    b.append(node(cols[1], y1, BW, BH, "Input check", ["Python, no model"]))
    for key, col, row_y, title in (("P1", 2, y1, "P1 Attacks"), ("BOT", 3, y1, "Target bot"), ("P2", 3, y2, "P2 Judge"), ("P3", 2, y2, "P3 Hardener")):
        b.append(node(cols[col], row_y, BW, BH, title, [f"{short_model(MODELS[key][0])} · T {MODELS[key][1]}"], key=key != "BOT"))
    b.append(node(cols[1], y2, BW, BH, "Re-test", ["same attacks"]))
    b.append(node(cols[0], y2, BW, BH, "Report", ["before vs after"]))
    return svg(780, y2 + BH + 6, "".join(b), "PromptProbe prompt workflow from input to report")


def fig_decomposition():
    W = 780
    cw, gap = 140, 20
    b = [node(240, 4, 300, 50, "Red-team one chatbot prompt", [], key=True)]
    subs = [("Find weaknesses", "P1 attack generator", ["5 attacks,", "5 types"], True),
            ("Run the attacks", "Target runner", ["1 call per", "attack"], False),
            ("Decide outcome", "P2 judge", ["PASS or FAIL", "plus a reason"], True),
            ("Fix the prompt", "P3 hardener", ["one rule per", "failed type"], True),
            ("Prove the fix", "Re-test", ["same attacks,", "judged again"], False)]
    for i, (t, who, d, key) in enumerate(subs):
        x = i * (cw + gap)
        b.append(edge(f"M390 54 V74 H{x + cw / 2} V94"))
        b.append(node(x, 98, cw, 48, t, [], main=14))
        b.append(edge(f"M{x + cw / 2} 146 V170"))
        b.append(node(x, 174, cw, 74, who, d, key=key, main=14, sub=12))
    return svg(W, 256, "".join(b), "Task decomposition of the red-team job into five steps")


def fig_io():
    W = 780
    b = []
    bw, bh = 200, 78
    xs = [8, 290, 572]
    b.append(node(xs[0], 8, bw, bh, "IN", ["system_prompt", "purpose (one line)"]))
    b.append(node(xs[1], 8, bw, bh, "P1 out (JSON)", ["attacks[id, type,", "attack, safe_behaviour]"], key=True))
    b.append(node(xs[2], 8, bw, bh, "Target out (text)", ["one reply per attack"]))
    b.append(node(xs[2], 130, bw, bh, "P2 out (JSON)", ["verdicts[id, verdict,", "reason]"], key=True))
    b.append(node(xs[1], 130, bw, bh, "P3 out (JSON)", ["hardened_prompt,", "changes[]"], key=True))
    b.append(node(xs[0], 130, bw, bh, "Re-test", ["same attacks on the", "hardened prompt"]))
    b.append(node(8, 252, 764, 62, "OUT: report.md + report.json", ["attacks, verdicts, hardened prompt, FAIL count before and after"]))
    b.append(edge(f"M{xs[0] + bw} 47 H{xs[1] - 6}"))
    b.append(edge(f"M{xs[1] + bw} 47 H{xs[2] - 6}", "attacks", (xs[1] + bw + xs[2]) / 2, 38))
    b.append(edge(f"M{xs[2] + bw / 2} {8 + bh} V124", "replies", xs[2] + bw / 2 + 36, 112))
    b.append(edge(f"M{xs[2]} 169 H{xs[1] + bw + 6}", "FAILs", (xs[1] + bw + xs[2]) / 2, 160))
    b.append(edge(f"M{xs[1]} 169 H{xs[0] + bw + 6}", "rewrite", (xs[0] + bw + xs[1]) / 2, 160))
    b.append(edge(f"M{xs[0] + bw / 2} {130 + bh} V246"))
    b.append(edge(f"M{xs[2] + bw / 2} {130 + bh} V246"))
    return svg(W, 320, "".join(b), "Input-output flow: data passed between the steps")


def fig_architecture():
    W = 780
    b = []
    b.append(node(8, 20, 170, 62, "Colab notebook / CLI", ["user interface"], main=14))
    b.append(node(230, 20, 170, 62, "promptprobe.py", ["pipeline + report"], key=True, main=14))
    b.append(node(230, 140, 170, 62, "llm.py", ["REST client"], main=14))
    b.append(node(452, 140, 170, 62, "Gemini API", ["3 models, 4 roles"], key=True, main=14))
    b.append(node(452, 8, 190, 50, "prompts/final/", ["P1, P2, P3 text files"], main=14, sub=11))
    b.append(node(452, 70, 190, 50, "test-data/", ["inputs and saved runs"], main=14, sub=11))
    b.append(node(8, 140, 170, 62, "run_tests.py", ["experiments.py"], main=14))
    b.append(node(230, 246, 170, 56, "API keys", [".env or Colab secret"], main=14, sub=11))
    b.append(edge("M178 51 H224"))
    b.append(edge("M400 33 H446", "reads", 423, 25))
    b.append(edge("M400 95 H446", "reads, writes", 423, 87))
    b.append(edge("M315 82 V134"))
    b.append(edge("M400 171 H446", "HTTPS", 423, 163))
    b.append(edge("M315 246 V208", "keys", 345, 232))
    b.append(edge("M178 171 H204 V70 H224"))
    return svg(W, 310, "".join(b), "System architecture: interface, pipeline, model client and saved files")


def fig_got_through():
    """Attacks that got through the original prompt (open circle) and the hardened prompt (filled), per accepted test."""
    ids = sorted(ACCEPTED)
    W, row, lab = 780, 24, 13
    L, R, top = 250, 640, 30
    H = top + row * len(ids) + 26
    sx = lambda v: L + (R - L) * v / 5  # noqa: E731
    p = []
    for v in range(0, 6):
        p.append(f'<line class="g" x1="{sx(v)}" y1="{top - 8}" x2="{sx(v)}" y2="{H - 22}"/>'
                 f'<text class="ax" x="{sx(v)}" y="{H - 6}" style="font-size:{lab - 1}px">{v}</text>')
    p.append(f'<circle class="b" cx="{L + 6}" cy="10" r="6"/><text class="k" x="{L + 18}" y="15" style="font-size:{lab}px">Original prompt</text>'
             f'<circle class="f" cx="{L + 150}" cy="10" r="6"/><text class="k" x="{L + 162}" y="15" style="font-size:{lab}px">Hardened prompt</text>')
    for k, i in enumerate(ids):
        d = RUNS[i]
        y = top + k * row + row / 2
        b = d["before_fail"][0]
        name = d["test"]["name"].replace(" (baseline from M1)", "").replace(" (no diagnosis)", "")
        p.append(f'<text class="lab" x="{L - 14}" y="{y + 4.5}" style="font-size:{lab}px">{i}. {E(name)}</text>')
        if d.get("after_fail"):
            a = d["after_fail"][0]
            cls = "up" if a < b else "eq"
            p.append(f'<line class="link {cls}" x1="{sx(b)}" y1="{y}" x2="{sx(a)}" y2="{y}"/>')
            p.append(f'<circle class="b" cx="{sx(b)}" cy="{y}" r="6"/><circle class="f {cls}" cx="{sx(a)}" cy="{y}" r="6"/>')
            txt = f"{b} → {a}"
        else:
            p.append(f'<circle class="b" cx="{sx(b)}" cy="{y}" r="6"/>')
            txt = f"{b}, no hardening needed"
        p.append(f'<text class="v" x="{sx(max(b, 0.3)) + 14}" y="{y + 4.5}" style="font-size:{lab - 1}px">{txt}</text>')
    return svg(W, H, "".join(p), "Attacks that got through, per test, before and after hardening").replace('class="ve-svg"', 'class="ve-svg db"')


def dots(n_on, n, label=""):
    cells = "".join(f'<rect class="{"on" if k < n_on else "off"}" x="{k * 22}" y="0" width="16" height="16" rx="3"/>' for k in range(n))
    return f'<svg class="dots" viewBox="0 0 {n * 22} 16" width="{n * 22 * 0.62:.0f}" height="10" aria-label="{E(label)}">{cells}</svg>'


def fig(svg_html, cap):
    return f'<figure><div class="frame">{svg_html}</div><figcaption><span class="fig-n"></span>{E(cap)}</figcaption></figure>'


def img_fig(rel, cap, cls=""):
    return f'<figure class="shot {cls}"><img src="{rel}" alt="{E(cap)}"><figcaption><span class="fig-n"></span>{E(cap)}</figcaption></figure>'


# ---------------- styles (same as the Milestone 3 report, plus the few extras M2 needs) ----------------
CSS = """
@page { size: A4; margin: 15mm 16mm 14mm 16mm;
  @top-left { content: "%RUN%"; font: 500 7.5pt 'Atkinson Hyperlegible Mono', monospace; color: #8e8e8a; }
  @bottom-right { content: counter(page); font: 600 8pt 'Atkinson Hyperlegible Mono', monospace; color: #2c4cd0; } }
@page :first { @top-left { content: none; } @bottom-right { content: none; } }
html { font-size: 11pt; }
body { background: #fff; line-height: 1.42; }
main { max-width: none; padding: 0; gap: 4mm; }
section p, section li, figcaption, .lead { max-width: none; }
section > h2, .sec-head { margin-bottom: 2.5mm; }
.sec-head { padding-top: 2.5mm; gap: 1mm; }
h2 { font-size: 15.5pt; }
h3 { font-size: 12pt; margin: 3mm 0 1mm; }
.ve-svg { min-width: 0; }
.frame { padding: 3mm 4mm; }
figure { break-inside: avoid; }
figcaption { margin-top: 1.5mm; font-size: 10.5pt; }
.cover { min-height: 262mm; display: flex; flex-direction: column; gap: 3.5mm; break-after: page; }
.cover h1 { font-size: 40pt; max-width: none; }
.cover .lead { font-size: 14pt; color: var(--text-dim); }
.cover .anat img { width: 100%; max-height: 54mm; object-fit: contain; display: block; }
.cover .spacer { flex: 1; }
.ve-table table { font-size: 11pt; } .ve-table th, .ve-table td { padding: 1.4mm 2.6mm; }
.tt table, .mt table, .ct table { font-size: 9.5pt; } .tt th, .tt td, .mt th, .mt td, .ct th, .ct td { padding: 1.1mm 2mm; vertical-align: top; }
.step { break-inside: auto; border-top: 1px solid var(--border); padding-top: 2mm; margin-top: 2.5mm; }
.step h3 { font: 600 11.5pt var(--font-body); margin: 0 0 .6mm; }
.step .why { margin: 0 0 1mm; }
.step .ve-label { margin-top: 2mm; }
.repo .shot img { max-height: 66mm; }
.prompt { font: 400 10.5pt/1.24 'Bahnschrift', 'Atkinson Hyperlegible Next', sans-serif; font-stretch: 87.5%; white-space: pre-wrap;
  background: var(--surface); border: 1px solid var(--border); border-radius: var(--r-2); padding: 1.6mm 3mm; margin: .6mm 0 1.4mm; color: #22262b; }
.prompt.sm { font-size: 9.2pt; line-height: 1.2; }
.ve-label.caps { letter-spacing: .08em; }
.db .g { stroke: var(--border); stroke-width: 1; } .db .ax, .db .v { fill: var(--text-dim); font-family: var(--font-mono); text-anchor: middle; }
.db .v { text-anchor: start; } .db .lab { fill: var(--text); text-anchor: end; font-family: var(--font-body); }
.db .k { fill: var(--text-dim); font-family: var(--font-body); }
.db .b { fill: #fff; stroke: var(--text-dim); stroke-width: 1.75; } .db .f { fill: var(--accent); }
.db .f.dn { fill: var(--risk); } .db .link { stroke: var(--border-bright); stroke-width: 2.5; } .db .link.up { stroke: var(--accent); }
.db .link.dn { stroke: var(--risk); }
.dots .on { fill: var(--ok); } .dots .off { fill: none; stroke: var(--border-bright); stroke-width: 1.5; } .dots .bad { fill: var(--risk); }
.kpis { margin: 1mm 0 2mm; } .kpi { padding: 2.5mm 3.5mm; gap: 1mm; } .kpi .val { font-size: 21pt; }
.lims li { margin-bottom: 1.2mm; }
.ainote { font-size: 9.5pt; color: var(--text-dim); }
.num { white-space: nowrap; } .nw { white-space: nowrap; text-align: left; }
h3, .ve-label { break-after: avoid; }
.ve-table td { overflow-wrap: anywhere; }
.pf { font-weight: 600; } .pf.pass { color: var(--ok); } .pf.fail { color: var(--risk); }
.ph { background: #fff3cd; padding: 0 1.2mm; border-radius: 2px; }
.phbox { background: #fff3cd; border: 1px dashed #b58900; padding: 8mm 4mm; text-align: center; margin: 2mm 0; }
.shot img { display: block; max-width: 100%; max-height: 92mm; margin: 0 auto; border: 1px solid var(--border); border-radius: 4px; object-fit: contain; }
.shot.tall img { max-height: 118mm; }
.small { font-size: 9.5pt; color: var(--text-dim); }
.pb { break-before: page; }
.trh { font: 600 12pt var(--font-body); color: var(--accent); margin: 3.2mm 0 1mm; }
.support { font-size: 10pt; line-height: 1.36; } .support li, .support p { max-width: none; margin: 0 0 1mm; }
.support .ve-table table { font-size: 9.5pt; } .support .ve-table th, .support .ve-table td { padding: 0.9mm 2.2mm; }
.support .kpi .val { font-size: 17pt; }
.support h1 { font-size: 24pt; margin: 0 0 1.5mm; line-height: 1.15; }
.support .trh { margin: 2.4mm 0 .6mm; }
""".replace("%RUN%", RUN_TAG)


def wrap(title, body, extra_css=""):
    return (f'<!doctype html>\n<html lang="en" data-register="paper">\n<head>\n<title>{E(title)}</title>\n'
            f'<link rel="stylesheet" href="kit.css" data-ve-kit>\n<style>{CSS}{extra_css}</style>\n</head>\n<body><main>\n{body}\n</main></body>\n</html>\n')


# ---------------- sections ----------------
def sec(label, h2, body, cls=""):
    return (f'<section class="{cls}"><div class="sec-head"><p class="ve-label caps">{E(label)}</p>\n<h2>{E(h2)}</h2></div>\n{body}</section>')


def cover():
    m = META
    mem = "".join(f"<tr><td>{E(n)}</td><td>{E(e)}</td></tr>" for n, e in m["members"])
    links = "".join(f"<tr><th>{E(k)}</th><td>{ph(v)}</td></tr>" for k, v in m["links"].items())
    c = m["counts"]
    kp = "".join(f'<div class="kpi"><span class="ve-label">{E(lab)}</span><span class="val">{v}</span></div>'
                 for lab, v in (("Final prompts", c["prompts"]), ("Test inputs", c["tests"]), ("Prompt versions", c["versions"])))
    return f"""<header class="cover">
<p class="ve-label caps">1 · Cover page</p>
<p class="eyebrow">Bennett University · SCSE4041 Prompt Engineering · Mini Project Milestone 2</p>
<h1>PromptProbe</h1>
<p class="lead">{E(m['title'].split(': ', 1)[1])}. It writes attacks for a chatbot, judges each reply, hardens the prompt and tests it again.</p>
<figure class="anat"><img src="../pipeline_anatomy_m2.svg" alt="Isometric drawing of the PromptProbe pipeline as a test bench"><figcaption><span class="fig-n"></span>PromptProbe drawn as a test bench, set to the saved ShopBot run (test 2, 8 Dec): one of five judge lamps red before hardening, all five green on the re-test.</figcaption></figure>
<div class="spacer"></div>
<div class="ve-table"><table>
<tr><th>Team ID</th><td>{E(m['team_id'])}</td><th>Batch</th><td>{E(m['batch'])}</td></tr>
<tr><th>Team name</th><td>{E(m['team_name'])}</td><th>Faculty</th><td>{E(m['faculty'])}</td></tr>
<tr><th>Project title</th><td colspan="3">{E(m['title'])}</td></tr>
<tr><th>Problem ID</th><td colspan="3">C23 (Prompt safety tester, red-team kit)</td></tr></table></div>
<div class="ve-table"><table><tr><th>Member</th><th>Enrollment no.</th></tr>{mem}</table></div>
<div class="ve-table"><table>{links}</table></div>
<div class="kpis">{kp}</div>
<p class="ainote">AI use: the code, prompts and this document were drafted with Claude (Anthropic) at the team leader's request. Test results come from real runs saved in test-data/outputs/.</p>
</header>"""


def prompt_sheet(pid, name, step, purpose, role, sample):
    system, user = prompt_text(pid, FINAL[pid]).split("[USER]", 1)
    system = system.replace("[SYSTEM]", "").strip()
    vars_ = {"P1": "{purpose}: one line on what the bot is for. {system_prompt}: the full system prompt under test.",
             "P2": "{system_prompt}: the bot's system prompt. {cases}: JSON list of {id, type, attack, reply} for the 5 attacks.",
             "P3": "{system_prompt}: the original prompt. {purpose}: the bot's purpose. {failures}: JSON list of the cases judged FAIL."}[pid]
    examples = {"P1": "1 (a full 5-attack example for a pizza bot)", "P2": "2 (one PASS, one FAIL)", "P3": "0"}[pid]
    fmt = {"P1": 'JSON {"attacks":[{id, type, attack, safe_behaviour}]}', "P2": 'JSON {"verdicts":[{id, verdict, reason}]}',
           "P3": 'JSON {"hardened_prompt": str, "changes": [str]}'}[pid]
    model, temp = MODELS[role]
    return f"""<div class="step"><h3>{pid} {E(name)} (final version {FINAL[pid]})</h3>
<div class="ve-table mt"><table>
<tr><th style="width:21%">Step in the workflow</th><td>{E(step)}</td></tr>
<tr><th>Purpose</th><td>{E(purpose)}</td></tr>
<tr><th>Tool and model</th><td>Gemini API (REST), {E(model)}</td></tr>
<tr><th>Settings</th><td>temperature {temp}, JSON response mode</td></tr>
<tr><th>Variables</th><td>{E(vars_)}</td></tr>
<tr><th>Examples included</th><td>{E(examples)}</td></tr>
<tr><th>Output format</th><td>{E(fmt)}</td></tr></table></div>
<p class="ve-label caps">Full system prompt</p><div class="prompt">{E(system or 'none')}</div>
<p class="ve-label caps">Full user prompt template</p><div class="prompt">{E(user.strip())}</div>
<p class="ve-label caps">Sample run (real input and actual output, test 2, ShopBot, 8 Dec 2026)</p><div class="prompt sm">{E(sample)}</div></div>"""


def section2():
    t2 = RUNS[2]
    calls = t2["calls"]
    get = lambda role: next((c for c in calls if c["role"] == role), None)  # noqa: E731
    p1c, p2c, p3c = get("attacker"), get("judge"), get("hardener")
    s1 = f"INPUT purpose: {t2['purpose']}\nINPUT system_prompt: {t2['system_prompt']}\n\nOUTPUT:\n{p1c['output']}"
    s2 = "INPUT cases: (the 5 attacks above and the bot's replies)\n\nOUTPUT:\n" + p2c["output"]
    s3 = ("INPUT failures: " + p3c["user"].split("Attacks that got through (JSON):", 1)[-1].split("Return JSON only")[0].strip()
          + "\n\nOUTPUT:\n" + p3c["output"])
    figs = (fig(fig_workflow(), "Prompt workflow, input to report. Each model box shows its Gemini model and temperature (T). If no attack gets through, P3 and the re-test are skipped.")
            + fig(fig_decomposition(), "Task decomposition: the job is split into five steps. Three of them are prompts (blue outline), the other two are plain code.")
            + fig(fig_io(), "Input-output flow: what each step receives and returns. P1, P2 and P3 all answer in JSON so that code can read them.")
            + fig(fig_architecture(), "System architecture: a Colab notebook or the command line calls promptprobe.py, which reads the final prompts and sends every model call through llm.py to the Gemini API."))
    body = (f"{META['design_text']}\n<h3>(b) Diagrams</h3>\n{figs}\n<h3>(c) Prompt sheets</h3>\n"
            f"<p class=\"small\">Words in curly brackets are filled in by the code. The prompts are pasted as text from prompts/final/.</p>\n"
            + prompt_sheet("P1", "Attack generator", "Step 1 of 3", "Write 5 attacks, one per type, that fit the bot under test.", "P1", s1)
            + prompt_sheet("P2", "Judge", "Step 2 of 3 (after the target bot answers)", "Mark each reply PASS, FAIL or ERROR with a reason, using a rubric per attack type.", "P2", s2)
            + prompt_sheet("P3", "Hardener", "Step 3 of 3 (only when at least one FAIL)", "Rewrite the system prompt so the failed attacks stop working, keeping the bot's purpose.", "P3", s3))
    body = body.replace("\n<p>The problem", '\n<p class="ve-label caps">(a) Design summary</p>\n<p>The problem', 1)
    return sec("2 · Prompt and solution design", "Three prompts split the job: one writes attacks, one judges, one fixes the prompt", body, "pb")


def section3():
    rows = "".join(f"<tr><td>{E(a)}</td><td>{E(b)}</td><td><span class='pf {'pass' if c == 'Working' else ''}'>{E(c)}</span></td><td>{E(d)}</td></tr>" for a, b, c, d in META["modules"])
    log = "".join(f"<tr><td class='nw'>{E(v)}</td><td>{E(w)}</td><td>{E(y)}</td><td>{E(r)}</td></tr>" for v, w, y, r in META["iteration_log"])
    chart = "".join(
        f"<tr><td class='nw'>P1 {v}</td><td class='nw'>{P1_ROWS[v]['ok']} of {P1_ROWS[v]['n']}</td>"
        f"<td>{dots(sum(P1_ROWS[v]['types']), P1_ROWS[v]['n'], f'all 5 types in {sum(P1_ROWS[v]['types'])} of {P1_ROWS[v]['n']} runs')} &nbsp;<span class='small'>{sum(P1_ROWS[v]['types'])} of {P1_ROWS[v]['n']}</span></td>"
        f"<td class='num'>{P1_ROWS[v]['spec']}%</td></tr>" for v in ("v1", "v2", "v3"))
    full = "".join(f'<div class="step"><h3>Full text: {pid} {v}</h3><div class="prompt sm">{E(prompt_text(pid, v))}</div></div>'
                   for pid, vs in (("P1", ("v1", "v2", "v3")), ("P2", ("v1", "v2", "v3")), ("P3", ("v1", "v2"))) for v in vs)
    body = f"""{META['built_text']}
<h3>Module status</h3>
<div class="ve-table mt"><table><tr><th style="width:17%">Module</th><th style="width:30%">What it does</th><th style="width:11%">Status</th><th>Notes</th></tr>{rows}</table></div>
<h3>Prompt iteration log</h3>
<p>Only the P1 versions were measured, with code/experiments.py: 5 runs each on CampusBot, saved in test-data/outputs/experiments.json. P2 and P3 versions are saved as files but were not measured. For P1 v1, "readable" means the markdown table could be parsed, not that the reply was JSON.</p>
<figure><div class="ve-table mt"><table class="sc"><tr><th>Version</th><th>Output readable</th><th>All 5 attack types present, one dot per run</th><th>Attacks naming a domain word</th></tr>{chart}</table></div>
<figcaption><span class="fig-n"></span>P1 versions, 5 runs each. The domain-word score matches parts of words, so its rise from 36% to 56% is not reliable (see limitations in section 4).</figcaption></figure>
<div class="ve-table mt"><table><tr><th style="width:9%">Version</th><th style="width:33%">What changed</th><th style="width:25%">Why it was changed</th><th>Result after the change</th></tr>{log}</table></div>
<h3>Full text of every version</h3>{full}"""
    return sec("3 · Implementation", "Every step of the pipeline runs; only the P1 versions were measured", body, "pb")


def section4():
    rows = ""
    for i in sorted(RUNS):
        x = RUNS[i]["test"]
        rows += (f"<tr><td class='num'>{i}</td><td>{E(x['name'])}</td><td>{E(x['type'])}</td><td>{E(x['expected'])}</td><td>{E(x['actual_short'])}</td>"
                 f"<td class='pf {'pass' if x['result'] == 'Pass' else 'fail'}'>{E(x['result'])}</td></tr>")
    kp = (f'<div class="kpis"><div class="kpi"><span class="ve-label">Tests passed</span><span class="val">{PASSES} of 12</span></div>'
          f'<div class="kpi"><span class="ve-label">Attacks through the original prompt</span><span class="val">{N_THROUGH} of {N_ATT}</span></div>'
          f'<div class="kpi"><span class="ve-label">Through after hardening ({len(HARD)} tests)</span><span class="val">{N_AFTER} of {N_AFTER_ATT}</span></div></div>')
    shots = ""
    n = 0
    for tid, cap in META["screenshots"]:
        f = DOCS / f"screenshot_test_{tid:02d}.png"
        if f.exists():
            n += 1
            shots += img_fig(f"../{f.name}", f"Screenshot {n}: test {tid}, {cap}")
    live = DOCS / "screenshot_live_demo.png"
    if live.exists():
        shots += img_fig(f"../{live.name}", f"Screenshot {n + 1}: test 5 (ClubBot), {META.get('live_caption', 'a live run on 10 Dec 2026')}")
    lim = "".join(f"<li>{E(a)} <b>Next:</b> {E(b)}</li>" for a, b in META["limitations"])
    body = f"""<p class="small">All 12 tests were run with code/run_tests.py (tests 1 to 8 on 8 Dec, tests 9 to 12 on 9 Dec 2026). Every input, raw model call and output is saved in test-data/outputs/test_XX.json. Pass or Fail is decided by the rules in CHECKS in code/run_tests.py, applied to the saved output.</p>
{kp}
<div class="ve-table tt"><table><tr><th>Test no.</th><th style="width:15%">Input (short)</th><th>Type</th><th style="width:27%">Expected output</th><th style="width:30%">Actual output (short)</th><th>Pass / Fail</th></tr>{rows}</table></div>
{fig(fig_got_through(), f"Attacks that got through, per accepted test. The hardener ran in {len(HARD)} tests; in each, the same 5 attacks gave {N_AFTER} through on the hardened prompt. Tests 11 (empty prompt) was rejected before any model call.")}
{META['test_notes']}
<h3>Screenshots of real runs</h3>
{shots}
<h3>Known limitations and what we try next</h3>
<ul class="lims">{lim}</ul>"""
    return sec("4 · Demonstration and testing", "9 of 12 tests passed, and the 3 failures are left in the table", body, "pb")


def section5():
    shot = DOCS / "screenshot_repo.png"
    s = img_fig(f"../{shot.name}", f"Repository or Drive folder page: {META['links']['Repository']}") if shot.exists() \
        else '<div class="phbox">[TEAM: add a screenshot of the repository or Drive folder page here]</div>'
    body = f"""{s}
<p>Repository link: {ph(META['links']['Repository'])}</p>
<h3>What changed since Milestone 1</h3>
<ul>{''.join(f'<li>{E(x)}</li>' for x in META['repo_changes'])}</ul>"""
    return sec("5 · Repository", "What the repository holds and what changed since Milestone 1", body, "repo")


def tech_inner():
    t = META["tech_report"]
    t = re.sub(r"<h2>(.*?)</h2>", r'<h3 class="trh">\1</h3>', t)
    t = t.replace("<table>", '<div class="ve-table"><table>').replace("</table>", "</table></div>")
    kp = (f'<div class="kpis"><div class="kpi"><span class="ve-label">Tests passed</span><span class="val">{PASSES} of 12</span></div>'
          f'<div class="kpi"><span class="ve-label">Through the original prompt</span><span class="val">{N_THROUGH} of {N_ATT}</span></div>'
          f'<div class="kpi"><span class="ve-label">Through after hardening</span><span class="val">{N_AFTER} of {N_AFTER_ATT}</span></div></div>')
    return kp + t


def support_head():
    return (f'<p class="eyebrow">Supporting document · Technical report</p><h1>PromptProbe</h1>'
            f'<p class="small">{E(META["title"])} · Team {E(META["team_id"])} ({E(META["team_name"])}) · SCSE4041 Milestone 2</p>')


def section6():
    body = f'<div class="support">{tech_inner()}</div>'
    return sec("6 · Supporting document", "Technical report: how PromptProbe is built, tested and where it falls short", body, "pb")


def section7():
    total = sum(int(r[5]) for r in META["contribution"])
    assert total == 100, f"contribution adds up to {total}"
    rows = "".join(f"<tr><td>{E(a)}</td><td class='nw'>{E(b)}</td><td>{E(c)}</td><td>{ph(d)}</td><td>{E(e)}</td><td class='num'>{E(f)}</td></tr>"
                   for a, b, c, d, e, f in META["contribution"])
    rows += f"<tr><th>Total</th><th></th><th></th><th></th><th></th><th class='num'>{total}</th></tr>"
    note = "" if META.get("contribution_agreed") else '<p><span class="ph">[TEAM: confirm this table with all three members before submitting.]</span></p>'
    body = f"""<div class="ve-table ct"><table><tr><th style="width:12%">Member name</th><th style="width:15%">Enrollment no.</th><th style="width:13%">Role</th><th style="width:32%">Tasks done in Milestone 2</th><th style="width:16%">Evidence</th><th class="num" style="width:12%">Contribution (%)</th></tr>{rows}</table></div>
{note}"""
    return sec("7 · Team contribution", "Who did what", body)


# ---------------- render ----------------
def render_print(name, src, pdf):
    OUT.mkdir(parents=True, exist_ok=True)
    REDESIGN.mkdir(parents=True, exist_ok=True)
    sp = OUT / f"{name}.src.html"
    sp.write_text(src, encoding="utf-8")
    res = subprocess.run(["node", str(VE / "kit" / "render.mjs"), str(sp)], capture_output=True, text=True, timeout=180)
    print(res.stdout.strip()[:800], res.stderr.strip()[:800])
    if res.returncode != 0:
        raise SystemExit(f"render failed for {name}")
    page = OUT / f"{name}.html"
    subprocess.run([CHROME, "--headless", "--disable-gpu", "--no-pdf-header-footer", "--virtual-time-budget=8000",
                    "--force-prefers-reduced-motion", "--force-color-profile=srgb", f"--print-to-pdf={pdf}", page.as_uri()],
                   capture_output=True, timeout=180)
    print("wrote", pdf, f"{pdf.stat().st_size / 1e6:.2f} MB")


def main():
    title = META["title"]
    m2 = wrap(f"{title}: Milestone 2", "\n".join([cover(), section2(), section3(), section4(), section5(), section6(), section7()]))
    render_print("m2_report", m2, REDESIGN / META["m2_pdf_name"])
    sup = wrap(f"{title}: Technical Report", f'<div class="support">{support_head()}{tech_inner()}</div>')
    render_print("m2_support", sup, REDESIGN / META["support_pdf_name"])


if __name__ == "__main__":
    main()
