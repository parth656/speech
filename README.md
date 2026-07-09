---
title: SpeechFix
emoji: 🗣️
colorFrom: blue
colorTo: green
sdk: streamlit
sdk_version: "1.58.0"
app_file: app.py
pinned: false
---

# SpeechFix

A personal misarticulation practice tool: diagnostic-first, phoneme-level
feedback, built for your own daily practice. Not a clinical diagnostic
tool — it's a practice companion. If the diagnostic turns up something
that looks structural rather than a couple of specific sounds, that's
worth an actual speech-language pathologist's opinion.

## What's actually tested vs. what needs your machine

This was built in a sandboxed container with **no route to
huggingface.co or download.pytorch.org** — confirmed directly (both
return `host_not_allowed`). That means:

**Fully tested here, working correctly:**
- `db.py` — SQLite schema, session/attempt logging, weak-sound detection, streaks
- `exercises.py` — diagnostic set (34 words / 16 sounds) and daily-set generation
- `phoneme_engine.py`'s alignment algorithm — verified against simulated R→W and TH→F substitutions, an omission, and a clean match; correctly identifies each
- `audio_io.py` — downmix + resample, verified against a synthetic stereo/44.1kHz WAV
- `g2p_en` integration — real ARPABET output confirmed for test words
- `llm_coach.py`'s fallback path — confirmed it produces sensible notes when Ollama isn't running
- Piper's actual API (`PiperVoice.load`, `synthesize_wav`, `download_voice`) — introspected directly from the installed package so `tts.py` matches the real signatures, not guessed ones

**Needs verification on your machine** (couldn't reach the model weights from here):
- The wav2vec2 phoneme model's actual output format. `phoneme_engine.py` assumes it emits IPA-ish symbols matching `ARPABET_TO_IPA`'s values — this is a standard assumption but not verified against real audio. If your diagnostic scores look suspiciously low across the board (not just on your actual weak sounds), check a few raw `actual_ipa` outputs against `_IPA_EQUIVALENTS` in `phoneme_engine.py` and add any variant symbols you see. Five-minute fix, not a redesign.
- `faster-whisper`'s `base` model performance on your CPU — should be fine per the model's design, just not timed on your actual hardware.
- Piper voice download + synthesis end-to-end (API is verified correct, just not run against a live download).

## Setup

```bash
cd speechfix
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```

(Skip the venv and add `--break-system-packages` to the pip command if
you'd rather install globally — Fedora blocks unmanaged global installs
otherwise.)

First run will download, all requiring internet access once:
- NLTK's `cmudict` + POS tagger data (~a few MB)
- The wav2vec2 phoneme model (few hundred MB) — first recording you analyze
- The Piper voice (`en_US-lessac-medium`, ~60MB) — first "Play reference" click

For coaching notes: have `ollama serve` running with `mistral` pulled
(`ollama pull mistral`). If Ollama isn't running, the app still works —
it just uses the deterministic template notes instead of LLM-generated ones.

## Structure

- `app.py` — Streamlit UI: Diagnose / Practice / Progress tabs
- `db.py` — SQLite persistence (sessions, attempts, per-sound stats, streaks)
- `exercises.py` — word/sentence banks, diagnostic + daily set builders
- `phoneme_engine.py` — G2P lookup, ARPABET↔IPA mapping, sequence alignment, wav2vec2 wrapper
- `audio_io.py` — st.audio_input → clean mono 16kHz numpy array
- `tts.py` — Piper wrapper for reference pronunciation audio
- `llm_coach.py` — Ollama coaching notes with deterministic fallback
- `data/speechfix.db` — created on first run

## Running on Hugging Face Spaces vs. locally

The code is identical either way — two things behave differently because
of *where* it's running, not because of any Space-specific branch:

- **Coaching notes**: Ollama won't be reachable from HF's servers, so
  `llm_coach.py` will always use the deterministic fallback notes there
  (already built in, nothing to change). Full Mistral-generated notes
  only happen when you run this locally with `ollama serve` up.
- **Progress data**: a free Space's disk is ephemeral across rebuilds —
  `data/speechfix.db` can reset when you push a new commit. Fine for
  trying it out remotely; for daily-use history that has to survive
  rebuilds, running it locally (or adding HF's persistent storage,
  which costs a small monthly fee) is the more solid choice.

Set the Space to **private** so it's just you.

## Resource note

whisper-base + the phoneme model + Ollama loaded together can get tight
in 8GB RAM. The pipeline is sequential by design (record → analyze →
optionally hit Ollama for coaching text), not concurrent, to keep peak
memory down. If it's still tight, drop `faster-whisper`'s model to
`"tiny"` in `app.py`'s `get_whisper()`.
