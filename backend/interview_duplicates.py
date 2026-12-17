"""Deterministic duplicate checks without extra model or embedding requests."""

import re
import unicodedata
from difflib import SequenceMatcher


def question_tokens(prompt):
    text = unicodedata.normalize("NFKC", prompt).casefold()
    # Prefer the actual task over shared role context, examples and instructions.
    core = re.search(r"(?:^|\n)\s*(?:#+\s*)?(?:question|task)\s*:\s*(.*?)(?=\n\s*(?:#+\s*)?(?:context|what to cover|function signature|complexity requirement|example\s*\d*|constraints|follow.up)\s*:|\Z)",
                     text, re.S)
    if core:
        text = core.group(1)
    tokens = re.findall(r"[\w+#]+", text)
    return ["<number>" if token.isdecimal() else token for token in tokens]


def repeated_question(candidate, previous):
    tokens = question_tokens(candidate)
    for prompt in previous:
        other = question_tokens(prompt)
        if tokens == other:
            return True
        if min(len(tokens), len(other)) >= 6:
            left, right = set(tokens), set(other)
            overlap = len(left & right) / len(left | right)
            sequence = SequenceMatcher(None, tokens, other, autojunk=False).ratio()
            if overlap >= 0.8 or sequence >= 0.86:
                return True
    return False
