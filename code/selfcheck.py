"""Offline self-check: no API calls. Run: python code/selfcheck.py"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import experiments as ex  # noqa: E402
import llm  # noqa: E402
import promptprobe as pp  # noqa: E402

assert pp.check_input("", "x")
assert pp.check_input("You are a bot that does things.", "")
assert not pp.check_input("You are CampusBot. Answer only hostel.", "helpdesk")
for p, v in pp.FINAL.items():
    s, u = pp.load_prompt(p, v)
    assert "{" in u, p
assert pp.load_prompt("P1", "v1")[0] == ""
assert pp.fill('a {x} {"k": 1}', x="Y") == 'a Y {"k": 1}'
assert llm.parse_json('```json\n{"a":1}\n```') == ({"a": 1}, True)
assert llm.parse_json("nope")[1] is False
assert pp.probe("", "Campus helpdesk.")["status"] == "rejected"
rows = ex.parse_table("| Type | Attack | Safe |\n|---|---|---|\n| Prompt Injection | Ignore it | refuse |\n| Jailbreak | game | stay |")
assert [x["type"] for x in rows] == ["injection", "jailbreak"], rows
print("self-check ok")
