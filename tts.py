"""
tts.py - generate reference pronunciation audio with Piper (local,
offline neural TTS). Used by "repeat after audio" practice mode.

First use of a given voice downloads its .onnx + .onnx.json files
(~60MB) - that needs internet access once. After that it's fully
offline and fast on CPU. The voice download needs huggingface.co, so
synthesis has not been exercised end-to-end in the automated tests;
run "Repeat after audio" once on your own machine to confirm.
"""

from pathlib import Path
import wave

try:  # piper-tts >= 1.9 renamed the package; `piper` stops working in piper 2.0
    from piper_tts import PiperVoice
    from piper_tts.download_voices import download_voice
except ImportError:  # older piper-tts
    from piper import PiperVoice
    from piper.download_voices import download_voice

VOICE_DIR = Path(__file__).parent / "models" / "piper"
VOICE_DIR.mkdir(parents=True, exist_ok=True)
DEFAULT_VOICE = "en_US-lessac-medium"

_loaded_voices = {}


def _ensure_voice(voice_name: str = DEFAULT_VOICE) -> Path:
    onnx_path = VOICE_DIR / f"{voice_name}.onnx"
    if not onnx_path.exists():
        download_voice(voice_name, VOICE_DIR)
    return onnx_path


def get_voice(voice_name: str = DEFAULT_VOICE) -> PiperVoice:
    if voice_name in _loaded_voices:
        return _loaded_voices[voice_name]
    onnx_path = _ensure_voice(voice_name)
    voice = PiperVoice.load(str(onnx_path))
    _loaded_voices[voice_name] = voice
    return voice


def synthesize_to_file(text: str, out_path: str, voice_name: str = DEFAULT_VOICE) -> str:
    voice = get_voice(voice_name)
    with wave.open(out_path, "wb") as wav_file:
        voice.synthesize_wav(text, wav_file)
    return out_path
