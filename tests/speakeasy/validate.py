from html.parser import HTMLParser
from pathlib import Path
import re

ROOT = Path("speakeasy")
html = (ROOT / "index.html").read_text(encoding="utf-8")
js = (ROOT / "app.js").read_text(encoding="utf-8")
css = (ROOT / "styles.css").read_text(encoding="utf-8")

class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids = []
        self.assets = []
    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if "id" in attrs:
            self.ids.append(attrs["id"])
        if tag == "script" and attrs.get("src"):
            self.assets.append(attrs["src"])
        if tag == "link" and attrs.get("rel") == "stylesheet":
            self.assets.append(attrs.get("href", ""))

page = Page()
page.feed(html)
assert len(page.ids) == len(set(page.ids)), "Duplicate HTML IDs found"
for asset in page.assets:
    assert (ROOT / asset).is_file(), f"Missing referenced asset: {asset}"

required_ids = [
    "mic-button", "stop-button", "review-button", "manual-answer",
    "transcript", "prompt-text", "language-label", "history-list",
    "session-count", "progress-view", "practice-view"
]
for element_id in required_ids:
    assert element_id in page.ids, f"Missing required UI element: {element_id}"

for handler in [
    'addEventListener("click",startSpeaking)',
    'addEventListener("click",review)',
    'addEventListener("click",()=>finishSpeaking(true))',
    'SpeechRecognition||window.webkitSpeechRecognition',
    'localStorage.setItem("speakeasy-history"',
]:
    assert handler in js, f"Missing expected app behavior: {handler}"

for phrase in ["not a medical", "Hindi", "Hinglish", "noise"]:
    assert phrase.lower() in (html + js + (ROOT / "README.md").read_text(encoding="utf-8")).lower(), f"Missing documented requirement: {phrase}"

assert "styles.css" in html and "app.js" in html
assert "max-width" in css, "Responsive styles not detected"
print("SpeakEasy validation passed: assets, unique IDs, core controls, voice hooks, local history, language/privacy documentation, responsive CSS.")
