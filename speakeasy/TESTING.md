# SpeakEasy India — Testing report

## Automated checks

The GitHub Actions validation job passed on commit `e59c60911f55a9e67ba63b456419bb632644e830`:

- JavaScript syntax check: passed (`node --check speakeasy/app.js`).
- HTML structure and duplicate-ID validation: passed.
- Local CSS and JavaScript asset references: passed.
- Required voice controls and event hooks: passed.
- Local practice-history hook: passed.
- Language, privacy, noise-handling documentation and responsive CSS checks: passed.

Workflow: https://github.com/parth656/speech/actions

## Manual browser checks still required

The automated checks do not simulate a real microphone or prove speech recognition quality. Before presenting the prototype, manually test it in current Chrome or Edge on the actual demo device:

1. Open the app over HTTPS and grant microphone permission.
2. Record a 10–15 second English (India) answer; confirm the transcript appears.
3. Repeat with Hindi. Treat Hinglish recognition as best-effort and note any errors.
4. Test a quiet room and a moderately noisy room; confirm the app shows the microphone-level guidance.
5. Finish a session, edit/type a transcript, and request feedback.
6. Confirm feedback is spoken aloud when browser speech synthesis is available.
7. Open My progress, confirm the session is listed, refresh the page, and confirm local history remains.
8. Deny microphone permission and verify that the text-entry fallback remains usable.
9. Test on a narrow mobile viewport and verify controls remain visible.

## Known limitations — disclose honestly

- This prototype uses browser Web Speech APIs, not a trained AI speech coach or an external speech model.
- The feedback is heuristic and transcript-based: word count, rough speaking pace, filler-word matches and immediate repeated words. It does not accurately diagnose stuttering, assess phoneme-level pronunciation, or measure confidence.
- Indian English, Hindi and Hinglish recognition quality varies by browser, device and speech-recognition provider. Hinglish is not guaranteed.
- The microphone-level meter is a rough signal check, not robust noise cancellation or a noise classifier.
- Audio is not stored by this app. Browser speech recognition may send audio to the browser provider for processing; review browser privacy policies and ask for consent before a public demo.
- This is a practice companion, not a medical or speech-therapy diagnostic tool.

## Deployment status

The validation job passed. GitHub Pages deployment is currently blocked because Pages has not yet been enabled for this repository, and the connected GitHub Actions integration cannot create the Pages site. Enable Pages manually in **Settings → Pages → Build and deployment → Source → GitHub Actions**. A subsequent workflow run should then publish the `speakeasy/` directory.
