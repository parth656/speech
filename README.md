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

SpeechFix is a personal speech-practice tool focused on phoneme-level feedback for articulation practice. It compares a target word's expected phonemes with a recognizer's output and presents potential substitutions, omissions, and additions.

> This is an educational practice companion, not a clinical diagnostic tool. Seek an assessment from a qualified speech-language pathologist for persistent concerns.

## How it works

1. Select a target word or practice exercise.
2. Record or provide an audio sample.
3. Convert the target text to a phoneme sequence.
4. Recognize phonemes in the recorded audio.
5. Align the expected and recognized sequences.
6. Show potential differences and save practice history.

The exact recognizer output depends on the configured model and runtime environment. Validate real audio behavior before interpreting a score as an accurate measure of pronunciation.

## Project components

The repository README describes modules for database history, exercise generation, phoneme alignment, audio preprocessing, coaching feedback, and text-to-speech. Consult the source files for their precise interfaces and dependencies.

## Run locally

```bash
git clone https://github.com/parth656/speech.git
cd speech
python -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
streamlit run app.py
```

Some optional speech models require downloading model weights. Network access, disk space, and CPU/GPU availability may affect first-run setup. Check the current requirements and source configuration if installation differs from these commands.

## Privacy and safety

Speech recordings may contain personal information. Keep recordings local unless you deliberately choose otherwise, protect local databases, and document how to delete history. Avoid using practice scores for medical or educational decisions without professional review.

## Validation checklist

- [ ] Test clean pronunciations and known phoneme substitutions.
- [ ] Test silence, noisy audio, and unsupported sample rates.
- [ ] Verify model outputs against real recordings.
- [ ] Add screenshots and a short demo.
- [ ] Document which features are fully tested and which require model downloads.


---

## SpeakEasy India — Voice-first speaking practice

A separate browser-based prototype for everyday conversation, interview practice, read-aloud exercises and free speaking. It supports browser speech recognition (where available), Hindi and English locale selection, spoken feedback, and local practice history.

- [Open the SpeakEasy prototype source](./speakeasy/)
- [Prototype setup and deployment notes](./speakeasy/README.md)
- [GitHub Pages deployment workflow](./.github/workflows/speakeasy-pages.yml)

The prototype is an educational practice companion, not a clinical speech assessment tool. See its README for browser, accent, noise-handling and privacy limitations.
