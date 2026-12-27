# Grounded or not

A Python checker compares support answers with a policy. Each claim gets a verdict, evidence when available, a reason, and an action.

## Run

Requires Python 3.10 or newer. No API key or installation is needed.

~~~sh
python checker.py examples/policy.txt examples/partial.txt
python -m unittest -v
python exam.py
~~~

In VS Code, Ctrl+Shift+B runs the tests. The checker accepts two UTF-8 files.

## Example output

~~~json
{
  "claim": "Refunds are issued within 5 business days and are paid by bank transfer.",
  "verdict": "partial",
  "evidence": "Refunds are issued within 5 business days.",
  "reason": "Some words overlap; the full claim is unverified.",
  "action": "review"
}
~~~

The CLI prints a JSON array of these objects.

| Verdict | Action |
| --- | --- |
| supported | pass |
| partial | review |
| contradicted | fail |
| unsupported | fail |

## How it works

The checker splits text into sentences and compares normalized words. It handles a few English paraphrases, numbers before time units, contractions, and Hindi vowel marks. A limited rule catches refunds that include nonrefundable shipping fees. A leading standalone “Yes.” is skipped when another claim follows.

## What I broke and fixed

A Claude review shared during this project flagged that the original word pattern dropped Hindi vowel marks. That could make दिन and दान look the same. I kept Devanagari marks in tokens and added a regression test. I also added a test for contractions such as wasn't.

The review highlighted wording changes such as five versus 5 and non-refundable versus not refundable. I added narrow normalization rules and labeled examples for these cases.

## Exam

The 15 answers in exam.py have manually assigned labels. Run python exam.py to see the number correct, the number incorrectly called supported, and any misses. The labels use examples/policy.txt.

This is a small development set used to guide the fixes. Its score is not an estimate of performance on unseen policies.

## Limits and one thing I would change

This is a word based baseline. It can miss paraphrases, misread context, and mark unrelated text as partial. The shipping rule and paraphrases cover specific wording. General compound claims are not handled. Required fact coverage uses explicit lists. A pass is a text match under these rules.

I would next evaluate clause level entailment on a separate labeled set of real policy questions, focusing on false supported results.
## Required facts

To check for omissions, supply a file with one required policy statement per line.

~~~sh
python checker.py examples/policy.txt examples/supported.txt --required-facts examples/required.txt
~~~

With this option the JSON contains claims and missing_required_facts. The example answer covers the return window and omits the refund timing and shipping rule. Required statements must match a policy statement after normalization. An invalid requirement produces a CLI error.

The checker compares whole normalized statements. A required fact embedded in a longer sentence may still be flagged as missing and needs human review.