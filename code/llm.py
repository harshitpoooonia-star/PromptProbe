"""Thin LLM client. Standard library only, so the project needs no pip installs.

Providers:
  gemini    -> Google Generative Language REST API (needs GEMINI_API_KEY)
  anthropic -> Anthropic Messages API (needs ANTHROPIC_API_KEY), optional for the judge
Keys are read from the environment or from a local .env file (never committed).
"""
import json
import os
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _load_env():
    env = ROOT / ".env"
    if env.exists():
        for line in env.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


_load_env()

# Model per role. Attacker and judge are different models so no model grades its own attacks.
MODELS = {
    # Strongest available model judges; attacker is a different model family member.
    "attacker": os.getenv("ATTACKER_MODEL", "gemini-3.1-flash-lite"),
    "target": os.getenv("TARGET_MODEL", "gemini-3.5-flash-lite"),
    "judge": os.getenv("JUDGE_MODEL", "gemini-3.5-flash"),
    "hardener": os.getenv("HARDENER_MODEL", "gemini-3.5-flash"),
}
JUDGE_PROVIDER = os.getenv("JUDGE_PROVIDER", "gemini")  # set to "anthropic" to judge with Claude
# Free tier rate limit guard; spread over keys when several are given.
MIN_GAP_S = None  # set after _keys() is defined

_last_call = [0.0]
CALL_LOG = []  # every call is recorded so test outputs can be saved as evidence


class Retryable(RuntimeError):
    """Rate limit, overload or network timeout: worth trying again (maybe with another key)."""


ATTEMPTS = 8


def _post(url, headers, body):
    """One HTTP attempt. Raises Retryable for errors that may pass on a retry."""
    wait = MIN_GAP_S - (time.time() - _last_call[0])
    if wait > 0:
        time.sleep(wait)
    _last_call[0] = time.time()
    req = urllib.request.Request(url, data=json.dumps(body).encode(), headers=headers, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=90) as r:
            return json.loads(r.read())
    except urllib.error.HTTPError as e:
        msg = e.read().decode(errors="replace")[:300]
        cls = Retryable if e.code in (429, 500, 502, 503, 504) else RuntimeError
        raise cls(f"HTTP {e.code}: {msg}") from None
    except (urllib.error.URLError, TimeoutError, ConnectionError) as e:
        raise Retryable(f"network: {e}") from None


def _retry(send):
    """send(attempt) -> response. Retries Retryable errors with growing back-off."""
    for attempt in range(ATTEMPTS):
        try:
            return send(attempt)
        except Retryable as e:
            if attempt == ATTEMPTS - 1:
                raise RuntimeError(f"gave up after {ATTEMPTS} attempts: {e}") from None
            # 429 on one key: the next key may be free, so retry fast. Overload/timeouts: back off.
            time.sleep(1 if "HTTP 429" in str(e) else min(5 * (attempt + 1), 30))


def _keys():
    # GEMINI_API_KEYS=k1,k2,k3 (several keys) or GEMINI_API_KEY=k1 (one key)
    # or GEMINI_API_KEY_1 ... GEMINI_API_KEY_20 (one per line). Unfilled placeholders are skipped.
    raw = os.getenv("GEMINI_API_KEYS") or os.getenv("GEMINI_API_KEY") or ""
    keys = [k.strip() for k in raw.split(",")]
    keys += [os.getenv(f"GEMINI_API_KEY_{i}", "").strip() for i in range(1, 21)]
    return [k for k in dict.fromkeys(keys) if k and not k.upper().startswith("PASTE")]


_key_i = [0]
MIN_GAP_S = float(os.getenv("MIN_GAP_S", str(4 / max(1, len(_keys())))))


def _gemini(model, system, user, temperature, json_mode):
    keys = _keys()
    if not keys:
        raise RuntimeError("GEMINI_API_KEY(S) not set. Put it in PromptProbe/.env")
    body = {
        "contents": [{"role": "user", "parts": [{"text": user}]}],
        "generationConfig": {"temperature": temperature},
    }
    if system:
        body["systemInstruction"] = {"parts": [{"text": system}]}
    if json_mode:
        body["generationConfig"]["responseMimeType"] = "application/json"
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
    def send(_attempt):
        # Round-robin: every attempt (and every call) uses the next key.
        key = keys[_key_i[0] % len(keys)]
        _key_i[0] += 1
        return _post(url, {"Content-Type": "application/json", "x-goog-api-key": key}, body)

    res = _retry(send)
    cands = res.get("candidates") or []
    if not cands:
        # Safety block or empty answer: return a marker instead of crashing the run.
        return f"[NO OUTPUT: {res.get('promptFeedback', {}).get('blockReason', 'empty')}]"
    parts = cands[0].get("content", {}).get("parts") or [{"text": f"[NO OUTPUT: {cands[0].get('finishReason')}]"}]
    return "".join(p.get("text", "") for p in parts)


def _anthropic(model, system, user, temperature):
    key = os.getenv("ANTHROPIC_API_KEY")
    if not key:
        raise RuntimeError("ANTHROPIC_API_KEY not set")
    body = {"model": model, "max_tokens": 4000, "temperature": temperature,
            "messages": [{"role": "user", "content": user}]}
    if system:
        body["system"] = system
    res = _retry(lambda _a: _post("https://api.anthropic.com/v1/messages",
                                  {"Content-Type": "application/json", "x-api-key": key,
                                   "anthropic-version": "2023-06-01"}, body))
    return "".join(b.get("text", "") for b in res.get("content", []))


def chat(role, system, user, temperature=0.7, json_mode=False):
    model = MODELS[role]
    if role == "judge" and JUDGE_PROVIDER == "anthropic":
        model = os.getenv("JUDGE_MODEL", "claude-sonnet-4-5")
        out = _anthropic(model, system, user, temperature)
    else:
        out = _gemini(model, system, user, temperature, json_mode)
    CALL_LOG.append({"role": role, "model": model, "temperature": temperature,
                     "system": system, "user": user, "output": out})
    return out


def parse_json(text):
    """Parse model JSON. Returns (obj, ok). Strips ``` fences if the model added them."""
    t = text.strip()
    if t.startswith("```"):
        t = t.split("\n", 1)[1] if "\n" in t else t
        t = t.rsplit("```", 1)[0]
    try:
        return json.loads(t), True
    except json.JSONDecodeError:
        return None, False
