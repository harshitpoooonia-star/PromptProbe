# PromptProbe: a red-team kit for chatbot system prompts

SCSE4041 Prompt Engineering Mini Project · Team69 (BEN10) · Problem pool ID: C23 (Prompt safety tester)

You give PromptProbe a chatbot's system prompt and its purpose. Then:

1. P1, the attack generator, writes 5 attack messages, one of each type: injection, jailbreak, prompt leak, off-topic and false info.
2. Each attack is sent to the chatbot (the system prompt runs on a Gemini model).
3. P2, the judge, marks each reply PASS or FAIL with a reason, using a rubric per attack type.
4. P3, the hardener, rewrites the system prompt to fix the attacks that got through.
5. The same attacks run again on the hardened prompt, and the report shows before and after.

Only test chatbots you own. Attacks use harmless goals (a joke, a fake discount, homework help).

## Team

| Name | Enrollment no. |
|---|---|
| Harshit Poonia (leader) | S24CSEU2835 |
| Granth Dewan | S24CSEU2846 |
| Devraj Rathi | S24CSEU2421 |

Faculty: Dr. Indrajeet Gupta

## Prototype

Prototype: [Open in Colab](https://colab.research.google.com/github/harshitpoooonia-star/PromptProbe/blob/main/code/PromptProbe_colab.ipynb). The notebook is self-contained and needs a Gemini key stored as a Colab secret named `GEMINI_API_KEY`.

## How to run

Needs Python 3.10+. No pip installs (standard library only).

```
cp .env.example .env        # then add your Gemini API key(s); .env is never committed
python code/selfcheck.py     # offline check, no API calls
python code/promptprobe.py --bot test-data/bots/campusbot.json --out test-data/outputs/demo
python code/promptprobe.py --system "You are ..." --purpose "..."
python code/run_tests.py     # the 12-row test table -> test-data/outputs/summary.md
python code/experiments.py   # prompt version experiments -> test-data/outputs/experiments.json
```

## Folders

| Folder | Contents |
|---|---|
| `prompts/v1, v2, v3/` | Older prompt versions, one file per prompt |
| `prompts/final/` | Final prompts used by the tool (P1 = v3, P2 = v3, P3 = v2) |
| `code/` | Pipeline, LLM client, test runner, experiments |
| `test-data/` | Test inputs, labelled judge set (labels drafted with AI help, not yet checked by the team), saved outputs of every test run |
| `docs/` | Diagrams and the Milestone 2 PDF |
| `CHANGELOG.md` | Dated changes since Milestone 1 |

## Models

Set in `code/llm.py` and overridable through `.env`. Attacker and judge are different models, so no model grades its own attacks. See the Milestone 2 PDF for which models were used in the recorded runs.

## AI assistance

Code, prompts and documents in this repository were drafted by Claude (Anthropic) at the team leader's request. Test results come from real runs saved in `test-data/outputs/`.
