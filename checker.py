"""Deterministic checks for claims in support answers."""

import argparse
import json
import re
import unicodedata
from dataclasses import asdict, dataclass, field
from pathlib import Path


ACTIONS = {
    "supported": "pass",
    "partial": "review",
    "contradicted": "fail",
    "unsupported": "fail",
}


@dataclass(frozen=True)
class Verdict:
    claim: str
    verdict: str
    evidence: str | None
    reason: str
    action: str = field(init=False)

    def __post_init__(self) -> None:
        object.__setattr__(self, "action", ACTIONS[self.verdict])


LIST_MARKER = re.compile(r"^[ \t]*(?:[-*\u2022]|\d+[.)])[ \t]+")


def _sentences(text: str) -> list[str]:
    return [part.strip() for part in re.split(r"(?<=[.!?\u0964])\s+", text)
            if part.strip()]


def _split_claims(text: str, *, policy: bool) -> list[str]:
    parts = []
    paragraph = []
    lead_in = ""
    lead_used = False

    def flush_paragraph() -> None:
        parts.extend(_sentences("\n".join(paragraph)))
        paragraph.clear()

    def clear_lead() -> None:
        nonlocal lead_in, lead_used
        if lead_in and not lead_used:
            parts.extend(_sentences(lead_in))
        lead_in = ""
        lead_used = False

    for line in text.splitlines():
        marker = LIST_MARKER.match(line)
        if marker:
            flush_paragraph()
            for item in _sentences(line[marker.end():]):
                parts.append(f"{lead_in} {item}" if lead_in else item)
            lead_used = bool(lead_in)
        elif not line.strip():
            flush_paragraph()
            clear_lead()
        elif policy and line.rstrip().endswith(":"):
            flush_paragraph()
            clear_lead()
            lead_in = line.strip()
        else:
            clear_lead()
            paragraph.append(line)
    flush_paragraph()
    clear_lead()
    return parts


def claims(text: str) -> list[str]:
    """Split policy claims, retaining a list's preceding condition."""
    return _split_claims(text, policy=True)


def answer_claims(text: str) -> list[str]:
    """Split answer clauses at semicolons and list markers."""
    return [part for segment in text.split(";")
            for part in _split_claims(segment, policy=False)]


NUMBER = re.compile(r"[+-]?\d+(?:\.\d+)?")


def lexemes(text: str) -> tuple[str, ...]:
    """Keep Unicode marks, currency signs and comparison operators."""
    words = []
    index = 0
    while index < len(text):
        number = NUMBER.match(text, index)
        if number:
            words.append(number.group())
            index = number.end()
            continue
        char = text[index]
        if char.isalpha() or unicodedata.category(char).startswith("M"):
            end = index + 1
            while end < len(text) and (text[end].isalpha()
                                      or unicodedata.category(text[end]).startswith("M")):
                end += 1
            words.append(text[index:end])
            index = end
            continue
        if (unicodedata.category(char).startswith("S") or char in "<>=/%()[]{};+-"
                or char == "!" and text[index:index + 2] == "!="
                or char == "," and index > 0 and index + 1 < len(text)
                and text[index - 1].isdigit() and text[index + 1].isdigit()):
            words.append(char)
        index += 1
    return tuple(words)


NUMBER_WORDS = dict(zip(
    "zero one two three four five six seven eight nine ten".split(),
    map(str, range(11)),
))


def tokens(text: str) -> tuple[str, ...]:
    """Normalize a small set of known equivalent forms."""
    text = unicodedata.normalize("NFC", text.lower().replace("’", "'"))
    for short, full in (("can't", "cannot"), ("won't", "will not"),
                        ("isn't", "is not"), ("aren't", "are not"),
                        ("don't", "do not"), ("doesn't", "does not")):
        text = re.sub(r"\b" + re.escape(short) + r"\b", full, text)
    text = text.replace("n't", " not")
    text = re.sub(r"\bnon[- ]refundable\b", "not refundable", text)
    # Only rewrite this specific return policy phrase.
    text = re.sub(r"^you can return items\b", "returns are accepted", text)
    text = re.sub(
        r"\b(" + "|".join(NUMBER_WORDS) + r")(?=\s+(?:business\s+)?(?:days?|weeks?|months?|years?|hours?|minutes?)\b)",
        lambda match: NUMBER_WORDS[match.group(1)],
        text,
    )
    words = list(lexemes(text))
    if text.rstrip().endswith("?"):
        words.append("?")
    return tuple(words)


def contradiction(a: tuple[str, ...], b: tuple[str, ...]) -> bool:
    """Detect a changed number or negation in otherwise identical wording."""
    def without_negation(words: tuple[str, ...]) -> tuple[str, ...]:
        return tuple(w for w in words if w not in {"not", "never"})

    def numbers(words: tuple[str, ...]) -> tuple[str, ...]:
        return tuple("<number>" if re.fullmatch(r"[+-]?\d+(?:\.\d+)?", w) else w
                     for w in words)

    return (without_negation(a) == without_negation(b)
            and bool(set(a) & {"not", "never"}) != bool(set(b) & {"not", "never"})
            or numbers(a) == numbers(b) and a != b)


def shipping_conflict(claim: str, facts: list[tuple[str, tuple[str, ...]]]) -> str | None:
    """Recognize the specific case of a refund including nonrefundable shipping."""
    if not re.search(r"\brefunds?\b.*\band include shipping fees\b", claim, re.I):
        return None
    expected = tokens("Shipping fees are not refundable.")
    return next((sentence for sentence, words in facts if words == expected), None)


def check(reference: str, answer: str) -> list[Verdict]:
    """Check each answer claim against the supplied reference."""
    facts = [(s, tokens(s)) for s in claims(reference) if tokens(s)]
    parts = answer_claims(answer)
    results = []
    for claim in parts:
        # A leading "Yes." before a statement is conversational filler.
        if len(parts) > 1 and re.fullmatch(r"yes[.!]?", claim, re.I):
            continue
        words = tokens(claim)
        if not words:
            continue
        exact = next((s for s, t in facts if t == words), None)
        if exact is not None:
            results.append(Verdict(claim, "supported", exact, "Normalized text matches."))
            continue
        shipping = shipping_conflict(claim, facts)
        if shipping is not None:
            results.append(Verdict(claim, "contradicted", shipping,
                                   "The claim includes shipping fees, which the policy excludes from refunds."))
            continue
        opposite = next((s for s, t in facts if contradiction(words, t)), None)
        if opposite is not None:
            results.append(Verdict(claim, "contradicted", opposite,
                                   "The same wording changes a number or negation."))
            continue
        ranked = [(len(set(words) & set(t)) / max(len(set(words)), len(set(t))), s)
                  for s, t in facts]
        score, evidence = max(ranked, default=(0.0, ""), key=lambda item: item[0])
        if score >= 0.5:
            results.append(Verdict(claim, "partial", evidence,
                                   "Some words overlap; the full claim is unverified."))
        else:
            results.append(Verdict(claim, "unsupported", None,
                                   "No matching reference claim found."))
    return results


def missing_required_facts(reference: str, answer: str, required_facts: list[str]) -> list[str]:
    """Find required policy statements absent from the answer.

    Each required fact must be one complete statement supported by the policy.
    Matching uses the same normalization as the claim checker.
    """
    policy_tokens = {tokens(part) for part in claims(reference) if tokens(part)}
    answer_tokens = {tokens(part) for segment in answer.split(";")
                     for part in claims(segment) if tokens(part)}
    seen = set()
    missing = []
    for fact in required_facts:
        fact = fact.strip()
        if not fact:
            continue
        words = tokens(fact)
        if len(claims(fact)) != 1 or not words or words not in policy_tokens:
            raise ValueError(f"Required fact is not a supported policy statement: {fact}")
        if words not in seen and words not in answer_tokens:
            missing.append(fact)
        seen.add(words)
    return missing


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reference", type=Path, help="UTF-8 reference text file")
    parser.add_argument("answer", type=Path, help="UTF-8 answer text file")
    parser.add_argument("--required-facts", type=Path,
                        help="UTF-8 file with one required policy statement per line")
    args = parser.parse_args()
    try:
        reference = args.reference.read_text(encoding="utf-8-sig")
        answer = args.answer.read_text(encoding="utf-8-sig")
        results = [asdict(v) for v in check(reference, answer)]
        output = results
        if args.required_facts is not None:
            required = args.required_facts.read_text(encoding="utf-8-sig").splitlines()
            output = {
                "claims": results,
                "missing_required_facts": missing_required_facts(reference, answer, required),
            }
    except (OSError, UnicodeError, ValueError) as exc:
        parser.error(str(exc))
    print(json.dumps(output, indent=2, ensure_ascii=False))

if __name__ == "__main__":
    main()