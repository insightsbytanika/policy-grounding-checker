# Grounded or not

A small, offline checker for support answers against a policy document. It returns a verdict, a reference excerpt when available, and a short reason for each claim.

## Run

Requires Python 3.10 or newer. No installation or API key is needed.

```sh
python checker.py examples/policy.txt examples/partial.txt
```

The command prints JSON. Use any two UTF-8 text files in place of the examples. The Python entry point is `check(reference, answer)` in `checker.py`.

Run all tests with one command.

```sh
python -m unittest -v
```

In VS Code, open the project folder and press **Ctrl+Shift+B** to run the tests.
Use **Terminal → Run Task → Run checker example** to see the JSON output.

## Examples

All three answers use `examples/policy.txt`.

| Answer file | Expected verdict | Why |
| --- | --- | --- |
| `supported.txt` | supported | The return window matches the policy. |
| `unsupported.txt` | unsupported | The policy says nothing about gift wrapping. |
| `partial.txt` | partial | The refund timing matches, but the added shipping-fee claim is unverified. |

The checker can also return `contradicted` for a changed number or negation in otherwise identical wording.

## How it works

The checker splits text at sentence boundaries, semicolons, and line breaks. It normalizes case, punctuation and a few contractions. An exact normalized match is supported. A change in a number or negation in the same wording is treated as a contradiction. Otherwise, a word-set overlap of at least 0.5 yields partial with the closest reference sentence for review. Lower overlap yields unsupported.

## Limits and next step

This is a lexical baseline. Paraphrases can be missed, unrelated sentences can share enough words to be marked partial, and compound claims are not split at conjunctions. Numeric and negation rules can also misread context. A partial verdict means the whole claim needs review, even when some wording matches. The checker does not verify facts outside the reference or detect omitted required facts.

I would next evaluate a clause-level entailment approach on a labeled set of real policy questions, measuring false supported verdicts before deploying it.
