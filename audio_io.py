"""
audio_io.py - turn what st.audio_input gives us into a clean mono
16kHz float32 numpy array, ready for the phoneme/whisper models.
"""

import io
import numpy as np
import soundfile as sf


def audio_input_to_array(audio_value, target_sr: int = 16000):
    """
    audio_value: the object returned by st.audio_input() - a BytesIO-like
    UploadedFile, WAV-encoded. Returns (float32 numpy array, sample_rate).
    """
    audio_bytes = audio_value.getvalue()
    data, sr = sf.read(io.BytesIO(audio_bytes), dtype="float32")
    if data.ndim > 1:
        data = data.mean(axis=1)  # downmix to mono
    if sr != target_sr:
        data = _resample(data, sr, target_sr)
        sr = target_sr
    return data, sr


def _resample(data: np.ndarray, orig_sr: int, target_sr: int) -> np.ndarray:
    """Dependency-free linear-interpolation resampler. st.audio_input
    already defaults to 16kHz, so this is mostly a safety net, not the
    common path - good enough for that role without pulling in scipy."""
    if orig_sr == target_sr or len(data) == 0:
        return data
    duration = len(data) / orig_sr
    target_len = max(1, int(round(duration * target_sr)))
    orig_idx = np.linspace(0, len(data) - 1, num=len(data))
    target_idx = np.linspace(0, len(data) - 1, num=target_len)
    return np.interp(target_idx, orig_idx, data).astype("float32")


def save_wav(path: str, data: np.ndarray, sr: int = 16000):
    sf.write(path, data, sr)
