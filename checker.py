"""Small, deterministic reference-grounding checker for policy answers."""

import argparse
import json
import re
from dataclasses import asdict, dataclass
from pathlib import Path


@dataclass(frozen=True)
class Verdict:
    claim: str
    verdict: str
    evidence: str | None
    reason: str


def claims(text: str) -> list[str]:
    """Split on sentence boundaries, semicolons, and newlines."""
    return [part.strip() for part in re.split(r"(?<=[.!?])\s+|[;\n]+", text)
            if part.strip()]


def tokens(text: str) -> tuple[str, ...]:
    """Normalize case, punctuation and a few common contractions."""
    text = text.lower().replace("’", "'")
    for short, full in (("can't", "cannot"), ("won't", "will not"),
                        ("isn't", "is not"), ("aren't", "are not"),
                        ("don't", "do not"), ("doesn't", "does not")):
        text = re.sub(r"\b" + re.escape(short) + r"\b", full, text)
    words = re.findall(r"[+-]?\d+(?:\.\d+)?|[^\W\d_]+|[$€£%]", text)
    if text.rstrip().endswith("?"):
        words.append("?")
    return tuple(words)


def contradiction(a: tuple[str, ...], b: tuple[str, ...]) -> bool:
    """Detect only a changed number or negation in an otherwise identical frame."""
    def without_negation(words: tuple[str, ...]) -> tuple[str, ...]:
        return tuple(w for w in words if w not in {"not", "never"})

    def numbers(words: tuple[str, ...]) -> tuple[str, ...]:
        return tuple("<number>" if re.fullmatch(r"[+-]?\d+(?:\.\d+)?", w) else w
                     for w in words)

    return (without_negation(a) == without_negation(b)
            and bool(set(a) & {"not", "never"}) != bool(set(b) & {"not", "never"})
            or numbers(a) == numbers(b) and a != b)


def check(reference: str, answer: str) -> list[Verdict]:
    """Check each answer claim against the supplied reference only."""
    facts = [(s, tokens(s)) for s in claims(reference) if tokens(s)]
    results = []
    for claim in claims(answer):
        words = tokens(claim)
        if not words:
            continue
        exact = next((s for s, t in facts if t == words), None)
        if exact is not None:
            results.append(Verdict(claim, "supported", exact, "Normalized text matches."))
            continue
        opposite = next((s for s, t in facts if contradiction(words, t)), None)
        if opposite is not None:
            results.append(Verdict(claim, "contradicted", opposite,
                                   "The same wording changes a number or negation."))
            continue
        # Overlap is a hint for review, never proof of support.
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


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reference", type=Path, help="UTF-8 reference text file")
    parser.add_argument("answer", type=Path, help="UTF-8 answer text file")
    args = parser.parse_args()
    try:
        reference = args.reference.read_text(encoding="utf-8-sig")
        answer = args.answer.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeError) as exc:
        parser.error(str(exc))
    print(json.dumps([asdict(v) for v in check(reference, answer)], indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
