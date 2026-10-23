# SpeechFix Validation Plan

SpeechFix is a practice tool, not a diagnostic system. This document defines checks to improve reliability without interpreting model output as clinical truth.

## Unit tests

- Audio decoding and resampling
- Mono conversion and sample-rate handling
- Text-to-phoneme conversion
- Sequence alignment for clean matches, substitutions, omissions, and additions
- Database logging, retrieval, and deletion
- Fallback feedback when optional local services are unavailable

## Model validation

Use recordings with consent and documented target words. Compare raw model output with manual phonetic review. Report results by phoneme and recording condition; avoid presenting a single overall score as proof of pronunciation accuracy.

## Adversarial and edge cases

Test silence, background noise, clipping, short recordings, corrupted audio, out-of-vocabulary words, and unsupported language input. Verify the UI explains when an output is missing or unreliable.

## Privacy

Document whether audio is processed locally or sent to a model provider. Provide clear retention/deletion behavior and avoid storing recordings by default unless needed and consented to.
