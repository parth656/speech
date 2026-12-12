"""Tests for SpeechFix that need no audio, models, network or Ollama."""
import sys
import types

import pytest
import requests

import db
import exercises
import llm_coach
import phoneme_engine as pe


def units(*arpabet):
    return [{"arpabet": a, "ipa": pe.ARPABET_TO_IPA[a]} for a in arpabet]


# ---- alignment -------------------------------------------------------------

def types_of(ops):
    return [o["type"] for o in ops]


def test_identical_sequences_all_match():
    ops = pe.align_phonemes(units("K", "AE", "T"), ["k", "æ", "t"])
    assert types_of(ops) == ["match"] * 3


def test_substitution_is_reported_with_both_sounds():
    ops = pe.align_phonemes(units("R", "AE", "T"), ["w", "æ", "t"])
    assert types_of(ops) == ["substitution", "match", "match"]
    assert ops[0]["expected_arpabet"] == "R" and ops[0]["actual_ipa"] == "w"


def test_omission_and_insertion():
    assert types_of(pe.align_phonemes(units("TH", "AH", "M"), ["ʌ", "m"])) == ["omission", "match", "match"]
    assert types_of(pe.align_phonemes(units("P", "T"), ["p", "ə", "t"])) == ["match", "insertion", "match"]


def test_known_notation_variants_count_as_matches():
    # many models write English R as "r" instead of "ɹ"
    ops = pe.align_phonemes(units("R", "AE", "T"), ["r", "æ", "t"])
    assert types_of(ops) == ["match"] * 3


def test_tokenizer_keeps_affricates_and_diphthongs_together():
    assert pe.tokenize_ipa("tʃaʊ") == ["tʃ", "aʊ"]
    assert pe.tokenize_ipa("k æ t") == ["k", "æ", "t"]


def test_strip_stress():
    assert pe.strip_stress("AE1") == "AE"


# ---- scoring ---------------------------------------------------------------

class FakeG2P:
    def __call__(self, word):
        return {"cat": ["K", "AE1", "T"]}[word]


class FakeRecognizer:
    def __init__(self, heard):
        self.heard = heard

    def transcribe(self, audio, sr):
        return self.heard


def score(heard):
    return pe.score_attempt("cat", None, 16000, FakeG2P(), FakeRecognizer(heard))


def test_perfect_attempt_scores_one():
    assert score(["k", "æ", "t"])["accuracy"] == 1.0


def test_substitution_lowers_score():
    assert score(["k", "æ", "d"])["accuracy"] == pytest.approx(2 / 3)


def test_extra_sound_lowers_score():
    # used to stay at 1.0 because only expected sounds were counted
    assert score(["k", "æ", "t", "ə"])["accuracy"] == pytest.approx(3 / 4)


def test_silence_scores_zero_not_a_crash():
    assert score([])["accuracy"] == 0.0


# ---- practice history ------------------------------------------------------

@pytest.fixture
def tmp_db(tmp_path, monkeypatch):
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "test.db")
    db.init_db()


def test_attempt_updates_sound_stats_and_streak(tmp_db):
    sid = db.start_session("read_feedback")
    diff = pe.align_phonemes(units("R", "AE", "T"), ["w", "æ", "t"])
    db.log_attempt(sid, "rat", ["R", "AE", "T"], ["w", "æ", "t"], diff, 2 / 3)

    weak = db.get_weak_sounds(limit=3, min_attempts=1)
    assert weak[0]["phoneme"] == "R" and weak[0]["correct"] == 0
    assert db.get_streak() == 1
    assert len(db.get_recent_attempts(5)) == 1


def test_weak_sounds_need_enough_attempts(tmp_db):
    sid = db.start_session("diagnostic")
    diff = pe.align_phonemes(units("R"), ["w"])
    db.log_attempt(sid, "r", ["R"], ["w"], diff, 0.0)
    assert db.get_weak_sounds(min_attempts=3) == []


# ---- exercises -------------------------------------------------------------

def test_diagnostic_set_covers_every_phoneme():
    items = exercises.build_diagnostic_set()
    assert {i["phoneme"] for i in items} == set(exercises.DIAGNOSTIC_PHONEMES)
    assert all(i["word"] for i in items)


def test_daily_set_respects_size():
    items = exercises.build_daily_set([{"phoneme": exercises.DIAGNOSTIC_PHONEMES[0]}], size=10)
    assert 0 < len(items) <= 10


def test_unknown_phoneme_falls_back_to_itself():
    assert exercises.all_words_for("ZZ") == ["zz"]


# ---- coaching --------------------------------------------------------------

DIFF = pe.align_phonemes(units("R", "AE", "T"), ["w", "æ", "t"])


def test_without_ollama_the_builtin_tip_is_used(monkeypatch):
    monkeypatch.setattr(llm_coach, "_ollama_available", lambda: False)
    assert "closer to 'w'" in llm_coach.coach_note("rat", DIFF, 0.67)


def test_ollama_error_falls_back_instead_of_crashing(monkeypatch):
    monkeypatch.setattr(llm_coach, "_ollama_available", lambda: True)

    def boom(prompt, model):
        raise requests.exceptions.ConnectionError()

    monkeypatch.setattr(llm_coach, "_call_ollama", boom)
    assert "closer to 'w'" in llm_coach.coach_note("rat", DIFF, 0.67)


def test_ollama_answer_is_used_when_available(monkeypatch):
    monkeypatch.setattr(llm_coach, "_ollama_available", lambda: True)
    monkeypatch.setattr(llm_coach, "_call_ollama", lambda prompt, model: "Try again slowly.")
    assert llm_coach.coach_note("rat", DIFF, 0.67) == "Try again slowly."


# ---- the Streamlit app starts ----------------------------------------------

def test_app_page_loads(tmp_path, monkeypatch):
    from pathlib import Path

    from streamlit.testing.v1 import AppTest

    monkeypatch.setattr(db, "DB_PATH", tmp_path / "app.db")
    fake_g2p = types.ModuleType("g2p_en")
    fake_g2p.G2p = FakeG2P
    monkeypatch.setitem(sys.modules, "g2p_en", fake_g2p)
    app = Path(__file__).resolve().parent.parent / "app.py"
    at = AppTest.from_file(str(app), default_timeout=30)
    at.run()
    assert not at.exception
    assert len(at.tabs) >= 2


def test_play_reference_leaves_no_temp_file_behind(tmp_path, monkeypatch):
    import glob
    import tempfile
    from pathlib import Path

    from streamlit.testing.v1 import AppTest

    import tts

    monkeypatch.setattr(db, "DB_PATH", tmp_path / "app.db")
    monkeypatch.setattr(tempfile, "tempdir", str(tmp_path))
    fake_g2p = types.ModuleType("g2p_en")
    fake_g2p.G2p = FakeG2P
    monkeypatch.setitem(sys.modules, "g2p_en", fake_g2p)

    def fake_synthesize(text, out_path, voice_name=tts.DEFAULT_VOICE):
        import wave

        with wave.open(out_path, "wb") as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(16000)
            w.writeframes(b"\x00\x00" * 160)
        return out_path

    monkeypatch.setattr(tts, "synthesize_to_file", fake_synthesize)
    app = Path(__file__).resolve().parent.parent / "app.py"
    at = AppTest.from_file(str(app), default_timeout=30)
    at.run()
    at.radio[0].set_value("Repeat after audio").run()
    next(b for b in at.button if "Play reference" in b.label).click().run()
    assert not at.exception
    assert glob.glob(str(tmp_path / "*.wav")) == []
