"""
phoneme_engine.py - the actual diagnostic engine.

Pipeline for one attempt:
  target word --[g2p_en]--> canonical ARPABET phonemes --[table]--> IPA
  recorded audio --[wav2vec2 phoneme model]--> recognized IPA phonemes
  align the two sequences -> substitutions / omissions / insertions

This is the part that turns "did you say the word right" into "which
specific sound did you substitute, and with what" - the same
substitution/omission/distortion/addition framing a speech-language
pathologist uses, not just a right/wrong score.

CALIBRATION NOTE: different phoneme-recognition checkpoints use slightly
different IPA conventions (e.g. "r" vs "ɹ" for English R). This sandbox
has no route to huggingface.co, so the exact output format of
MODEL_CANDIDATES below couldn't be verified against real audio here.
_IPA_EQUIVALENTS below is the place to add any variant symbols you spot
once you run this for real - it's a five-minute fix, not a redesign.
"""

ARPABET_TO_IPA = {
    "AA": "ɑ", "AE": "æ", "AH": "ʌ", "AO": "ɔ", "AW": "aʊ", "AY": "aɪ",
    "EH": "ɛ", "ER": "ɝ", "EY": "eɪ", "IH": "ɪ", "IY": "i", "OW": "oʊ",
    "OY": "ɔɪ", "UH": "ʊ", "UW": "u",
    "B": "b", "CH": "tʃ", "D": "d", "DH": "ð", "F": "f", "G": "ɡ",
    "HH": "h", "JH": "dʒ", "K": "k", "L": "l", "M": "m", "N": "n",
    "NG": "ŋ", "P": "p", "R": "ɹ", "S": "s", "SH": "ʃ", "T": "t",
    "TH": "θ", "V": "v", "W": "w", "Y": "j", "Z": "z", "ZH": "ʒ",
}

# known notational variants seen across different phoneme-model outputs;
# extend this once you see what your chosen model actually produces
_IPA_EQUIVALENTS = {
    "r": "ɹ",
    "ʌ": "ə",
    "a": "ɑ",
    "e": "ɛ",
    "o": "oʊ",
}

_IPA_SYMBOLS_BY_LENGTH = sorted(set(ARPABET_TO_IPA.values()), key=len, reverse=True)


def strip_stress(phoneme: str) -> str:
    return phoneme.rstrip("0123456789")


def word_to_arpabet(word: str, g2p) -> list:
    """word: a single English word. g2p: a g2p_en.G2p() instance."""
    raw = g2p(word)
    return [strip_stress(p) for p in raw if p.strip()]


def word_to_expected_units(word: str, g2p) -> list:
    """Returns [{"arpabet": ..., "ipa": ...}, ...] for the target word."""
    arpabet_seq = word_to_arpabet(word, g2p)
    return [{"arpabet": p, "ipa": ARPABET_TO_IPA.get(p, p)} for p in arpabet_seq]


def tokenize_ipa(raw: str) -> list:
    """Greedy longest-match tokenizer over our known IPA symbol set, so
    multi-character symbols (affricates like tʃ, diphthongs like aʊ)
    don't get split into individual characters. Whitespace, if the
    model's decoder includes it, is just a token boundary and is
    skipped rather than treated as a phoneme."""
    tokens = []
    i = 0
    while i < len(raw):
        if raw[i].isspace():
            i += 1
            continue
        matched = False
        for sym in _IPA_SYMBOLS_BY_LENGTH:
            if raw.startswith(sym, i):
                tokens.append(sym)
                i += len(sym)
                matched = True
                break
        if not matched:
            tokens.append(raw[i])
            i += 1
    return tokens


def _ipa_equivalent(a: str, b: str) -> bool:
    if a == b:
        return True
    return _IPA_EQUIVALENTS.get(a) == b or _IPA_EQUIVALENTS.get(b) == a


def align_phonemes(expected_units: list, actual_ipa: list) -> list:
    """
    expected_units: [{"arpabet", "ipa"}, ...] - the canonical target
    actual_ipa: [ipa_symbol, ...] - what the recognizer heard

    Returns a list of ops, oldest-first:
      {"expected_arpabet", "expected_ipa", "actual_ipa", "type"}
    where type is one of: match, substitution, omission (expected sound
    missing), insertion (extra sound not in the target).

    Classic Levenshtein-with-traceback - the same idea used for word
    error rate, just run at the phoneme level.
    """
    n, m = len(expected_units), len(actual_ipa)
    dp = [[0] * (m + 1) for _ in range(n + 1)]
    for i in range(n + 1):
        dp[i][0] = i
    for j in range(m + 1):
        dp[0][j] = j
    for i in range(1, n + 1):
        for j in range(1, m + 1):
            if _ipa_equivalent(expected_units[i - 1]["ipa"], actual_ipa[j - 1]):
                dp[i][j] = dp[i - 1][j - 1]
            else:
                dp[i][j] = 1 + min(dp[i - 1][j], dp[i][j - 1], dp[i - 1][j - 1])

    ops = []
    i, j = n, m
    while i > 0 or j > 0:
        if i > 0 and j > 0 and _ipa_equivalent(expected_units[i - 1]["ipa"], actual_ipa[j - 1]):
            ops.append({
                "expected_arpabet": expected_units[i - 1]["arpabet"],
                "expected_ipa": expected_units[i - 1]["ipa"],
                "actual_ipa": actual_ipa[j - 1],
                "type": "match",
            })
            i, j = i - 1, j - 1
        elif i > 0 and j > 0 and dp[i][j] == dp[i - 1][j - 1] + 1:
            ops.append({
                "expected_arpabet": expected_units[i - 1]["arpabet"],
                "expected_ipa": expected_units[i - 1]["ipa"],
                "actual_ipa": actual_ipa[j - 1],
                "type": "substitution",
            })
            i, j = i - 1, j - 1
        elif i > 0 and dp[i][j] == dp[i - 1][j] + 1:
            ops.append({
                "expected_arpabet": expected_units[i - 1]["arpabet"],
                "expected_ipa": expected_units[i - 1]["ipa"],
                "actual_ipa": None,
                "type": "omission",
            })
            i -= 1
        else:
            ops.append({
                "expected_arpabet": None,
                "expected_ipa": None,
                "actual_ipa": actual_ipa[j - 1],
                "type": "insertion",
            })
            j -= 1
    ops.reverse()
    return ops


class PhonemeRecognizer:
    """Lazy-loading wrapper around a wav2vec2 phoneme-recognition model.
    Nothing downloads or imports torch/transformers until the first
    .transcribe() call, so the rest of the app works even before you've
    pip-installed the heavier ML dependencies."""

    MODEL_CANDIDATES = [
        "facebook/wav2vec2-lv-60-espeak-cv-ft",
        "moxeeeem/wav2vec2-finetuned-pronunciation-correction",
    ]

    def __init__(self, model_name: str = None):
        self.model_name = model_name or self.MODEL_CANDIDATES[0]
        self._model = None
        self._processor = None

    def _load(self):
        if self._model is not None:
            return
        from transformers import Wav2Vec2ForCTC, Wav2Vec2Processor
        self._processor = Wav2Vec2Processor.from_pretrained(self.model_name)
        self._model = Wav2Vec2ForCTC.from_pretrained(self.model_name)
        self._model.eval()

    def transcribe(self, audio_array, sample_rate: int = 16000) -> list:
        """audio_array: 1-D float32 numpy array, mono, roughly -1..1."""
        import torch
        self._load()
        inputs = self._processor(audio_array, sampling_rate=sample_rate, return_tensors="pt")
        with torch.no_grad():
            logits = self._model(inputs.input_values).logits
        pred_ids = torch.argmax(logits, dim=-1)
        raw = self._processor.batch_decode(pred_ids)[0]
        return tokenize_ipa(raw)


def score_attempt(word: str, audio_array, sample_rate: int, g2p, recognizer: "PhonemeRecognizer") -> dict:
    expected_units = word_to_expected_units(word, g2p)
    actual_ipa = recognizer.transcribe(audio_array, sample_rate)
    diff = align_phonemes(expected_units, actual_ipa)
    # Matches / all alignment steps: substitutions, omissions AND inserted
    # (extra) sounds all count as errors, so a perfect match scores 1.0 and
    # extra sounds can no longer leave the score unchanged.
    matches = sum(1 for d in diff if d["type"] == "match")
    accuracy = matches / len(diff) if diff else 0.0
    return {
        "word": word,
        "expected_arpabet": [u["arpabet"] for u in expected_units],
        "actual_ipa": actual_ipa,
        "diff": diff,
        "accuracy": accuracy,
    }
