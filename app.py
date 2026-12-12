"""
app.py - SpeechFix: a personal misarticulation practice tool.

Run with: streamlit run app.py

Not a clinical diagnostic tool - it helps you notice patterns and build
a practice habit. If the diagnostic pass turns up something that looks
structural rather than a couple of specific sounds, that's worth an
actual speech-language pathologist's opinion.
"""

import os
import random
import tempfile
from pathlib import Path

import streamlit as st
import pandas as pd

import db
import exercises
import phoneme_engine
import audio_io
import tts
import llm_coach

st.set_page_config(page_title="SpeechFix", page_icon="🗣️", layout="centered")

db.init_db()


@st.cache_resource
def get_g2p():
    from g2p_en import G2p
    return G2p()


@st.cache_resource
def get_recognizer():
    return phoneme_engine.PhonemeRecognizer()


@st.cache_resource
def get_whisper():
    from faster_whisper import WhisperModel
    return WhisperModel("base", device="cpu", compute_type="int8")


def render_diff(diff: list):
    parts = []
    for d in diff:
        label = d.get("expected_arpabet") or "?"
        if d["type"] == "match":
            parts.append(f":green[{label}]")
        elif d["type"] == "substitution":
            parts.append(f":red[{label}→{d['actual_ipa']}]")
        elif d["type"] == "omission":
            parts.append(f":orange[{label} (dropped)]")
        else:
            parts.append(f":violet[+{d['actual_ipa']}]")
    st.markdown("  ".join(parts))


def run_attempt(word: str, phoneme: str, position: str, session_id: int):
    """Renders the record widget for one word and, once a recording
    exists, scores it and shows feedback. Returns the result dict once
    scored, or None while still waiting on a recording."""
    st.write(f"**{word}**  ·  target sound: `{phoneme}` ({position})")
    audio_value = st.audio_input(f"Record '{word}'", key=f"rec_{word}_{phoneme}_{position}")
    if audio_value is None:
        return None
    data, sr = audio_io.audio_input_to_array(audio_value)
    with st.spinner("Analyzing..."):
        result = phoneme_engine.score_attempt(word, data, sr, get_g2p(), get_recognizer())
        db.log_attempt(session_id, word, result["expected_arpabet"], result["actual_ipa"],
                        result["diff"], result["accuracy"])
    render_diff(result["diff"])
    st.progress(result["accuracy"])
    st.info(llm_coach.coach_note(word, result["diff"], result["accuracy"]))
    if not llm_coach.ollama_available():
        st.caption("Built-in tips shown: no local Ollama server was found, so AI coaching is off.")
    return result


def diagnose_tab():
    st.subheader("Diagnostic pass")
    st.caption("Read each word aloud. This builds your sound profile instead of guessing which sounds are the issue.")

    if "diag_set" not in st.session_state:
        st.session_state.diag_set = exercises.build_diagnostic_set()
        st.session_state.diag_idx = 0
        st.session_state.diag_session_id = db.start_session("diagnostic")

    idx = st.session_state.diag_idx
    diag_set = st.session_state.diag_set

    if idx >= len(diag_set):
        db.end_session(st.session_state.diag_session_id)
        st.success("Diagnostic complete!")
        weak = db.get_weak_sounds()
        if weak:
            st.write("Sounds to focus on:")
            for w in weak:
                acc = w["correct"] / w["total"]
                st.write(f"- **{w['phoneme']}** — {acc:.0%} accuracy ({w['total']} data points)")
        else:
            st.write("Not enough attempts yet to flag specific weak sounds confidently — a practice round or two will sharpen this.")
        if st.button("Restart diagnostic"):
            for k in ("diag_set", "diag_idx", "diag_session_id"):
                st.session_state.pop(k, None)
            st.rerun()
        return

    item = diag_set[idx]
    st.write(f"Word {idx + 1} of {len(diag_set)}")
    result = run_attempt(item["word"], item["phoneme"], item["position"], st.session_state.diag_session_id)
    if result is not None:
        if st.button("Next word →"):
            st.session_state.diag_idx += 1
            st.rerun()


def practice_tab():
    st.subheader("Practice")
    mode = st.radio("Mode", ["Read & get feedback", "Repeat after audio", "Free talk", "Daily set"])
    weak = db.get_weak_sounds()

    if mode == "Read & get feedback":
        phonemes = [w["phoneme"] for w in weak] or exercises.DIAGNOSTIC_PHONEMES
        choice = st.selectbox("Focus sound", phonemes)

        if "practice_word" not in st.session_state or st.session_state.get("practice_phoneme") != choice:
            st.session_state.practice_word = random.choice(exercises.all_words_for(choice))
            st.session_state.practice_phoneme = choice
        if st.button("New word"):
            st.session_state.practice_word = random.choice(exercises.all_words_for(choice))

        if "practice_session_id" not in st.session_state:
            st.session_state.practice_session_id = db.start_session("read_feedback")

        run_attempt(st.session_state.practice_word, choice, "practice", st.session_state.practice_session_id)

    elif mode == "Repeat after audio":
        phonemes = [w["phoneme"] for w in weak] or exercises.DIAGNOSTIC_PHONEMES
        choice = st.selectbox("Focus sound", phonemes, key="repeat_choice")

        if "repeat_word" not in st.session_state or st.session_state.get("repeat_phoneme") != choice:
            st.session_state.repeat_word = random.choice(exercises.all_words_for(choice))
            st.session_state.repeat_phoneme = choice
        if st.button("New word", key="repeat_new"):
            st.session_state.repeat_word = random.choice(exercises.all_words_for(choice))

        word = st.session_state.repeat_word
        st.write(f"Target word: **{word}**")
        if st.button("🔊 Play reference"):
            with st.spinner("Generating reference audio..."):
                tmp_path = tempfile.NamedTemporaryFile(suffix=".wav", delete=False).name
                try:
                    tts.synthesize_to_file(word, tmp_path)
                    st.audio(Path(tmp_path).read_bytes(), format="audio/wav")
                finally:
                    os.unlink(tmp_path)  # was left behind in the temp folder on every click

        if "repeat_session_id" not in st.session_state:
            st.session_state.repeat_session_id = db.start_session("repeat_audio")

        run_attempt(word, choice, "repeat", st.session_state.repeat_session_id)

    elif mode == "Free talk":
        if "free_talk_prompt" not in st.session_state:
            st.session_state.free_talk_prompt = random.choice(exercises.free_talk_prompts())
        st.write(f"Prompt: *{st.session_state.free_talk_prompt}*")
        if st.button("New prompt"):
            st.session_state.free_talk_prompt = random.choice(exercises.free_talk_prompts())
            st.rerun()

        st.caption("This is end-of-clip review, not live mid-sentence correction.")
        audio_value = st.audio_input("Record yourself talking (30-60s)")
        if audio_value is not None:
            data, sr = audio_io.audio_input_to_array(audio_value)
            with st.spinner("Transcribing..."):
                segments, _info = get_whisper().transcribe(data, vad_filter=True)
                text = " ".join(seg.text for seg in segments).strip()
            st.write("**Transcript:**", text if text else "(nothing recognized)")

            session_id = db.start_session("free_talk")
            db.end_session(session_id)

            weak_set = {w["phoneme"] for w in weak}
            if weak_set and text:
                g2p = get_g2p()
                flagged = []
                for raw_word in text.split():
                    clean = "".join(c for c in raw_word if c.isalpha())
                    if not clean:
                        continue
                    word_phonemes = phoneme_engine.word_to_arpabet(clean, g2p)
                    if any(p in weak_set for p in word_phonemes):
                        flagged.append(clean)
                st.caption(
                    f"Words touching your weak sounds ({', '.join(sorted(weak_set))}): "
                    + (", ".join(flagged) if flagged else "none obviously in this clip.")
                )

    elif mode == "Daily set":
        if "daily_set" not in st.session_state:
            st.session_state.daily_set = exercises.build_daily_set(weak)
            st.session_state.daily_idx = 0
            st.session_state.daily_session_id = db.start_session("daily")
            st.session_state.daily_summary_shown = False

        if not st.session_state.get("daily_summary_shown"):
            st.info(llm_coach.daily_summary(weak))
            st.session_state.daily_summary_shown = True

        idx = st.session_state.daily_idx
        daily = st.session_state.daily_set

        if idx >= len(daily):
            db.end_session(st.session_state.daily_session_id)
            st.success(f"Today's set complete! Streak: {db.get_streak()} day(s).")
            if st.button("New set"):
                for k in ("daily_set", "daily_idx", "daily_session_id", "daily_summary_shown"):
                    st.session_state.pop(k, None)
                st.rerun()
            return

        item = daily[idx]
        st.write(f"{idx + 1} / {len(daily)}")
        result = run_attempt(item["word"], item["phoneme"], item["position"], st.session_state.daily_session_id)
        if result is not None and st.button("Next →", key="daily_next"):
            st.session_state.daily_idx += 1
            st.rerun()


def progress_tab():
    st.subheader("Progress")
    st.metric("Current streak", f"{db.get_streak()} day(s)")

    stats = db.get_all_sound_stats()
    if not stats:
        st.caption("No data yet — run the diagnostic or a practice session first.")
        return

    df = pd.DataFrame(stats)
    df["accuracy"] = df["correct"] / df["total"]
    pivot = df.pivot_table(index="day", columns="phoneme", values="accuracy", aggfunc="mean")
    st.line_chart(pivot)

    weak = db.get_weak_sounds()
    if weak:
        st.write("Current weak sounds:")
        for w in weak:
            st.write(f"- **{w['phoneme']}**: {w['correct']}/{w['total']} correct")

    with st.expander("Recent attempts"):
        for a in db.get_recent_attempts():
            st.write(f"{a['created_at'][:16]} — **{a['target_word']}** — {a['accuracy']:.0%}")


def main():
    st.title("🗣️ SpeechFix")
    st.caption("A personal misarticulation practice tool — diagnostic-first, not a clinical replacement.")
    tab1, tab2, tab3 = st.tabs(["Diagnose", "Practice", "Progress"])
    with tab1:
        diagnose_tab()
    with tab2:
        practice_tab()
    with tab3:
        progress_tab()


if __name__ == "__main__":
    main()
