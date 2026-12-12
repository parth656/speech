# SpeechFix

[![tests](https://github.com/parth656/speech/actions/workflows/tests.yml/badge.svg)](https://github.com/parth656/speech/actions/workflows/tests.yml)

A Streamlit tool for practising English articulation with **phoneme-level** feedback. You say a word, a speech model writes down the sounds it heard, and SpeechFix compares them with the sounds the word should contain and shows which ones were substituted, dropped or added.

> This is a practice aid, not a clinical diagnostic tool. Real recordings have not been used to measure how accurate it is. Ask a qualified speech-language pathologist about persistent concerns.

## How it works

1. **Expected sounds.** `g2p_en` turns the target word into ARPABET phonemes, which are mapped to IPA (`phoneme_engine.py`).
2. **Heard sounds.** A wav2vec2 phoneme model (`facebook/wav2vec2-lv-60-espeak-cv-ft` by default) transcribes the recording into IPA.
3. **Alignment.** A phoneme-level edit-distance alignment labels each step `match`, `substitution`, `omission` (expected sound missing) or `insertion` (extra sound). Known notation variants such as `r` for `ɹ` count as matches.
4. **Score.** Accuracy is matches divided by all alignment steps, so extra sounds lower the score as well as wrong or missing ones.
5. **History.** Each attempt updates per-sound statistics and a practice streak in a local SQLite file, which is used to pick your weak sounds.

## What is in the app

| Tab | What it does |
|---|---|
| Diagnose | One word per sound and word position; builds your sound profile. |
| Practice | *Read & get feedback*, *Repeat after audio* (reference voice from Piper TTS), *Free talk* (Whisper `base` transcript, flags words containing your weak sounds), and a *Daily set* weighted towards weak sounds. |
| Progress | Streak, accuracy per sound over time, recent attempts. |

Coaching tips come from a local [Ollama](https://ollama.com) server (`mistral` by default) when one is running. Otherwise the app shows short built-in tips and says so under the result.

## Run it

```bash
git clone https://github.com/parth656/speech.git && cd speech
python3.11 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```

The first run downloads the phoneme model and Whisper weights from Hugging Face and the Piper voice (about 60 MB) the first time you press "Play reference", so it needs internet access and disk space once. `requirements.txt` is pinned to the versions available in December 2026; `torch` is large.

Practice history is stored in `data/speechfix.db` on your machine and is excluded from git. Delete that file to erase it. Recordings are processed in memory and not saved by the app.

## Tests

```bash
pip install -r requirements-dev.txt
python -m pytest -q
```

20 tests cover the alignment, the scoring rule, practice history, exercise selection, the coaching fallback when Ollama is missing or fails, that the app page loads, and that the reference-audio button leaves no temp file behind. They use fake models, so they need no audio, no downloads and no Ollama.

**Not covered:** real recordings, the wav2vec2 and Whisper models, Piper voice download and synthesis. Different phoneme models write IPA slightly differently; if a correct sound is marked as a substitution, add the variant to `_IPA_EQUIVALENTS` in `phoneme_engine.py`. `docs/VALIDATION.md` lists the checks to run with real audio.

## Also in this repository: `speakeasy/`

A separate, browser-only prototype ("SpeakEasy India") with its own README, tests in `tests/speakeasy` and a GitHub Pages workflow (`.github/workflows/speakeasy-pages.yml`). It does not use the Streamlit app.

## Hugging Face Space

There is no Space for this app. The Hugging Face metadata block that used to sit at the top of this README (`sdk: streamlit`) was removed because it only has an effect on a Space; add it back if you deploy one. Ollama is not available on hosted services, so a hosted copy would always show the built-in tips.
