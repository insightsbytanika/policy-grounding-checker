"""A small manually labeled exam for the policy checker."""

from pathlib import Path

from checker import check

POLICY = Path(__file__).resolve().parent / "examples" / "policy.txt"

# Labels were chosen from the policy before running the checker.
CASES = [
    ("Returns are accepted within 30 days.", "supported"),
    ("You can return items within 30 days.", "supported"),
    ("Refunds are issued within five business days.", "supported"),
    ("Shipping fees are non-refundable.", "supported"),
    ("Yes. Returns are accepted within 30 days.", "supported"),
    ("Returns are accepted within 60 days.", "contradicted"),
    ("Support was open.", "contradicted"),
    ("Shipping fees are refundable.", "contradicted"),
    ("Customers receive free gift wrapping.", "unsupported"),
    ("Customers receive a free laptop.", "unsupported"),
    ("Refunds are issued within 5 business days and are paid by bank transfer.", "partial"),
    ("Refunds are issued within 5 business days and include shipping fees.", "contradicted"),
    ("Support wasn't open.", "supported"),
    ("Refunds are issued within 10 business days.", "contradicted"),
    ("Returns are accepted within 30 days and include free pickup.", "partial"),
]


def score(reference: str) -> dict:
    """Compare one verdict per answer with the manually assigned label."""
    matches = 0
    false_supported = 0
    misses = []
    for answer, expected in CASES:
        results = check(reference, answer)
        actual = results[0].verdict if len(results) == 1 else "unexpected claim count"
        matches += actual == expected
        false_supported += actual == "supported" and expected != "supported"
        if actual != expected:
            misses.append({"answer": answer, "expected": expected, "actual": actual})
    return {"total": len(CASES), "correct": matches,
            "false_supported": false_supported, "misses": misses}


if __name__ == "__main__":
    import json

    print(json.dumps(score(POLICY.read_text(encoding="utf-8")), indent=2, ensure_ascii=False))