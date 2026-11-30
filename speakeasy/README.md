# SpeakEasy India

A voice-first speaking-practice prototype for students, job seekers and professionals in India. It offers everyday conversation, interview preparation, read-aloud prompts and free-speaking practice.

## Live demo

After GitHub Pages is enabled for this repository, the app will be available at:

`https://parth656.github.io/speech/speakeasy/`

## Run locally

Open `index.html` in a modern browser, or serve the repository folder:

```bash
python -m http.server 8000
```

Then visit `http://localhost:8000/speakeasy/`.

## Features

- Browser speech recognition with English (India), Hindi and English (US) choices.
- Browser text-to-speech for spoken encouragement and feedback.
- Everyday chat, interview, pronunciation and free-speaking prompts.
- Live microphone-level check when browser microphone access is available.
- Transcript editing and simple feedback on word count, estimated pace, filler words and immediate repetitions.
- Local practice history stored in browser localStorage.
- Responsive layout for mobile and desktop.

## Important prototype limitations

- Voice input uses the Web Speech API. It is best supported in Chromium-based browsers and may require an internet connection. Browser and device support varies.
- Hindi and English can be selected, but automatic Hinglish code-switching recognition is not guaranteed by the browser speech engine.
- The noise meter checks approximate microphone level; it is not a professional noise classifier.
- Transcript-based feedback cannot reliably assess phoneme-level pronunciation, stuttering severity, confidence, or clinical speech patterns. Word repetition and pace are only rough practice signals.
- Audio is not uploaded or saved by this app. Speech recognition may be processed by the browser's speech service according to the browser provider's policies. The user should review browser privacy settings.
- This is an educational practice companion, not a medical diagnosis or a replacement for a qualified speech-language pathologist.

## Deploy with GitHub Pages

A workflow at `.github/workflows/speakeasy-pages.yml` publishes the repository's `speakeasy/` directory as a GitHub Pages site whenever changes are pushed to `main`.

In the repository settings, open **Pages** and set **Build and deployment → Source** to **GitHub Actions**. Then check the **Actions** tab for the deployment run.

## License

Add a license before distributing or reusing this project publicly.
