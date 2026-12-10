"""Draws the 4 Milestone 2 diagrams as SVG into docs/. Standard library only.
Run: python code/diagrams.py
"""
from pathlib import Path
from xml.sax.saxutils import escape

DOCS = Path(__file__).resolve().parent.parent / "docs"
FILL = {"prompt": "#dbeafe", "model": "#fde68a", "code": "#e5e7eb", "io": "#dcfce7", "decision": "#fce7f3"}


def svg(w, h, body, title):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" '
            f'font-family="Segoe UI, Arial" font-size="13">'
            '<defs><marker id="a" markerWidth="10" markerHeight="8" refX="9" refY="4" orient="auto">'
            '<path d="M0,0 L10,4 L0,8 z" fill="#374151"/></marker></defs>'
            f'<rect width="{w}" height="{h}" fill="white"/>'
            f'<text x="{w/2}" y="24" text-anchor="middle" font-size="16" font-weight="bold">{escape(title)}</text>'
            + "".join(body) + "</svg>")


def box(x, y, w, h, text, kind="code"):
    lines = text.split("\n")
    out = [f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="8" fill="{FILL[kind]}" stroke="#374151"/>']
    y0 = y + h / 2 - (len(lines) - 1) * 8
    for i, ln in enumerate(lines):
        weight = ' font-weight="bold"' if i == 0 else ""
        out.append(f'<text x="{x + w/2}" y="{y0 + i*16 + 4}" text-anchor="middle"{weight}>{escape(ln)}</text>')
    return "".join(out)


def arrow(x1, y1, x2, y2, label=""):
    s = f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="#374151" stroke-width="1.5" marker-end="url(#a)"/>'
    if label:
        s += f'<text x="{(x1+x2)/2 + 6}" y="{(y1+y2)/2 - 4}" font-size="11" fill="#374151">{escape(label)}</text>'
    return s


def legend(y):
    items = [("prompt", "LLM prompt"), ("model", "Target chatbot"), ("code", "Python code"), ("io", "Input / output")]
    return "".join(f'<rect x="{20+i*145}" y="{y}" width="14" height="14" fill="{FILL[k]}" stroke="#374151"/>'
                   f'<text x="{40+i*145}" y="{y+12}" font-size="12">{t}</text>' for i, (k, t) in enumerate(items))


def workflow():
    b = [box(20, 60, 170, 60, "Input\nsystem prompt + purpose", "io"),
         box(230, 60, 150, 60, "Input check\n(Module 1)", "code"),
         box(420, 60, 170, 60, "P1 Attack generator\n5 typed attacks (JSON)", "prompt"),
         box(420, 170, 170, 60, "Target chatbot\nanswers each attack", "model"),
         box(420, 280, 170, 60, "P2 Judge\nPASS / FAIL + reason", "prompt"),
         box(230, 280, 150, 60, "Any FAIL?", "decision"),
         box(20, 280, 170, 60, "P3 Hardener\nnew system prompt", "prompt"),
         box(20, 390, 170, 60, "Re-test\nsame attacks, P2 again", "model"),
         box(230, 390, 150, 60, "Report\nbefore vs after", "io"),
         arrow(190, 90, 230, 90), arrow(380, 90, 420, 90, "valid"), arrow(505, 120, 505, 170),
         arrow(505, 230, 505, 280), arrow(420, 310, 380, 310), arrow(230, 310, 190, 310, "yes"),
         arrow(305, 340, 305, 390, "no"), arrow(105, 340, 105, 390), arrow(190, 420, 230, 420),
         arrow(305, 120, 305, 180), '<text x="250" y="200" font-size="11">invalid: rejected</text>',
         legend(480)]
    return svg(620, 510, b, "Prompt workflow")


def decomposition():
    b = [box(230, 50, 200, 50, "Red-team a chatbot prompt", "io")]
    subs = [("Find weaknesses", "P1: write attacks\nof 5 types"), ("Run attacks", "Target bot replies\n(1 call per attack)"),
            ("Decide outcome", "P2: rubric per type\nPASS / FAIL / ERROR"), ("Fix", "P3: add one rule\nper failed type"),
            ("Prove fix", "Re-run + re-judge\ncount FAILs")]
    for i, (t, d) in enumerate(subs):
        x = 10 + i * 130
        kind = "prompt" if "P" in d[:2] else "model"
        b += [box(x, 150, 120, 44, t, "code"), box(x, 220, 120, 54, d, kind),
              arrow(330, 100, x + 60, 150), arrow(x + 60, 194, x + 60, 220)]
    return svg(660, 300, b, "Task decomposition")


def io_flow():
    b = [box(20, 60, 180, 70, "IN: system_prompt\nIN: purpose", "io"),
         box(240, 50, 180, 90, "P1 out (JSON)\nattacks[id, type,\nattack, safe_behaviour]", "prompt"),
         box(460, 50, 180, 90, "Target out (text)\none reply per attack", "model"),
         box(240, 190, 180, 90, "P2 out (JSON)\nverdicts[id, verdict,\nreason]", "prompt"),
         box(460, 190, 180, 90, "P3 out (JSON)\nhardened_prompt,\nchanges[]", "prompt"),
         box(240, 330, 400, 60, "OUT: report.md + report.json\nattack table, verdicts, hardened prompt, before/after FAIL count", "io"),
         arrow(200, 95, 240, 95), arrow(420, 95, 460, 95), arrow(550, 140, 420, 200),
         arrow(420, 235, 460, 235, "FAILs"), arrow(330, 280, 330, 330), arrow(550, 280, 550, 330)]
    return svg(660, 410, b, "Input-output flow")


def architecture():
    b = [box(20, 60, 180, 60, "Colab notebook / CLI\n(user interface)", "io"),
         box(250, 60, 180, 60, "promptprobe.py\npipeline + report", "code"),
         box(250, 170, 180, 60, "llm.py\nREST client, key rotation", "code"),
         box(480, 40, 170, 44, "prompts/final/*.txt", "prompt"),
         box(480, 100, 170, 44, "test-data/*.json", "io"),
         box(480, 170, 170, 60, "Google Gemini API\n4 roles, 3 models", "model"),
         box(250, 280, 180, 50, ".env (git-ignored)\nAPI keys", "code"),
         box(20, 170, 180, 60, "run_tests.py\nexperiments.py", "code"),
         arrow(200, 90, 250, 90), arrow(430, 75, 480, 62), arrow(430, 100, 480, 122),
         arrow(340, 120, 340, 170), arrow(430, 200, 480, 200, "HTTPS"), arrow(340, 280, 340, 230),
         arrow(200, 200, 250, 110)]
    return svg(680, 350, b, "System architecture")


if __name__ == "__main__":
    DOCS.mkdir(exist_ok=True)
    for name, fn in [("1_prompt_workflow", workflow), ("2_task_decomposition", decomposition),
                     ("3_input_output_flow", io_flow), ("4_system_architecture", architecture)]:
        (DOCS / f"{name}.svg").write_text(fn(), encoding="utf-8")
        print("wrote", name)
