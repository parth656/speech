"""
llm_coach.py - turns raw phoneme-diff data into plain-language coaching
notes using a local Ollama model. Falls back to a deterministic,
template-based note whenever Ollama isn't reachable, so the practice
loop never breaks just because the LLM step failed - same pattern as
NeuroSpeech's coaching layer.
"""

import json
import requests

OLLAMA_TAGS_URL = "http://localhost:11434/api/tags"
OLLAMA_GENERATE_URL = "http://localhost:11434/api/generate"
DEFAULT_MODEL = "mistral"


def _ollama_available() -> bool:
    try:
        r = requests.get(OLLAMA_TAGS_URL, timeout=1.5)
        return r.status_code == 200
    except requests.exceptions.RequestException:
        return False


def ollama_available() -> bool:
    """True when a local Ollama server answers; otherwise coaching uses the built-in tips."""
    return _ollama_available()


def _call_ollama(prompt: str, model: str) -> str:
    resp = requests.post(
        OLLAMA_GENERATE_URL,
        json={"model": model, "prompt": prompt, "stream": False},
        timeout=30,
    )
    resp.raise_for_status()
    return resp.json().get("response", "").strip()


def coach_note(word: str, diff: list, accuracy: float, model: str = DEFAULT_MODEL) -> str:
    """One short, encouraging, specific note about a single attempt."""
    if _ollama_available():
        try:
            problems = [d for d in diff if d["type"] != "match"]
            prompt = (
                "You are a friendly speech-practice coach, not a doctor. "
                "In 2 short, casual sentences, give one specific, encouraging, "
                f"actionable tip for the word '{word}'. Accuracy was "
                f"{accuracy:.0%}. Phoneme issues detected (JSON): "
                f"{json.dumps(problems)}. Do not diagnose a condition."
            )
            return _call_ollama(prompt, model)
        except requests.exceptions.RequestException:
            pass
    return _fallback_note(word, diff)


def _fallback_note(word: str, diff: list) -> str:
    problems = [d for d in diff if d["type"] != "match"]
    if not problems:
        return f"Nice — '{word}' sounded clean."
    first = problems[0]
    if first["type"] == "substitution":
        return (
            f"On '{word}', the {first['expected_arpabet']} sound came out "
            f"closer to '{first['actual_ipa']}'. Try slowing that sound "
            "down on the next rep."
        )
    if first["type"] == "omission":
        return (
            f"On '{word}', the {first['expected_arpabet']} sound seemed to "
            "drop out - try exaggerating it a bit."
        )
    return f"On '{word}', there was an extra sound that shouldn't be there - try a slower, cleaner rep."


def daily_summary(weak_sounds: list, model: str = DEFAULT_MODEL) -> str:
    """A short framing note for the daily practice set."""
    if not weak_sounds:
        return "Not enough data yet - a diagnostic pass or a few practice sessions will help build your sound profile."
    names = ", ".join(w["phoneme"] for w in weak_sounds)
    if _ollama_available():
        try:
            prompt = (
                "Someone is practicing speech articulation. Their weakest "
                f"sounds right now are: {names}. Write 2 short, encouraging "
                "sentences about what to focus on today. No medical claims, "
                "keep it casual."
            )
            return _call_ollama(prompt, model)
        except requests.exceptions.RequestException:
            pass
    return f"Today's focus sounds: {names}. Little and often beats one long session."
