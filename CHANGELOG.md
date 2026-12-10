# Changelog

Changes since Milestone 1 (submitted 11 Oct 2026: problem C23, baseline attack prompt, plan of Gemini attacker + Claude judge + local Llama target + Streamlit).

## 2026-12-08

- Built the full pipeline in `code/promptprobe.py`: input check, P1 attack generator, target run, P2 judge, P3 hardener, re-test, markdown report.
- LLM client in `code/llm.py` using only the Python standard library (Gemini REST API; optional Claude judge). Keys read from `.env`, which is git-ignored. Supports several API keys with round-robin.
- Prompt versions saved: P1 v1 (the Milestone 1 baseline), v2, v3; P2 v1, v2, v3; P3 v1, v2. Final prompts in `prompts/final/`.
- Test set of 12 inputs (6 normal, 4 edge, 2 invalid) in `test-data/tests.json`, runner in `code/run_tests.py`.
- Judge set of 12 labelled replies in `test-data/judge_gold.json`, meant for measuring judge accuracy. The labels were drafted with AI help and still need a team check; no judge accuracy figure has been measured yet.
- Version experiments in `code/experiments.py`. Only the P1 results are saved in `test-data/outputs/experiments.json`; the P2 and P3 parts have not been run.
- Changed from Milestone 1: the target bot runs on a Gemini Flash-Lite model instead of a local Llama model on Ollama (Ollama not installed on the team laptop); judge is a Gemini model by default because no Claude API key was available (Claude judge still supported); prototype is a Colab notebook instead of a Streamlit app.

## 2026-12-09

- Tests 9 to 12 were run, so outputs for all 12 tests are now saved in `test-data/outputs/`. Result: 9 pass, 3 fail (tests 1, 4 and 12).
- Wording fixes in the README, notebook, judge set note and Milestone 2 builder so they only claim what the saved outputs show.
- Devraj Rathi added as a team member.

## 2026-12-10

- Reworded the Milestone 2 and 3 report text, README and notebook intro in plainer language. No numbers or results changed.
