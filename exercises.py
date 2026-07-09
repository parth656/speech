"""
exercises.py - word/sentence banks and set-building logic for SpeechFix.

Word position tags ('initial' / 'medial' / 'final') mirror how a real
articulation assessment samples each target sound - the same sound can
be easy at the start of a word and hard at the end, or vice versa.
"""

import random

# ARPABET code -> human-friendly label shown in the UI
PHONEME_LABELS = {
    "R": "R", "L": "L", "S": "S", "Z": "Z",
    "TH": "TH (voiceless, as in 'think')",
    "DH": "TH (voiced, as in 'this')",
    "SH": "SH", "CH": "CH", "JH": "J (as in 'judge')",
    "STR": "STR blend", "SPL": "SPL blend", "THR": "THR blend",
    "SL": "SL blend", "GL": "GL blend", "BR": "BR blend", "FR": "FR blend",
}

# phoneme -> {"initial": [...], "medial": [...], "final": [...]}
WORD_BANK = {
    "R": {
        "initial": ["red", "run", "rabbit", "rainbow", "robot"],
        "medial": ["carrot", "mirror", "cherry", "arrow", "parrot"],
        "final": ["car", "star", "door", "four", "tiger"],
    },
    "L": {
        "initial": ["light", "lamp", "lion", "love", "laugh"],
        "medial": ["yellow", "balloon", "jelly", "pillow", "silly"],
        "final": ["ball", "wall", "apple", "table", "bell"],
    },
    "S": {
        "initial": ["sun", "snake", "soap", "sock", "sit"],
        "medial": ["listen", "whisper", "castle", "wrestle", "message"],
        "final": ["bus", "grass", "mouse", "house", "kiss"],
    },
    "Z": {
        "initial": ["zoo", "zebra", "zipper", "zero"],
        "medial": ["lizard", "puzzle", "magazine"],
        "final": ["nose", "cheese", "buzz", "prize", "size"],
    },
    "TH": {
        "initial": ["think", "thumb", "thunder", "thin"],
        "medial": ["nothing", "birthday", "toothbrush"],
        "final": ["mouth", "teeth", "math", "bath"],
    },
    "DH": {
        "initial": ["this", "that", "then", "there"],
        "medial": ["mother", "father", "feather", "weather"],
        "final": ["smooth", "breathe"],
    },
    "SH": {
        "initial": ["shoe", "ship", "shark", "shower"],
        "medial": ["washing", "fishing", "ocean", "dishes"],
        "final": ["fish", "wish", "brush", "wash"],
    },
    "CH": {
        "initial": ["chair", "cheese", "chicken", "church"],
        "medial": ["kitchen", "teacher", "watching"],
        "final": ["watch", "beach", "lunch", "match"],
    },
    "JH": {
        "initial": ["jump", "juice", "jacket", "giraffe"],
        "medial": ["magic", "pigeon", "engine"],
        "final": ["bridge", "orange", "cage", "judge"],
    },
    "STR": {"initial": ["street", "string", "strawberry"], "medial": [], "final": []},
    "SPL": {"initial": ["splash", "split"], "medial": [], "final": []},
    "THR": {"initial": ["three", "throw", "throat"], "medial": [], "final": []},
    "SL": {"initial": ["sled", "slide", "sleep"], "medial": [], "final": []},
    "GL": {"initial": ["glass", "glue", "glove"], "medial": [], "final": []},
    "BR": {"initial": ["bread", "brush"], "medial": [], "final": []},
    "FR": {"initial": ["frog", "friend", "fruit"], "medial": [], "final": []},
}

SENTENCE_BANK = {
    "R": ["The red rabbit runs around the rainbow.", "Robert races around the round track."],
    "L": ["The little lion loves yellow balloons.", "Lily likes licking lemon lollipops."],
    "S": ["Sam saw six silly snakes.", "She sells seashells by the seashore."],
    "Z": ["The lazy zebra buzzed at the zoo.", "Zoe zipped up her cozy pajamas."],
    "TH": ["The thirty thin thieves think thoroughly.", "Think about the thick, thorny thistle."],
    "DH": ["This is that thing my mother gave me.", "Gather the feathers from the weather vane."],
    "SH": ["She should wash the dishes.", "The fisherman went fishing near the shore."],
    "CH": ["The teacher watched children in the kitchen.", "Chuck chews his lunch on the beach."],
    "JH": ["The giant giraffe jumped over the bridge.", "Jenny enjoys orange juice every June."],
    "STR": ["The strong stranger stretched across the street."],
    "SPL": ["The splash from the puddle split the crowd."],
    "THR": ["Three thrilled throats threw the ball through the hoop."],
}

DIAGNOSTIC_PHONEMES = list(WORD_BANK.keys())


def all_words_for(phoneme: str) -> list:
    positions = WORD_BANK.get(phoneme, {})
    words = [w for ws in positions.values() for w in ws]
    return words or [phoneme.lower()]


def build_diagnostic_set() -> list:
    """One word per position per phoneme - the full assessment pass."""
    items = []
    for phoneme, positions in WORD_BANK.items():
        for position, words in positions.items():
            if words:
                items.append({
                    "phoneme": phoneme,
                    "position": position,
                    "word": random.choice(words),
                })
    return items


def build_daily_set(weak_sounds: list, size: int = 10) -> list:
    """Mostly weak-sound words, with a little review of everything else."""
    weak_phonemes = [w["phoneme"] for w in weak_sounds] or DIAGNOSTIC_PHONEMES[:4]
    focus_count = max(1, int(size * 0.7))
    review_count = max(0, size - focus_count)

    focus_pool = []
    for phoneme in weak_phonemes:
        for position, words in WORD_BANK.get(phoneme, {}).items():
            for w in words:
                focus_pool.append({"phoneme": phoneme, "position": position, "word": w})
    random.shuffle(focus_pool)

    other_phonemes = [p for p in DIAGNOSTIC_PHONEMES if p not in weak_phonemes]
    review_pool = []
    for phoneme in other_phonemes:
        for position, words in WORD_BANK.get(phoneme, {}).items():
            for w in words:
                review_pool.append({"phoneme": phoneme, "position": position, "word": w})
    random.shuffle(review_pool)

    items = focus_pool[:focus_count] + review_pool[:review_count]
    random.shuffle(items)
    return items


def sentences_for(phoneme: str) -> list:
    return SENTENCE_BANK.get(phoneme, [])


def free_talk_prompts() -> list:
    return [
        "Describe what you had for breakfast today.",
        "Talk about your favorite weekend activity.",
        "Describe your room in a few sentences.",
        "Talk about a show or movie you recently watched.",
        "Describe your daily routine on a workday.",
    ]
