"""Source-bound grammatical scope of explicit limitations on population inference."""

from hashlib import sha256
import json
from pathlib import Path
import re


RULES = json.loads(Path(__file__).with_name("resident_limit_grammar.json").read_bytes())
NORMALIZE = str.maketrans(RULES["source_chars"], RULES["folded_chars"])
LIMIT_NORMALIZE = str.maketrans(RULES["additional_source_chars"], RULES["additional_folded_chars"])
POPULATION_TARGET = RULES["target"]


def clauses(text):
    # Normalization maps one codepoint to one codepoint and leaves source offsets intact.
    normalized = text.translate(NORMALIZE)
    start = 0
    for boundary in re.finditer(RULES["boundary"], normalized):
        if start < boundary.start():
            yield start, boundary.start(), normalized[start : boundary.start()]
        start = boundary.end()
    if start < len(text):
        yield start, len(text), normalized[start:]


def population_limitations(text):
    result = []
    for start, end, clause in clauses(text):
        clause = clause.translate(LIMIT_NORMALIZE)
        targets = list(re.finditer(POPULATION_TARGET, clause, re.I))
        if len(targets) != 1:
            continue
        target = targets[0]
        before_target = clause[: target.start()]
        verbs = list(re.finditer(RULES["verb"], before_target))
        if len(verbs) != 1:
            continue
        verb = verbs[0]
        # Include the sampling adjective only if it directly modifies the target.
        target_start = target.start() - (2 if before_target.endswith("隨機") else 0)
        gap = clause[verb.end() : target_start].strip()
        if not re.fullmatch(RULES["gap"], gap) or re.search(RULES["assertion"], gap):
            continue
        suffix = clause[target.end() :].strip()
        nominal = re.search(RULES["nominal"], suffix)
        if verb.group().endswith("構成") and not nominal:
            continue
        objects = suffix[: nominal.start()] if nominal else suffix
        if not re.fullmatch(RULES["objects"], objects) or re.search(RULES["assertion"], objects):
            continue
        prefix = clause[: verb.start()].rstrip()
        double = re.search(RULES["double"], prefix)
        if not double and re.search(RULES["assertion"], prefix):
            continue
        pred_start = start + (double.start() if double else verb.start())
        result.append(
            {
                "start": start,
                "end": end,
                "quote": text[start:end],
                "predicate_start": pred_start,
                "predicate_end": start + verb.end(),
                "predicate_quote": text[pred_start : start + verb.end()],
                "target_start": start + target_start,
                "target_end": start + target.end(),
                "target_quote": text[start + target_start : start + target.end()],
                "text_sha256": sha256(text.encode()).hexdigest(),
                "polarity": "double_negative" if double else "disclaimed",
            }
        )
    return result
